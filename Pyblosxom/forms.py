#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
Parsing of the form data that comes with a request: the query string
and the body of a POST request.

Pyblosxom used to hand out ``cgi.FieldStorage`` instances for this.
The ``cgi`` module was removed from the standard library in Python
3.13, so this module provides :class:`Form`, which can be used the way
Pyblosxom and its plugins used ``cgi.FieldStorage``::

    form = request.get_form()

    if "flav" in form:
        flavour = form["flav"].value

    page = form.getvalue("page", "1")

    for field in form.list:
        print(field.name, field.value)
"""

import sys
from email import policy
from email.parser import BytesParser
from io import BytesIO
from urllib.parse import parse_qsl


ENCODING = "utf-8"
ERRORS = "replace"

# The most fields we accept in one request.  Looking up a field goes
# through the list of fields, so a request with a huge number of them
# would keep us busy for a long time.
MAX_NUM_FIELDS = 1000


class FormField:
    """A single field of a form.

    :ivar name: the name of the field
    :ivar value: the value of the field: a string, or bytes if the field
        is an uploaded file
    :ivar filename: the filename the client sent if the field is an
        uploaded file, ``None`` otherwise
    :ivar type: the content type the client sent for an uploaded file,
        ``None`` otherwise
    """

    def __init__(self, name, value, filename=None, type=None):
        self.name = name
        self.value = value
        self.filename = filename
        self.type = type

    @property
    def file(self):
        """A file-like object to read an uploaded file from, or
        ``None`` if this field is not an uploaded file.
        """
        if self.filename is None:
            return None
        return BytesIO(self.value)

    def __repr__(self):
        return "FormField(%r, %r)" % (self.name, self.value)


class Form:
    """The fields of a form.

    Field names can occur more than once, so this is a list of
    :class:`FormField` instances (available as ``form.list``) with
    dict-like access on top of it.
    """

    def __init__(self, fields=None):
        self.list = list(fields or [])

    def __getitem__(self, name):
        """Returns the field with this name, or a list of fields if
        there's more than one.  Raises ``KeyError`` if there's none.
        """
        found = [field for field in self.list if field.name == name]
        if not found:
            raise KeyError(name)
        if len(found) == 1:
            return found[0]
        return found

    def getvalue(self, name, default=None):
        """Returns the value of the field with this name, or a list of
        values if there's more than one, or the default if there's
        none.
        """
        values = self.getlist(name)
        if not values:
            return default
        if len(values) == 1:
            return values[0]
        return values

    def getfirst(self, name, default=None):
        """Returns the value of the first field with this name, or the
        default if there's none.
        """
        values = self.getlist(name)
        if not values:
            return default
        return values[0]

    def getlist(self, name):
        """Returns the list of the values of the fields with this name.
        """
        return [field.value for field in self.list if field.name == name]

    def keys(self):
        """Returns the list of the field names, without duplicates, in
        the order they first occur in.
        """
        return list(dict.fromkeys(field.name for field in self.list))

    def __contains__(self, name):
        return any(field.name == name for field in self.list)

    def __iter__(self):
        return iter(self.keys())

    def __len__(self):
        return len(self.keys())

    def __bool__(self):
        return bool(self.list)

    def __repr__(self):
        return "Form(%r)" % (self.list,)


def parse_form(fp, environ, keep_blank_values=False,
               max_num_fields=MAX_NUM_FIELDS):
    """Parses the form data of a request.

    This looks at the query string and, for POST requests, at the body
    if it is ``application/x-www-form-urlencoded`` or
    ``multipart/form-data``.  Bodies of other types (XML-RPC requests,
    for example) are left alone.

    :param fp: file-like object to read the body of the request from
    :param environ: the CGI/WSGI environment of the request
    :param keep_blank_values: whether to keep the fields that have an
        empty value; they are dropped by default
    :param max_num_fields: the most fields to accept, ``None`` for no
        limit

    :returns: a :class:`Form` instance

    :raises ValueError: if there are more than ``max_num_fields``
        fields
    """
    form = Form(_parse_form(fp, environ, keep_blank_values, max_num_fields))
    if max_num_fields is not None and len(form.list) > max_num_fields:
        raise ValueError("too many form fields (the limit is %d)"
                         % max_num_fields)
    return form


def _parse_form(fp, environ, keep_blank_values, max_num_fields):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    from_query = _parse_urlencoded(environ.get("QUERY_STRING", ""),
                                   keep_blank_values, max_num_fields)

    if method != "POST":
        return from_query

    content_type = environ.get("CONTENT_TYPE") or \
        "application/x-www-form-urlencoded"
    main_type = content_type.split(";", 1)[0].strip().lower()

    if main_type == "application/x-www-form-urlencoded":
        body = _read_body(fp, environ).decode(ENCODING, ERRORS)
        return _parse_urlencoded(body, keep_blank_values,
                                 max_num_fields) + from_query

    if main_type == "multipart/form-data":
        body = _read_body(fp, environ)
        return from_query + \
            _parse_multipart(body, content_type, keep_blank_values)

    return from_query


def _read_body(fp, environ):
    try:
        length = int(environ.get("CONTENT_LENGTH", ""))
    except ValueError:
        length = -1

    if length < 0:
        body = fp.read()
    else:
        # read() can't take a number that is bigger than sys.maxsize
        body = fp.read(min(length, sys.maxsize))

    if isinstance(body, str):
        body = body.encode(ENCODING)
    return body


def _parse_urlencoded(data, keep_blank_values, max_num_fields):
    # parse_qsl raises ValueError if there are more than max_num_fields
    pairs = parse_qsl(data, keep_blank_values=keep_blank_values,
                      encoding=ENCODING, errors=ERRORS,
                      max_num_fields=max_num_fields)
    return [FormField(name, value) for name, value in pairs]


def _parse_multipart(body, content_type, keep_blank_values):
    # A multipart/form-data body has the structure of a MIME message,
    # so we let the email package take it apart.  It needs the
    # Content-Type header, which holds the boundary, in front.
    header = "Content-Type: %s\r\nMIME-Version: 1.0\r\n\r\n" % content_type
    try:
        message = BytesParser(policy=policy.HTTP).parsebytes(
            header.encode(ENCODING, ERRORS) + body)
    except RecursionError:
        # The parser recurses into multipart parts that are nested in
        # other parts.  Nobody sends form data nested that deep for a
        # good reason.
        return []

    if not message.is_multipart():
        return []

    fields = []
    for part in message.iter_parts():
        if part.is_multipart():
            continue

        name = part.get_param("name", header="content-disposition")
        if not isinstance(name, str):
            continue

        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()

        if filename is not None:
            fields.append(FormField(name, payload, filename=filename,
                                    type=part.get_content_type()))
            continue

        charset = part.get_content_charset() or ENCODING
        try:
            value = payload.decode(charset, ERRORS)
        except (LookupError, ValueError):
            # The charset comes from the client: it can be unknown, or
            # a codec that is not meant for this, such as "idna".
            value = payload.decode(ENCODING, ERRORS)

        if value or keep_blank_values:
            fields.append(FormField(name, value))

    return fields
