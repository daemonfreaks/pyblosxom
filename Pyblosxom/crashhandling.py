#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
This module has the code for handling crashes.

When an exception escapes a request, the client gets a plain
"500 Internal Server Error" page that says nothing about the blog's
configuration, its files, the request or the traceback.  The details
go to the error stream of the server instead: ``wsgi.errors`` of the
request if there is one (WSGI servers and ``wsgiref``'s CGIHandler
send it to the web server's error log), otherwise ``sys.stderr``.

What is written there is the traceback and a short description of the
request (method, script name, path and query string), which is what a
web server's logs normally hold.  The request headers and the rest of
the environment are not written: they hold cookies, credentials and,
under CGI, the environment of the web server.

The ``show_crash_details`` configuration setting puts the traceback in
the page as well.  It is meant for setting up a blog and must not be
left on.

.. Note::

   This is a leaf node module!  It should never import other Pyblosxom
   modules or packages.  It runs when the configuration could not be
   loaded or is broken, so it must not depend on it either.
"""

import sys
import io
import html
import traceback


# The parts of the request that are written to the error log along
# with the traceback.  A web server's access log holds the same.
REQUEST_KEYS = ("REQUEST_METHOD", "SCRIPT_NAME", "PATH_INFO", "QUERY_STRING")

STATUS = "500 Internal Server Error"


def _e(text):
    """Escapes text for HTML and keeps the result ASCII, so that the
    page is the same in any encoding that is a superset of ASCII.
    """
    return html.escape(str(text), quote=True).encode(
        "ascii", "xmlcharrefreplace").decode("ascii")


def _safe_str(value):
    """Returns ``str(value)`` or a placeholder if that fails."""
    try:
        return str(value)
    except Exception:
        return "<unprintable %s>" % type(value).__name__


def details_wanted(config):
    """Returns True if ``config`` asks for crash details in the
    browser (``show_crash_details``).  Only ``True`` (or ``1`` from an
    ini file) turns it on, and anything that goes wrong reading the
    config counts as off.
    """
    try:
        value = config.get("show_crash_details", False)
    except Exception:
        return False
    return value is True or (type(value) is int and value == 1)


class Response:
    """This is a minimal response that is returned by the crash
    handler.
    """
    def __init__(self, status, headers, body):
        self.status = status
        self.headers = headers
        self.body = body

        self.seek = body.seek
        self.read = body.read


class CrashHandler:
    def __init__(self, httpresponse=False, environ=None,
                 show_details=False):
        """
        :param httpresponse: boolean representing whether when
            handling a crash, we do http response headers

        :param environ: the environment of the request.  Only
            ``wsgi.errors`` and the keys in ``REQUEST_KEYS`` are used.

        :param show_details: whether (True) or not (False) to put the
            traceback in the page.  Off by default; see
            ``show_crash_details`` in the configuration.
        """
        self.httpresponse = httpresponse
        self.show_details = show_details is True

        if environ:
            self.environ = environ
        else:
            self.environ = {}

    def format_traceback(self, exc_type, exc_value, exc_tb):
        try:
            return "".join(
                traceback.format_exception(exc_type, exc_value, exc_tb))
        except Exception:
            return "%s (traceback could not be formatted)\n" % (
                _safe_str(getattr(exc_type, "__name__", exc_type)))

    def format_request(self):
        """Returns a one-line description of the request for the
        error log.  It holds no headers and no other environment
        variables.
        """
        parts = []
        for key in REQUEST_KEYS:
            try:
                value = self.environ.get(key)
            except Exception:
                value = None
            if value:
                parts.append("%s=%r" % (key, _safe_str(value)))
        return " ".join(parts)

    def log(self, exc_type, exc_value, exc_tb):
        """Writes the traceback and the request description to
        ``wsgi.errors`` of the request, or to ``sys.stderr``.
        """
        message = "Pyblosxom: unhandled exception"
        request = self.format_request()
        if request:
            message += " while handling " + request
        message += "\n" + self.format_traceback(exc_type, exc_value, exc_tb)

        stream = None
        try:
            stream = self.environ.get("wsgi.errors")
        except Exception:
            pass
        for out in (stream, sys.stderr):
            if out is None:
                continue
            try:
                out.write(message)
                out.flush()
                return
            except Exception:
                continue

    def build_page(self, exc_type, exc_value, exc_tb):
        """Returns the HTML of the crash page as a str of ASCII
        characters.
        """
        output = []
        output.append("<!DOCTYPE html>\n<html><head>"
                      "<title>500 Internal Server Error</title>"
                      "</head><body>\n"
                      "<h1>500 Internal Server Error</h1>\n"
                      "<p>Something went wrong while rendering this "
                      "page.  Please try again later.</p>\n")

        if self.show_details:
            try:
                from Pyblosxom import __version__ as version
            except Exception:
                version = "unknown"
            output.append(
                "<p>The details below are shown because "
                "<code>show_crash_details</code> is on in the "
                "configuration.  Turn it off when you are done: they "
                "are visible to anyone.</p>\n")
            output.append("<p>Pyblosxom version: %s<br>\n" % _e(version))
            output.append("Python version: %s</p>\n" % _e(sys.version))
            output.append("<pre>%s</pre>\n" % _e(
                self.format_traceback(exc_type, exc_value, exc_tb)))

        output.append("</body></html>\n")
        return "".join(output)

    def handle_by_response(self, exc_type, exc_value, exc_tb):
        """Logs the crash and returns a response object holding the
        crash page.  The page is ASCII, so its ``Content-Length`` is
        the same in any encoding that is a superset of ASCII.
        """
        self.log(exc_type, exc_value, exc_tb)
        page = self.build_page(exc_type, exc_value, exc_tb)

        headers = {"Content-Type": "text/html; charset=utf-8",
                   "Content-Length": str(len(page.encode("utf-8"))),
                   "Cache-Control": "no-store"}
        return Response(STATUS, headers, io.StringIO(page))

    def __call__(self, exc_type, exc_value, exc_tb):
        """Handles an exception as ``sys.excepthook``: logs it to
        ``sys.stderr`` and, if ``httpresponse`` is true, writes the
        crash page as a CGI response to ``sys.stdout``.
        """
        response = self.handle_by_response(exc_type, exc_value, exc_tb)
        if not self.httpresponse:
            return
        response.seek(0)
        lines = ["Status: %s" % response.status]
        for key, val in response.headers.items():
            lines.append("%s: %s" % (key, val))
        data = ("\r\n".join(lines) + "\r\n\r\n" + response.read()).encode(
            "utf-8")
        try:
            out = getattr(sys.stdout, "buffer", None)
            if out is not None:
                out.write(data)
            else:
                sys.stdout.write(data.decode("utf-8"))
            sys.stdout.flush()
        except Exception:
            pass


def enable_excepthook(httpresponse=False):
    """This attaches the :ref:`CrashHandler` to the sys.excepthook.
    This will handle any exceptions thrown that don't get
    handled anywhere else.

    If you're running Pyblosxom as a WSGI application or as a CGI
    script, you should create a :ref:`CrashHandler` instance and call
    ``handle_by_response`` directly.  See
    :ref:`pyblosxom.PyblosxomWSGIApp`.
    """
    sys.excepthook = CrashHandler(httpresponse=httpresponse)
