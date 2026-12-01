#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests that take a blog on disk through a whole request."""

import io
import os

from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.tests import UnitTestBase


class TestRendering(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        self.datadir = os.path.join(self.get_temp_dir(), "entries")

    def write_entry(self, filename, title="First post", body="Hello there"):
        os.makedirs(self.datadir, exist_ok=True)
        with open(os.path.join(self.datadir, filename), "w") as f:
            f.write("%s\n<p>%s</p>\n" % (title, body))

    def render(self, path_info="/", query_string="", **config):
        config.setdefault("datadir", self.datadir)
        config.setdefault("blog_title", "Test blog")
        config.setdefault("base_url", "http://example.com/blog")
        environ = {"REQUEST_METHOD": "GET",
                   "PATH_INFO": path_info,
                   "QUERY_STRING": query_string,
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "wsgi.input": io.BytesIO()}
        p = Pyblosxom(config, environ)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.status, response.read()

    def test_front_page_lists_entries(self):
        self.write_entry("first.txt")
        status, body = self.render()
        self.eq_(status, "200 OK")
        self.assertIn("First post", body)
        self.assertIn("Hello there", body)

    def test_single_entry(self):
        self.write_entry("first.txt")
        status, body = self.render("/first.html")
        self.eq_(status, "200 OK")
        self.assertIn("Hello there", body)

    def test_no_entries_is_a_404(self):
        os.makedirs(self.datadir, exist_ok=True)
        status, body = self.render()
        self.eq_(status, "404 Not Found")

    def test_flavour_from_query_string(self):
        self.write_entry("first.txt")
        status, body = self.render(query_string="flav=rss")
        self.eq_(status, "200 OK")
        self.assertIn("<rss", body)
        self.assertIn("First post", body)

    def test_entryext(self):
        self.write_entry("first.txt", title="Text entry")
        self.write_entry("second.blx", title="Blx entry")

        status, body = self.render(entryext="blx")
        self.eq_(status, "200 OK")
        self.assertIn("Blx entry", body)
        self.assertNotIn("Text entry", body)

    def test_entryext_with_leading_dot(self):
        self.write_entry("first.txt", title="Text entry")
        self.write_entry("second.blx", title="Blx entry")

        status, body = self.render(entryext=".blx")
        self.eq_(status, "200 OK")
        self.assertIn("Blx entry", body)
        self.assertNotIn("Text entry", body)
