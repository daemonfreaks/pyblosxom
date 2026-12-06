#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import io
import sys

from Pyblosxom.forms import Form, FormField, parse_form
from Pyblosxom.pyblosxom import Request
from Pyblosxom.tests import UnitTestBase


def get(query_string, **kwargs):
    environ = {"REQUEST_METHOD": "GET", "QUERY_STRING": query_string}
    return parse_form(io.BytesIO(), environ, **kwargs)


def post(body, content_type="application/x-www-form-urlencoded",
         query_string=None, content_length=True, **kwargs):
    if isinstance(body, str):
        body = body.encode("utf-8")
    environ = {"REQUEST_METHOD": "POST"}
    if content_type is not None:
        environ["CONTENT_TYPE"] = content_type
    if content_length:
        environ["CONTENT_LENGTH"] = str(len(body))
    if query_string is not None:
        environ["QUERY_STRING"] = query_string
    return parse_form(io.BytesIO(body), environ, **kwargs)


def multipart(parts, boundary="XyZzY"):
    """Builds a multipart/form-data body.

    :param parts: list of (headers, content) where headers is a list of
        header lines and content is bytes
    """
    lines = []
    for headers, content in parts:
        lines.append(b"--" + boundary.encode("ascii"))
        lines.extend(h.encode("utf-8") for h in headers)
        lines.append(b"")
        lines.append(content)
    lines.append(b"--" + boundary.encode("ascii") + b"--")
    lines.append(b"")
    return (b"\r\n".join(lines),
            "multipart/form-data; boundary=%s" % boundary)


class TestQueryString(UnitTestBase):
    def test_empty(self):
        form = get("")
        self.eq_(form.keys(), [])
        self.eq_(len(form), 0)
        self.assertFalse(form)
        self.assertFalse("flav" in form)

    def test_no_environ_at_all(self):
        form = parse_form(io.BytesIO(), {})
        self.eq_(form.keys(), [])

    def test_single_value(self):
        form = get("flav=rss")
        self.assertTrue("flav" in form)
        self.assertTrue(form)
        self.eq_(form["flav"].value, "rss")
        self.eq_(form["flav"].name, "flav")
        self.eq_(form.getvalue("flav"), "rss")
        self.eq_(form.getfirst("flav"), "rss")
        self.eq_(form.getlist("flav"), ["rss"])

    def test_missing_key(self):
        form = get("flav=rss")
        self.assertRaises(KeyError, lambda: form["page"])
        self.eq_(form.getvalue("page"), None)
        self.eq_(form.getvalue("page", "1"), "1")
        self.eq_(form.getfirst("page"), None)
        self.eq_(form.getfirst("page", "1"), "1")
        self.eq_(form.getlist("page"), [])

    def test_repeated_key(self):
        form = get("tag=a&flav=rss&tag=b")
        self.eq_([field.value for field in form["tag"]], ["a", "b"])
        self.eq_(form.getvalue("tag"), ["a", "b"])
        self.eq_(form.getfirst("tag"), "a")
        self.eq_(form.getlist("tag"), ["a", "b"])
        self.eq_(form.keys(), ["tag", "flav"])
        self.eq_(len(form), 2)
        self.eq_(list(form), ["tag", "flav"])

    def test_list(self):
        form = get("a=1&b=2&a=3")
        self.eq_([(field.name, field.value) for field in form.list],
                 [("a", "1"), ("b", "2"), ("a", "3")])

    def test_decoding(self):
        form = get("title=caf%C3%A9+au+lait&x=%E6%B0%B4")
        self.eq_(form["title"].value, "café au lait")
        self.eq_(form["x"].value, "水")

    def test_invalid_utf8_is_replaced(self):
        form = get("x=%FF")
        self.eq_(form["x"].value, "�")

    def test_blank_values_are_dropped(self):
        form = get("a=&b=1&c")
        self.eq_(form.keys(), ["b"])

    def test_keep_blank_values(self):
        form = get("a=&b=1", keep_blank_values=True)
        self.eq_(form.keys(), ["a", "b"])
        self.eq_(form["a"].value, "")

    def test_semicolon_is_not_a_separator(self):
        form = get("a=1;b=2")
        self.eq_(form.keys(), ["a"])
        self.eq_(form["a"].value, "1;b=2")

    def test_body_is_ignored_for_get(self):
        environ = {"REQUEST_METHOD": "GET", "QUERY_STRING": "a=1",
                   "CONTENT_TYPE": "application/x-www-form-urlencoded",
                   "CONTENT_LENGTH": "3"}
        form = parse_form(io.BytesIO(b"b=2"), environ)
        self.eq_(form.keys(), ["a"])

    def test_too_many_fields(self):
        query_string = "&".join("k%d=1" % i for i in range(1001))
        self.assertRaises(ValueError, get, query_string)
        self.eq_(len(get(query_string, max_num_fields=None)), 1001)
        self.eq_(len(get(query_string, max_num_fields=2000)), 1001)
        self.assertRaises(ValueError, get, "a=1&b=2&c=3", max_num_fields=2)
        self.eq_(len(get("a=1&b=2", max_num_fields=2)), 2)

    def test_value_can_be_replaced(self):
        # the comments plugin assigns to .value
        form = get("a=1")
        form["a"].value = "2"
        self.eq_(form["a"].value, "2")
        self.eq_(form.getvalue("a"), "2")


class TestUrlencodedPost(UnitTestBase):
    def test_basic(self):
        form = post("title=hello+world&body=caf%C3%A9")
        self.eq_(form["title"].value, "hello world")
        self.eq_(form["body"].value, "café")
        self.eq_(form.keys(), ["title", "body"])

    def test_query_string_is_added(self):
        form = post("title=hello", query_string="flav=rss&title=other")
        self.eq_(form["flav"].value, "rss")
        self.eq_(form.getlist("title"), ["hello", "other"])

    def test_content_type_defaults_to_urlencoded(self):
        form = post("a=1", content_type=None)
        self.eq_(form["a"].value, "1")

    def test_content_type_with_charset(self):
        form = post("a=1", content_type=
                    "application/x-www-form-urlencoded; charset=UTF-8")
        self.eq_(form["a"].value, "1")

    def test_content_length_limits_what_is_read(self):
        environ = {"REQUEST_METHOD": "POST", "CONTENT_LENGTH": "3"}
        form = parse_form(io.BytesIO(b"a=1&b=2"), environ)
        self.eq_(form.keys(), ["a"])

    def test_without_content_length(self):
        form = post("a=1&b=2", content_length=False)
        self.eq_(form.keys(), ["a", "b"])

    def test_bad_content_length(self):
        environ = {"REQUEST_METHOD": "POST", "CONTENT_LENGTH": "abc"}
        form = parse_form(io.BytesIO(b"a=1"), environ)
        self.eq_(form["a"].value, "1")

    def test_huge_content_length(self):
        environ = {"REQUEST_METHOD": "POST",
                   "CONTENT_LENGTH": str(sys.maxsize + 1)}
        form = parse_form(io.BytesIO(b"a=1"), environ)
        self.eq_(form["a"].value, "1")

    def test_too_many_fields(self):
        body = "&".join("k%d=1" % i for i in range(1001))
        self.assertRaises(ValueError, post, body)

    def test_too_many_fields_with_query_string(self):
        body = "&".join("k%d=1" % i for i in range(600))
        self.assertRaises(ValueError, post, body, query_string=body)

    def test_text_stream(self):
        environ = {"REQUEST_METHOD": "POST"}
        form = parse_form(io.StringIO("a=1"), environ)
        self.eq_(form["a"].value, "1")

    def test_other_content_types_are_not_parsed(self):
        # e.g. XML-RPC requests: the body is not form data
        form = post("<?xml version='1.0'?><a>b=1</a>",
                    content_type="text/xml", query_string="flav=rss")
        self.eq_(form.keys(), ["flav"])


class TestMultipartPost(UnitTestBase):
    def test_fields(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="title"'], b"hello"),
            (['Content-Disposition: form-data; name="body"'],
             "line 1\r\nline 2 café".encode("utf-8")),
        ])
        form = post(body, content_type)
        self.eq_(form.keys(), ["title", "body"])
        self.eq_(form["title"].value, "hello")
        self.eq_(form["body"].value, "line 1\r\nline 2 café")
        self.eq_(form["title"].filename, None)
        self.eq_(form["title"].file, None)

    def test_query_string_is_added(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="title"'], b"hello"),
        ])
        form = post(body, content_type, query_string="flav=rss")
        self.eq_(form["flav"].value, "rss")
        self.eq_(form["title"].value, "hello")

    def test_repeated_field(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="tag"'], b"a"),
            (['Content-Disposition: form-data; name="tag"'], b"b"),
        ])
        form = post(body, content_type)
        self.eq_(form.getlist("tag"), ["a", "b"])

    def test_blank_values_are_dropped(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="a"'], b""),
            (['Content-Disposition: form-data; name="b"'], b"1"),
        ])
        self.eq_(post(body, content_type).keys(), ["b"])
        self.eq_(post(body, content_type, keep_blank_values=True).keys(),
                 ["a", "b"])

    def test_field_charset(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="a"',
              'Content-Type: text/plain; charset=iso-8859-1'], b"caf\xe9"),
        ])
        form = post(body, content_type)
        self.eq_(form["a"].value, "café")

    def test_field_charset_that_cannot_be_used(self):
        # "idna" and "undefined" are codecs that fail to decode this,
        # "nosuchcodec" doesn't exist
        for charset in ("idna", "undefined", "punycode", "nosuchcodec"):
            body, content_type = multipart([
                (['Content-Disposition: form-data; name="a"',
                  'Content-Type: text/plain; charset=%s' % charset],
                 "caf\u00e9".encode("utf-8")),
            ])
            form = post(body, content_type)
            self.eq_(form.keys(), ["a"], charset)
            self.eq_(type(form["a"].value), str, charset)

    def test_line_endings_in_fields(self):
        for text in ("x\n", "x\r\n", "a\nb", "a\rb", "a\r\nb"):
            body, content_type = multipart([
                (['Content-Disposition: form-data; name="a"'],
                 text.encode("utf-8")),
            ])
            self.eq_(post(body, content_type)["a"].value, text)

    def test_line_endings_at_the_end_of_file_uploads(self):
        for tail in (b"", b"\n", b"\r\n", b"\r", b"\n\n", b"\r\n\r\n"):
            content = b"\x00\xff data" + tail
            body, content_type = multipart([
                ([('Content-Disposition: form-data; name="upload"; '
                   'filename="a.bin"'),
                  'Content-Type: application/octet-stream'], content),
            ])
            self.eq_(post(body, content_type)["upload"].value, content)

    def test_non_ascii_names(self):
        body, content_type = multipart([
            ([('Content-Disposition: form-data; name="\u540d\u524d"; '
               'filename="\u5199\u771f.jpg"')], b"x"),
        ])
        form = post(body, content_type)
        self.eq_(form.keys(), ["\u540d\u524d"])
        self.eq_(form["\u540d\u524d"].filename, "\u5199\u771f.jpg")

    def test_too_many_fields(self):
        body, content_type = multipart(
            [(['Content-Disposition: form-data; name="a"'], b"1")] * 1001)
        self.assertRaises(ValueError, post, body, content_type)

    def test_deeply_nested_multipart(self):
        body = b"".join(
            b"--b%d\r\n"
            b"Content-Disposition: form-data; name=\"x\"\r\n"
            b"Content-Type: multipart/mixed; boundary=b%d\r\n\r\n"
            % (i, i + 1)
            for i in range(5000))
        form = post(body, "multipart/form-data; boundary=b0",
                    query_string="flav=rss")
        self.eq_(form.keys(), ["flav"])

    def test_file_upload(self):
        content = bytes(range(256)) + b"\r\n--not the boundary\r\n\n\r"
        body, content_type = multipart([
            (['Content-Disposition: form-data; name="title"'], b"hello"),
            ([('Content-Disposition: form-data; name="upload"; '
               'filename="photo.jpg"'),
              'Content-Type: image/jpeg'], content),
        ])
        form = post(body, content_type)
        self.eq_(form["title"].value, "hello")
        upload = form["upload"]
        self.eq_(upload.filename, "photo.jpg")
        self.eq_(upload.type, "image/jpeg")
        self.eq_(upload.value, content)
        self.eq_(upload.file.read(), content)

    def test_empty_file_upload_is_kept(self):
        body, content_type = multipart([
            ([('Content-Disposition: form-data; name="upload"; '
               'filename="empty.txt"'),
              'Content-Type: text/plain'], b""),
        ])
        form = post(body, content_type)
        self.eq_(form["upload"].filename, "empty.txt")
        self.eq_(form["upload"].value, b"")

    def test_part_without_name_is_ignored(self):
        body, content_type = multipart([
            (['Content-Disposition: form-data'], b"x"),
            (['Content-Disposition: form-data; name="a"'], b"1"),
        ])
        self.eq_(post(body, content_type).keys(), ["a"])

    def test_missing_boundary(self):
        form = post(b"whatever", "multipart/form-data",
                    query_string="flav=rss")
        self.eq_(form.keys(), ["flav"])

    def test_garbage_body(self):
        form = post(b"this is not multipart at all",
                    "multipart/form-data; boundary=XyZzY")
        self.eq_(form.keys(), [])


class TestForm(UnitTestBase):
    def test_built_by_hand(self):
        form = Form([FormField("a", "1"), FormField("b", "2")])
        self.eq_(form.keys(), ["a", "b"])
        self.eq_(form["b"].value, "2")

    def test_repr(self):
        self.eq_(repr(FormField("a", "1")), "FormField('a', '1')")
        self.eq_(repr(Form([FormField("a", "1")])),
                 "Form([FormField('a', '1')])")


class TestRequestGetForm(UnitTestBase):
    def _request(self, body, environ):
        environ = dict(environ)
        environ["wsgi.input"] = io.BytesIO(body)
        environ["CONTENT_LENGTH"] = str(len(body))
        request = Request({}, environ, {})
        request.buffer_input_stream()
        return request

    def test_get(self):
        request = self._request(b"", {"REQUEST_METHOD": "GET",
                                      "QUERY_STRING": "flav=rss"})
        self.eq_(request.get_form()["flav"].value, "rss")

    def test_post(self):
        request = self._request(b"title=hello",
                                {"REQUEST_METHOD": "POST",
                                 "QUERY_STRING": "flav=rss"})
        form = request.get_form()
        self.eq_(form["title"].value, "hello")
        self.eq_(form["flav"].value, "rss")
        # the same object is returned every time
        self.assertTrue(request.get_form() is form)
        # the input stream is rewound, so that plugins can read it
        self.eq_(request.read(), b"title=hello")
