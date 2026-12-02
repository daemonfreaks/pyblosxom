#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests that values taken from the request reach the page as text,
not as markup, and that ordinary pages render as before."""

import html
import io
import os
import re
import time
import xml.etree.ElementTree as ET

from Pyblosxom import plugin_utils, tools
from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.tests import UnitTestBase


# the head templates as they were shipped before the template
# variables taken from the request were escaped; blogs created with
# "pyblosxom-cmd create" have copies of these
OLD_HTML_HEAD = """<html>
<head>
  <title>$(blog_title) : $(pi_bl)</title>
</head>
<body>
<h1>$(blog_title)</h1>
"""

OLD_ATOM_HEAD = """<?xml version="1.0" encoding="$blog_encoding"?>

<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="$(blog_language)">
<title type="text">$(escape(blog_title))</title>
<id>$(url)</id>
<link rel="alternate" type="text/html" href="$(base_url)" />
<link rel="self" type="application/atom+xml" href="$(url)" />
<author>
<name>$(escape(blog_author))</name>
<uri>$(escape(url))</uri>
</author>
<updated>$(latest_w3cdate)</updated>
"""

MARKUP = '<script>alert("x")</script>'

ENTRY_TIME = time.mktime((2024, 5, 6, 12, 0, 0, 0, 0, -1))

# category names that are legitimate and must keep working
CATEGORIES = ["cat", "日記", "a&b+c d~e"]


class RequestOutputTestBase(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        self.datadir = os.path.join(self.get_temp_dir(), "entries")

        # a request replaces the configuration and the plugins that
        # these modules hold; put them back for the other tests
        self.addCleanup(setattr, tools, "_config", tools._config)
        for name in ("plugins", "callbacks", "bad_plugins"):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))

    def write_entry(self, path, title="First post"):
        filename = os.path.join(self.datadir, *path.split("/"))
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            f.write("%s\n<p>Hello there</p>\n" % title)
        os.utime(filename, (ENTRY_TIME, ENTRY_TIME))

    def write_flavour(self, taste, template, text):
        flavdir = os.path.join(self.get_temp_dir(), "flavours",
                               taste + ".flav")
        os.makedirs(flavdir, exist_ok=True)
        with open(os.path.join(flavdir, template), "w") as f:
            f.write(text)
        return os.path.dirname(flavdir)

    def render(self, path_info="/", query_string="", environ=None,
               **config):
        config.setdefault("datadir", self.datadir)
        config.setdefault("blog_title", "Test blog")
        config.setdefault("blog_encoding", "utf-8")
        config.setdefault("base_url", "http://example.com/blog")
        if config["base_url"] is None:
            del config["base_url"]
        env = {"REQUEST_METHOD": "GET",
               "PATH_INFO": path_info,
               "QUERY_STRING": query_string,
               "HTTP_HOST": "example.com",
               "wsgi.url_scheme": "http",
               "wsgi.input": io.BytesIO()}
        env.update(environ or {})
        p = Pyblosxom(config, env)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.status, response.read()

    def title(self, body):
        return re.search(r"<title>(.*?)</title>", body, re.S).group(1)

    def assert_no_markup(self, body):
        self.assertNotIn("<script", body)
        self.assertNotIn('"x"', body)


class TestHtmlFlavour(RequestOutputTestBase):
    def test_markup_in_path_on_404_page(self):
        self.write_entry("cat/first.txt")
        status, body = self.render("/" + MARKUP)
        self.eq_(status, "404 Not Found")
        self.assert_no_markup(body)
        self.eq_(html.unescape(self.title(body)), "Test blog : " + MARKUP)

    def test_markup_after_category_and_date(self):
        self.write_entry("cat/first.txt")
        for path in ("/cat/" + MARKUP, "/cat/2024/" + MARKUP,
                     "/2024/05/" + MARKUP, '/cat/x"y/index.html'):
            status, body = self.render(path)
            self.assert_no_markup(body)
            self.assertNotIn('x"y', self.title(body))

    def test_legitimate_paths(self):
        for category in CATEGORIES:
            self.write_entry(category + "/first.txt")

        paths = ["/", "/index.html", "/2024", "/2024/05", "/2024/May",
                 "/2024/05/06", "/cat/2024/05"]
        for category in CATEGORIES:
            paths += ["/" + category, "/" + category + "/",
                      "/" + category + "/first.html",
                      "/" + category + "/first"]

        for path in paths:
            status, body = self.render(path)
            self.eq_(status, "200 OK", path)
            self.assertIn("First post", body, path)
            title = html.unescape(self.title(body))
            self.assertTrue(title.startswith("Test blog : "), path)
            # the path shown is the one requested, without the
            # categories and dates being changed
            shown = title[len("Test blog : "):]
            self.assertIn(shown.strip("/"), path.strip("/"), path)

    def test_flavour_from_query_string_is_not_markup(self):
        self.write_entry("cat/first.txt")
        status, body = self.render("/cat/first", "flav=" + MARKUP)
        self.eq_(status, "404 Not Found")
        self.assert_no_markup(body)
        self.assertIn("does not exist", body)

    def test_host_header_is_not_markup(self):
        self.write_entry("cat/first.txt")
        status, body = self.render(
            "/cat/first.html", base_url=None,
            environ={"HTTP_HOST": 'evil"><script>alert("x")</script>',
                     "SCRIPT_NAME": "/blog"})
        self.eq_(status, "200 OK")
        self.assert_no_markup(body)

    def test_ordinary_host_header(self):
        self.write_entry("cat/first.txt")
        for host in ("example.com", "example.com:8080", "[::1]:8080",
                     "my-blog.example.com"):
            status, body = self.render(
                "/cat/first.html", base_url=None,
                environ={"HTTP_HOST": host, "SCRIPT_NAME": "/~joe/blog"})
            self.eq_(status, "200 OK")
            self.assertIn('href="http://%s/~joe/blog/"' % host, body)


class TestAtomFlavour(RequestOutputTestBase):
    def feed_id(self, body):
        root = ET.fromstring(body)
        return root.find("{http://www.w3.org/2005/Atom}id").text

    def test_markup_in_path(self):
        self.write_entry("cat/first.txt")
        for path in ("/" + MARKUP + "/index.atom",
                     '/a"><x y="/index.atom',
                     "/cat/" + MARKUP + "/index.atom"):
            status, body = self.render(path)
            self.assert_no_markup(body)
            self.assertNotIn("<x", body)
            # the feed is well-formed XML
            self.feed_id(body)

    def test_legitimate_paths(self):
        for category in CATEGORIES:
            self.write_entry(category + "/first.txt")

        expected = {
            "/index.atom": "http://example.com/blog/index.atom",
            "/cat/index.atom": "http://example.com/blog/cat/index.atom",
            "/2024/05/index.atom":
                "http://example.com/blog/2024/05/index.atom",
            "/日記/index.atom": "http://example.com/blog/日記/index.atom",
            "/日記/first.atom": "http://example.com/blog/日記/first.atom",
            "/a&b+c d~e/index.atom":
                "http://example.com/blog/a%26b+c%20d~e/index.atom",
        }
        for path, url in expected.items():
            status, body = self.render(path)
            self.eq_(status, "200 OK", path)
            self.assertIn("First post", body, path)
            self.eq_(self.feed_id(body), url)


class TestOldTemplates(RequestOutputTestBase):
    """Blogs that have their own copies of the templates as they were
    shipped before are protected without editing them."""

    def render_old(self, path, **kw):
        flavourdir = self.write_flavour("html", "head", OLD_HTML_HEAD)
        self.write_flavour("atom", "head", OLD_ATOM_HEAD)
        return self.render(path, flavourdir=flavourdir, **kw)

    def test_html_head(self):
        self.write_entry("cat/first.txt")
        status, body = self.render_old("/" + MARKUP)
        self.eq_(status, "404 Not Found")
        self.assert_no_markup(body)

    def test_atom_head(self):
        self.write_entry("cat/first.txt")
        status, body = self.render_old('/a"><x y="/' + MARKUP + "/index.atom")
        self.assert_no_markup(body)
        self.assertNotIn("<x", body)
        ET.fromstring(body)

    def test_html_output_is_unchanged(self):
        for category in CATEGORIES:
            self.write_entry(category + "/first.txt")
        for path, title in (("/cat/first.html", "/cat/first.html"),
                            ("/2024/05", "/2024/05"),
                            ("/cat", "/cat"),
                            ("/日記/first.html", "/日記/first.html"),
                            ("/日記", "/日記"),
                            ("/a&b+c d~e/first.html",
                             "/a&amp;b+c d~e/first.html")):
            status, body = self.render_old(path)
            self.eq_(status, "200 OK", path)
            self.eq_(self.title(body), "Test blog : " + title)

    def test_atom_output_is_unchanged(self):
        self.write_entry("cat/first.txt")
        self.write_entry("日記/first.txt")
        for path in ("/cat/index.atom", "/日記/index.atom"):
            status, body = self.render_old(path)
            self.eq_(status, "200 OK")
            self.assertIn("<id>http://example.com/blog%s</id>" % path, body)
            self.assertIn('href="http://example.com/blog%s"' % path, body)


class TestFilters(RequestOutputTestBase):
    """Filters get the value from the request, so templates that
    already escape it do not escape it twice."""

    def render_head(self, head, path):
        self.write_entry("cat/first.txt")
        flavourdir = self.write_flavour("html", "head", head)
        status, body = self.render(path, flavourdir=flavourdir)
        return body[:body.index("</head>")]

    def test_escape_is_not_doubled(self):
        body = self.render_head("<t>$(escape(pi_bl))</t></head>",
                                "/a&b/<i>")
        self.assertIn("<t>a&amp;b&#x2F;&lt;i&gt;</t>", body)

    def test_old_style_escaped_suffix(self):
        body = self.render_head("<t>$pi_bl_escaped</t></head>", "/a&b/<i>")
        self.assertIn("<t>a&amp;b&#x2F;&lt;i&gt;</t>", body)

    def test_plain_variable(self):
        body = self.render_head("<t>$(pi_bl)|$pi_bl|$(flavour)</t></head>",
                                "/a&b/<i>")
        self.assertIn("<t>a&amp;b/&lt;i&gt;|a&amp;b/&lt;i&gt;|html</t>",
                      body)

    def test_urlencode_gets_the_path(self):
        body = self.render_head("<t>$(urlencode(pi_bl))</t></head>",
                                "/a&b/<i>")
        self.assertIn("<t>a%26b/%3Ci%3E</t>", body)

    def test_url(self):
        body = self.render_head("<t>$(url)|$(escape(url))</t></head>",
                                "/a&b/<i>")
        self.assertIn("<t>http://example.com/blog/a%26b/%3Ci%3E|"
                      "http:&#x2F;&#x2F;example.com&#x2F;blog&#x2F;"
                      "a%26b&#x2F;%3Ci%3E</t>", body)
