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
import ntpath
import os
from unittest import mock

from Pyblosxom import plugin_utils, tools
from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.renderers import blosxom as blosxom_renderer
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
        path = os.path.join(self.datadir, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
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

    # flavour lookup

    def write_file(self, path, text, mode="w"):
        path = os.path.join(self.get_temp_dir(), path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, mode) as f:
            f.write(text)

    def write_flavour(self, directory, taste, loose=False,
                      templates=("content_type", "head", "story", "foot"),
                      marker=""):
        for name in templates:
            if name == "content_type":
                text = "text/plain"
            else:
                text = "%s-%s%s $(title)\n" % (taste, name, marker)
            if loose:
                path = os.path.join(directory, "%s.%s" % (name, taste))
            else:
                path = os.path.join(directory, taste + ".flav", name)
            self.write_file(path, text)

    def test_entry_extension_is_not_a_flavour_in_the_datadir(self):
        # without a flavourdir, flavours are looked up in the datadir;
        # the entries must not be taken for templates
        self.write_entry("first.txt")
        self.write_entry("story.txt", title="Story entry")
        self.write_entry("content_type.txt", title="text/plain")
        status, body = self.render(query_string="flav=txt")
        self.eq_(status, "404 Not Found")
        self.assertIn("Flavour error", body)

    def test_entry_extension_flavour_in_a_flav_directory(self):
        self.write_entry("first.txt")
        self.write_flavour("entries", "txt")
        status, body = self.render(query_string="flav=txt")
        self.eq_(status, "200 OK")
        self.assertIn("txt-story First post", body)

    def test_loose_templates_in_the_datadir(self):
        self.write_entry("first.txt")
        self.write_flavour("entries", "foo", loose=True)
        status, body = self.render(query_string="flav=foo")
        self.eq_(status, "200 OK")
        self.assertIn("foo-head", body)
        self.assertIn("foo-story First post", body)

    def test_loose_templates_in_a_category_of_the_datadir(self):
        self.write_entry(os.path.join("cat", "first.txt"))
        self.write_flavour("entries", "foo", loose=True)
        self.write_flavour(os.path.join("entries", "cat"), "foo",
                           loose=True, templates=("story",), marker="-cat")
        status, body = self.render("/cat", query_string="flav=foo")
        self.eq_(status, "200 OK")
        self.assertIn("foo-head", body)
        self.assertIn("foo-story-cat First post", body)

        # the override is only used in the category
        self.write_entry("second.txt", title="Second post")
        status, body = self.render("/second.foo")
        self.eq_(status, "200 OK")
        self.assertIn("foo-story Second post", body)

    def test_flav_directories_in_the_datadir(self):
        self.write_entry(os.path.join("cat", "first.txt"))
        self.write_flavour("entries", "foo")
        self.write_flavour(os.path.join("entries", "cat"), "foo",
                           templates=("story",), marker="-cat")
        status, body = self.render("/cat", query_string="flav=foo")
        self.eq_(status, "200 OK")
        self.assertIn("foo-head", body)
        self.assertIn("foo-story-cat First post", body)

    def test_flavourdir_with_category_override(self):
        flavourdir = os.path.join(self.get_temp_dir(), "flavours")
        self.write_entry(os.path.join("cat", "first.txt"))
        self.write_flavour("flavours", "foo")
        self.write_flavour(os.path.join("flavours", "cat"), "foo",
                           templates=("story",), marker="-cat")
        status, body = self.render("/cat", query_string="flav=foo",
                                   flavourdir=flavourdir)
        self.eq_(status, "200 OK")
        self.assertIn("foo-head", body)
        self.assertIn("foo-story-cat First post", body)

        # an override of a single template of an included flavour
        self.write_flavour(os.path.join("flavours", "cat"), "html",
                           templates=("story",), marker="-cat")
        status, body = self.render("/cat", flavourdir=flavourdir)
        self.eq_(status, "200 OK")
        self.assertIn("html-story-cat First post", body)
        self.assertIn("<html", body)

    def test_flavourdir_is_not_left(self):
        # going up from the flavourdir must not reach the entries or
        # the templates next to the flavourdir
        flavourdir = os.path.join(self.get_temp_dir(), "flavours")
        os.makedirs(flavourdir)
        self.write_entry("first.txt")
        self.write_flavour("", "bar", loose=True)
        for path_info in ("/../entries", "/..", "/../"):
            for flav in ("txt", "bar"):
                status, body = self.render(path_info,
                                           query_string="flav=" + flav,
                                           flavourdir=flavourdir)
                self.eq_(status, "404 Not Found", (path_info, flav))
                self.assertIn("Flavour error", body)

    def test_incomplete_flavour_is_a_flavour_error(self):
        self.write_entry("first.txt")
        self.write_flavour("entries", "foo", loose=True,
                           templates=("head", "story", "foot"))
        self.write_flavour("entries", "bar",
                           templates=("content_type", "head"))
        for flav in ("foo", "bar"):
            status, body = self.render(query_string="flav=" + flav)
            self.eq_(status, "404 Not Found", flav)
            self.assertIn("Flavour error", body)

    def test_flavour_names_that_are_paths(self):
        self.write_entry("first.txt")
        self.write_flavour("entries", "foo")
        for flav in (".", "..", "..%2Fentries%2Ffoo", "foo%2F",
                     "%2Ffoo", ".foo", "foo%00"):
            status, body = self.render(query_string="flav=" + flav)
            self.eq_(status, "404 Not Found", flav)

    def test_flavour_names_with_a_windows_drive(self):
        self.assertTrue(blosxom_renderer.is_valid_taste("foo"))
        # with the path rules of Windows, "D:foo" is on another drive
        with mock.patch("os.path.splitdrive", ntpath.splitdrive):
            self.assertFalse(blosxom_renderer.is_valid_taste("D:foo"))
            self.assertTrue(blosxom_renderer.is_valid_taste("foo"))

    def test_flavour_error_escapes_the_flavour_name(self):
        self.write_entry("first.txt")
        status, body = self.render(
            query_string="flav=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E")
        self.eq_(status, "404 Not Found")
        self.assertNotIn("<img", body)
        self.assertIn("&lt;img", body)

    def test_unreadable_template_is_left_out(self):
        self.write_entry("first.txt")
        self.write_flavour("entries", "foo",
                           templates=("content_type", "story"))
        # not text, and a directory
        self.write_file(os.path.join("entries", "foo.flav", "head"),
                        b"\xff\xfe\xfa not text", mode="wb")
        os.makedirs(os.path.join(self.datadir, "foo.flav", "foot"))
        status, body = self.render(query_string="flav=foo")
        self.eq_(status, "200 OK")
        self.assertIn("foo-story First post", body)
        self.assertNotIn("foo.flav", body)

    def test_incomplete_error_flavour_falls_back_to_included(self):
        self.write_entry("first.txt")
        # the content_type template of the blog's error flavour
        # overrides the included one and cannot be read
        self.write_flavour("entries", "error", templates=("story",))
        self.write_file(os.path.join("entries", "error.flav",
                                     "content_type"),
                        b"\xff\xfe\xfa not text", mode="wb")
        environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/",
                   "QUERY_STRING": "flav=nosuch",
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http", "wsgi.input": io.BytesIO()}
        p = Pyblosxom({"datadir": self.datadir,
                       "base_url": "http://example.com/blog"}, environ)
        p.run()
        response = p.get_response()
        self.eq_(response.status, "404 Not Found")
        self.eq_(response.headers.get("Content-type"), "text/html")
        response.seek(0)
        body = response.read()
        self.assertIn("Flavour error", body)
        self.assertNotIn("error.flav", body)

    def test_undecodable_entry_does_not_break_the_front_page(self):
        self.write_entry("first.txt")
        self.write_file(os.path.join("entries", "bad.txt"),
                        b"Bad \xff\xfe title\n<p>Damaged</p>\n", mode="wb")
        status, body = self.render()
        self.eq_(status, "200 OK")
        self.assertIn("Hello there", body)
        self.assertIn("Bad \ufffd\ufffd title", body)

    def test_undecodable_entry_can_be_requested_directly(self):
        self.write_file(os.path.join("entries", "bad.txt"),
                        b"Bad \xff\xfe title\n<p>Damaged</p>\n", mode="wb")
        status, body = self.render("/bad.html")
        self.eq_(status, "200 OK")
        self.assertIn("Bad \ufffd\ufffd title", body)

    def test_entry_in_the_blog_encoding_is_read(self):
        self.write_file(os.path.join("entries", "jp.txt"),
                        "\u65e5\u672c\u8a9e\n<p>\u672c\u6587</p>\n"
                        .encode("euc_jp"), mode="wb")
        status, body = self.render(blog_encoding="euc_jp")
        self.eq_(status, "200 OK")
        self.assertIn("\u65e5\u672c\u8a9e", body)
        self.assertIn("\u672c\u6587", body)
