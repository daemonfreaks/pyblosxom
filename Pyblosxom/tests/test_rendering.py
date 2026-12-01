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

from Pyblosxom import plugin_utils, tools
from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.tests import UnitTestBase


class TestRendering(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        self.datadir = os.path.join(self.get_temp_dir(), "entries")

        # a request replaces the configuration and the plugins that
        # these modules hold; put them back for the other tests
        self.addCleanup(setattr, tools, "_config", tools._config)
        for name in ("plugins", "callbacks", "bad_plugins"):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))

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

    def test_entryext_that_cannot_be_used(self):
        self.write_entry("first.txt", title="Text entry")
        for value in (None, "", ".", 42):
            status, body = self.render(entryext=value)
            self.eq_(status, "200 OK", repr(value))
            self.assertIn("Text entry", body, repr(value))

    def test_entryext_is_not_a_regular_expression(self):
        self.write_entry("first.t+t", title="Plus entry")
        self.write_entry("second.ttt", title="Other entry")

        status, body = self.render(entryext="t+t")
        self.eq_(status, "200 OK")
        self.assertIn("Plus entry", body)
        self.assertNotIn("Other entry", body)

        # this isn't a valid regular expression
        status, body = self.render(entryext="[")
        self.eq_(status, "404 Not Found")

    def test_entryext_with_leading_dot(self):
        self.write_entry("first.txt", title="Text entry")
        self.write_entry("second.blx", title="Blx entry")

        status, body = self.render(entryext=".blx")
        self.eq_(status, "200 OK")
        self.assertIn("Blx entry", body)
        self.assertNotIn("Text entry", body)
