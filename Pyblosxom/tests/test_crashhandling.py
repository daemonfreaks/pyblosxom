#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for what the client and the error log get when a request
crashes."""

import io
import os
import sys

from Pyblosxom import crashhandling, plugin_utils, tools
from Pyblosxom.pyblosxom import PyblosxomWSGIApp
from Pyblosxom.tests import UnitTestBase

COOKIE = "session=cookie-secret-4711"
AUTHORIZATION = "Basic YXV0aC1zZWNyZXQtNDcxMQ=="
PROCESS_SECRET = "process-secret-4711"


def make_app(config):
    """Makes a PyblosxomWSGIApp with ``config`` without importing a
    config module."""
    app = PyblosxomWSGIApp.__new__(PyblosxomWSGIApp)
    app.config = dict(config)
    return app


class TestWSGICrash(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        self.blogdir = os.path.join(self.get_temp_dir(), "blog")
        self.datadir = os.path.join(self.blogdir, "entries")
        os.makedirs(self.datadir)
        with open(os.path.join(self.datadir, "first.txt"), "w") as f:
            f.write("First post\n<p>Hello there</p>\n")

        self.addCleanup(setattr, tools, "_config", tools._config)
        for name in ("plugins", "callbacks", "bad_plugins"):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))

    def call(self, config, query_string="", path_info="/"):
        errors = io.StringIO()
        environ = {"REQUEST_METHOD": "GET",
                   "SCRIPT_NAME": "/blog",
                   "PATH_INFO": path_info,
                   "QUERY_STRING": query_string,
                   "HTTP_HOST": "example.com",
                   "HTTP_COOKIE": COOKIE,
                   "HTTP_AUTHORIZATION": AUTHORIZATION,
                   "PROCESS_SECRET": PROCESS_SECRET,
                   "wsgi.url_scheme": "http",
                   "wsgi.input": io.BytesIO(),
                   "wsgi.errors": errors}
        started = []

        def start_response(status, headers):
            started.append((status, dict(headers)))

        body = b"".join(make_app(config)(environ, start_response))
        self.assertEqual(len(started), 1)
        status, headers = started[0]
        return status, headers, body.decode("utf-8"), errors.getvalue()

    def config(self, **kw):
        config = {"datadir": self.datadir,
                  "blog_title": "Test blog",
                  "base_url": "http://example.com/blog"}
        config.update(kw)
        return config

    def assert_nothing_disclosed(self, text):
        for secret in ("cookie-secret-4711", "YXV0aC1zZWNyZXQtNDcxMQ",
                       PROCESS_SECRET, "HTTP_COOKIE", "wsgi.",
                       self.blogdir):
            self.assertNotIn(secret, text)

    def test_crash_page_reveals_nothing(self):
        # a datadir that does not exist makes the request crash
        status, headers, body, errors = self.call(
            self.config(datadir=os.path.join(self.blogdir, "missing"),
                        blog_encoding="utf-8"))
        self.assertEqual(status, "500 Internal Server Error")
        self.assert_nothing_disclosed(body)
        self.assertNotIn("Traceback", body)
        self.assertNotIn("Error", body.replace("Internal Server Error", ""))
        self.assertNotIn(sys.version, body)
        self.assertEqual(int(headers["Content-Length"]),
                         len(body.encode("utf-8")))
        self.assertTrue(headers["Content-Type"].startswith("text/html"))

    def test_details_go_to_wsgi_errors(self):
        status, headers, body, errors = self.call(
            self.config(datadir=os.path.join(self.blogdir, "missing")),
            query_string="flav=html")
        self.assertEqual(status, "500 Internal Server Error")
        self.assertIn("Traceback", errors)
        self.assertIn("PATH_INFO='/'", errors)
        self.assertIn("QUERY_STRING='flav=html'", errors)
        # no headers or other environment variables in the log
        for secret in ("cookie-secret-4711", "YXV0aC1zZWNyZXQtNDcxMQ",
                       PROCESS_SECRET, "HTTP_COOKIE", "PROCESS_SECRET"):
            self.assertNotIn(secret, errors)

    def test_show_crash_details(self):
        status, headers, body, errors = self.call(
            self.config(datadir=os.path.join(self.blogdir, "<missing>"),
                        show_crash_details=True))
        self.assertEqual(status, "500 Internal Server Error")
        self.assertIn("Traceback", body)
        self.assertIn("show_crash_details", body)
        # escaped
        self.assertIn("&lt;missing&gt;", body)
        self.assertNotIn("<missing>", body)
        # still no request headers or environment
        for secret in ("cookie-secret-4711", "YXV0aC1zZWNyZXQtNDcxMQ",
                       PROCESS_SECRET, "HTTP_COOKIE"):
            self.assertNotIn(secret, body)

    def test_show_crash_details_must_be_true(self):
        for value in ("yes", "True", 2, [1]):
            status, headers, body, errors = self.call(
                self.config(datadir=os.path.join(self.blogdir, "missing"),
                            show_crash_details=value))
            self.assertNotIn("Traceback", body, repr(value))

    def test_broken_config(self):
        # no datadir and an encoding that doesn't exist
        status, headers, body, errors = self.call(
            {"blog_encoding": "no-such-encoding"})
        self.assertEqual(status, "500 Internal Server Error")
        self.assertNotIn("Traceback", body)
        self.assertIn("Traceback", errors)
        self.assert_nothing_disclosed(body)

    def test_entry_extension_flavour_is_a_flavour_error(self):
        # no flavourdir: flavours are looked up in the datadir, which
        # holds first.txt
        status, headers, body, errors = self.call(self.config(),
                                                  query_string="flav=txt")
        self.assertEqual(status, "404 Not Found")
        self.assertIn("Flavour error", body)
        self.assertEqual(errors, "")
        self.assert_nothing_disclosed(body)


class TestCrashHandler(UnitTestBase):
    def raise_and_handle(self, handler):
        try:
            raise ValueError("<b>boom</b> " + COOKIE)
        except ValueError:
            return handler.handle_by_response(*sys.exc_info())

    def test_without_environ_logs_to_stderr(self):
        stderr = io.StringIO()
        self.addCleanup(setattr, sys, "stderr", sys.stderr)
        sys.stderr = stderr
        response = self.raise_and_handle(crashhandling.CrashHandler())
        response.seek(0)
        body = response.read()
        self.assertNotIn("boom", body)
        self.assertIn("ValueError", stderr.getvalue())

    def test_broken_wsgi_errors_falls_back_to_stderr(self):
        stderr = io.StringIO()
        self.addCleanup(setattr, sys, "stderr", sys.stderr)
        sys.stderr = stderr
        errors = io.StringIO()
        errors.close()
        self.raise_and_handle(
            crashhandling.CrashHandler(True, {"wsgi.errors": errors}))
        self.assertIn("ValueError", stderr.getvalue())

    def test_details_are_escaped(self):
        response = self.raise_and_handle(crashhandling.CrashHandler(
            True, {"wsgi.errors": io.StringIO()}, show_details=True))
        response.seek(0)
        body = response.read()
        self.assertIn("&lt;b&gt;boom&lt;/b&gt;", body)
        self.assertNotIn("<b>boom", body)

    def test_excepthook(self):
        stdout = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        stderr = io.StringIO()
        self.addCleanup(setattr, sys, "stdout", sys.stdout)
        self.addCleanup(setattr, sys, "stderr", sys.stderr)
        sys.stdout = stdout
        sys.stderr = stderr
        handler = crashhandling.CrashHandler(httpresponse=True)
        try:
            raise ValueError("boom " + COOKIE)
        except ValueError:
            handler(*sys.exc_info())
        stdout.flush()
        out = stdout.buffer.getvalue().decode("ascii")
        self.assertTrue(out.startswith("Status: 500 "), out)
        self.assertNotIn("boom", out)
        self.assertIn("boom", stderr.getvalue())

    def test_details_wanted(self):
        self.assertTrue(crashhandling.details_wanted(
            {"show_crash_details": True}))
        self.assertTrue(crashhandling.details_wanted(
            {"show_crash_details": 1}))
        for config in ({}, {"show_crash_details": False},
                       {"show_crash_details": "1"}, None, object()):
            self.assertFalse(crashhandling.details_wanted(config))
