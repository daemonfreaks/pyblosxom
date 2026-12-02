#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests that request paths with non-ASCII characters, which a WSGI
server hands over as one character per byte, reach Pyblosxom as text.
"""

import html
import io
import os
import re
import threading
import urllib.error
import urllib.request
from wsgiref.simple_server import WSGIRequestHandler, make_server

from Pyblosxom.pyblosxom import PyblosxomWSGIApp, decode_wsgi_path
from Pyblosxom.tests import UnitTestBase
from Pyblosxom.tests.test_request_paths import SECRET, RequestTestBase

DIARY = "日記"
# "日記" as the browser sends it
DIARY_QUOTED = "%E6%97%A5%E8%A8%98"
# "日本語"
ENTRY = "日本語"
ENTRY_QUOTED = "%E6%97%A5%E6%9C%AC%E8%AA%9E"

BASE_URL = "http://example.com/blog"

HEAD = "url=$(url)\npi_bl=$(pi_bl)\n"
STORY = "story=$(title)\n"


class QuietHandler(WSGIRequestHandler):
    def log_message(self, *args):
        pass


class TestDecodeWsgiPath(UnitTestBase):
    def test_utf8_bytes(self):
        self.eq_(decode_wsgi_path("/\xe6\x97\xa5\xe8\xa8\x98/a.html"),
                 "/日記/a.html")

    def test_ascii(self):
        for value in ("", "/", "/cat/a.html", "/%41"):
            self.assertIs(decode_wsgi_path(value), value)

    def test_text_is_kept(self):
        # characters above U+00FF: the server already passed text
        self.eq_(decode_wsgi_path("/日記/a.html"), "/日記/a.html")

    def test_bytes_that_are_not_utf8_are_kept(self):
        for value in ("/\xff.html", "/\xe6\x97.html", "/\xc0\xae\xc0\xae/",
                      "/\xed\xa0\x80", "/caf\xe9"):
            self.eq_(decode_wsgi_path(value), value)


class WSGITestBase(RequestTestBase):
    """Runs Pyblosxom in wsgiref's server and requests pages from it
    the way a browser does."""

    def setUp(self):
        RequestTestBase.setUp(self)
        try:
            self.write_entry(os.path.join(DIARY, "a.txt"), "Diary post")
            self.write_entry(os.path.join(DIARY, ENTRY + ".txt"),
                             "Japanese post")
        except UnicodeEncodeError:
            # tearDown isn't run if setUp does not finish
            self.tearDown()
            self.skipTest("the file system cannot hold Japanese names")
        self.write_entry(os.path.join("cat", "b.txt"), "Cat post")

        flavourdir = os.path.join(self.base, "flavours")
        flavdir = os.path.join(flavourdir, "html.flav")
        os.makedirs(flavdir)
        for name, text in (("head", HEAD), ("story", STORY),
                           ("foot", "")):
            with open(os.path.join(flavdir, name), "w",
                      encoding="utf-8") as f:
                f.write(text)

        # PyblosxomWSGIApp() imports config.py; build it without
        self.app = PyblosxomWSGIApp.__new__(PyblosxomWSGIApp)
        self.app.config = {"datadir": self.datadir,
                           "flavourdir": flavourdir,
                           "blog_title": "Test blog",
                           "blog_encoding": "utf-8",
                           "base_url": BASE_URL}

    def start_server(self):
        server = make_server("127.0.0.1", 0, self.app,
                             handler_class=QuietHandler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        return "http://127.0.0.1:%d" % server.server_port

    def get(self, path):
        """Requests ``path`` (already percent-encoded) from wsgiref's
        server.  Returns the status code and the body as text."""
        if not hasattr(self, "server_url"):
            self.server_url = self.start_server()
        try:
            # go straight to the server, whatever proxy the
            # environment names
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}))
            with opener.open(self.server_url + path,
                             timeout=30) as response:
                return response.status, response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode("utf-8", "replace")

    def call_app(self, environ):
        """Calls the WSGI application directly with ``environ``."""
        env = {"REQUEST_METHOD": "GET",
               "QUERY_STRING": "",
               "HTTP_HOST": "example.com",
               "wsgi.url_scheme": "http",
               "wsgi.input": io.BytesIO(),
               "wsgi.errors": io.StringIO()}
        env.update(environ)
        status = []
        body = b"".join(self.app(env, lambda s, h: status.append(s)))
        return status[0], body.decode("utf-8")

    def values(self, body):
        return {name: html.unescape(value) for name, value in
                re.findall(r"^(url|pi_bl|story)=(.*)$", body, re.M)}


class TestNonAsciiPathOverWSGI(WSGITestBase):
    def test_category(self):
        for path in ("/" + DIARY_QUOTED, "/" + DIARY_QUOTED + "/"):
            status, body = self.get(path)
            self.eq_(status, 200, path)
            self.assertIn("story=Diary post", body)
            self.assertIn("story=Japanese post", body)
            self.assertNotIn("Cat post", body)
            values = self.values(body)
            self.eq_(values["url"].rstrip("/"), BASE_URL + "/" + DIARY)
            self.eq_(values["pi_bl"].rstrip("/"), "/" + DIARY)

    def test_entry(self):
        status, body = self.get("/%s/a.html" % DIARY_QUOTED)
        self.eq_(status, 200)
        values = self.values(body)
        self.eq_(values["story"], "Diary post")
        self.eq_(values["url"], BASE_URL + "/" + DIARY + "/a.html")
        self.eq_(values["pi_bl"], "/" + DIARY + "/a.html")

    def test_entry_with_non_ascii_name(self):
        status, body = self.get("/%s/%s.html" % (DIARY_QUOTED, ENTRY_QUOTED))
        self.eq_(status, 200)
        values = self.values(body)
        self.eq_(values["story"], "Japanese post")
        self.eq_(values["url"], BASE_URL + "/%s/%s.html" % (DIARY, ENTRY))
        self.eq_(values["pi_bl"], "/%s/%s.html" % (DIARY, ENTRY))

    def test_ascii_paths(self):
        status, body = self.get("/cat/b.html")
        self.eq_(status, 200)
        self.eq_(self.values(body)["story"], "Cat post")
        self.eq_(self.values(body)["url"], BASE_URL + "/cat/b.html")

        status, body = self.get("/")
        self.eq_(status, 200)
        self.assertIn("story=Cat post", body)
        self.assertIn("story=Diary post", body)

    def test_invalid_utf8(self):
        for path in ("/%FF.html", "/%E6%97.html", "/" + DIARY_QUOTED[:-3],
                     "/%ED%A0%80/", "/%C0%80"):
            status, body = self.get(path)
            self.eq_(status, 404, path)

    def test_traversal(self):
        # percent-encoded dots and slashes, overlong encodings of "."
        # and "/", and fullwidth dots
        for path in ("/%2E%2E/outside/secret",
                     "/%2e%2e%2foutside%2fsecret.html",
                     "/%s/%%2E%%2E/%%2E%%2E/outside/secret" % DIARY_QUOTED,
                     "/%s/../../outside/secret" % DIARY_QUOTED,
                     "/%C0%AE%C0%AE/outside/secret",
                     "/%C0%AE%C0%AE%C0%AFoutside%C0%AFsecret",
                     "/%E0%80%AE%E0%80%AE/outside/secret",
                     "/%C0%AE%C0%AE/",
                     "/%EF%BC%8E%EF%BC%8E/outside/secret",
                     "/%EF%BC%8E%EF%BC%8E%EF%BC%8Foutside/secret",
                     "/%E6%97/../outside/secret",
                     "/%s/%%00/../../outside/secret" % DIARY_QUOTED,
                     "/%2E%2E/outside/secret%00"):
            status, body = self.get(path)
            self.eq_(status, 404, path)
            self.assertNotIn(SECRET, body, path)
            self.assertNotIn("Outside title", body, path)


class TestWSGIEnviron(WSGITestBase):
    """Calls the application with environments that servers make."""

    def test_text_path_info_is_kept(self):
        # a server that does not follow PEP 3333 and passes text
        status, body = self.call_app({"PATH_INFO": "/%s/a.html" % DIARY})
        self.eq_(status, "200 OK")
        self.eq_(self.values(body)["pi_bl"], "/%s/a.html" % DIARY)

    def test_script_name(self):
        # the blog is mounted at /ブログ
        del self.app.config["base_url"]
        mount = "/ブログ"
        status, body = self.call_app({
            "SCRIPT_NAME": mount.encode("utf-8").decode("latin-1"),
            "PATH_INFO": "/%s/a.html" % DIARY.encode("utf-8").decode(
                "latin-1")})
        self.eq_(status, "200 OK")
        self.eq_(self.values(body)["url"],
                 "http://example.com%s/%s/a.html" % (mount, DIARY))

    def test_text_render_is_kept(self):
        # the static renderer and the tests pass text to Pyblosxom
        # directly; that does not go through the WSGI application
        status, body = self.render("/%s/a.html" % DIARY,
                                   flavourdir=self.app.config["flavourdir"])
        self.eq_(status, "200 OK")
        self.eq_(self.values(body)["story"], "Diary post")
