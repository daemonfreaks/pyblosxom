#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for the paginate plugin."""

import contextlib
import html.parser
import io
import os
import time
import urllib.parse

from Pyblosxom import plugin_utils, pyblosxom, tools
from Pyblosxom.plugins import paginate
from Pyblosxom.pyblosxom import Pyblosxom, Request
from Pyblosxom.tests import UnitTestBase

# the test modules are all imported before any test runs, so this is
# still the real one
_run_callback = tools.run_callback

BASE_URL = "http://example.com/blog"

# 15 June 2004, 12:00 UTC: in June 2004 in every time zone
JUNE_2004 = 1087300800

DIARY = "日記"


class Page(html.parser.HTMLParser):
    """Collects the tags, the entry titles and the page navigation
    links of a rendered page."""
    def __init__(self, text):
        html.parser.HTMLParser.__init__(self, convert_charrefs=True)
        self.tags = []
        self.entries = []
        self.links = []
        self._in = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, attrs))
        self._in = tag
        if tag == "a":
            self.links.append([dict(attrs).get("href"), ""])

    def handle_endtag(self, tag):
        self._in = None

    def handle_data(self, data):
        if self._in == "p":
            self.entries.append(data)
        elif self._in == "a":
            self.links[-1][1] += data

    @property
    def hrefs(self):
        return [href for href, text in self.links]


class TestPageDisplay(UnitTestBase):
    def display(self, current, first=0, last=2, linkstyle=1,
                first_last=False):
        return str(paginate.PageDisplay(
            lambda page: "u%d" % page, current, first, last,
            "prev", "next", linkstyle, first_last, "first", "last"))

    def test_style_1(self):
        self.eq_(self.display(0),
                 ' Page 0 of 2  &nbsp;<a class="paginate" href="u1">next</a>')
        self.eq_(self.display(1),
                 '<a class="paginate" href="u0">prev</a>&nbsp;'
                 '  Page 1 of 2  '
                 '&nbsp;<a class="paginate" href="u2">next</a>')
        self.eq_(self.display(2),
                 '<a class="paginate" href="u1">prev</a>&nbsp;'
                 '  Page 2 of 2 ')

    def test_style_0(self):
        self.eq_(self.display(1, linkstyle=0),
                 '<a class="paginate" href="u0">prev</a>&nbsp; '
                 '<a class="paginate" href="u0">0</a> [1] '
                 '<a class="paginate" href="u2">2</a> '
                 '&nbsp;<a class="paginate" href="u2">next</a>')

    def test_first_last(self):
        self.eq_(self.display(2, first=1, last=4, first_last=True),
                 '<a class="paginate" href="u1">first</a>&nbsp; '
                 '<a class="paginate" href="u1">prev</a>&nbsp;'
                 '  Page 2 of 4  '
                 '&nbsp;<a class="paginate" href="u3">next</a> '
                 '&nbsp;<a class="paginate" href="u4">last</a>')
        # no first link on the first page, no last link on the last
        self.assertNotIn("first", self.display(0, first_last=True))
        self.assertNotIn("last", self.display(2, first_last=True))


class TestPageURLs(UnitTestBase):
    def page_url(self, path_info, query_string="", count_from=0,
                 base_url=BASE_URL):
        request = Request({"base_url": base_url},
                          {"PATH_INFO": path_info,
                           "QUERY_STRING": query_string}, {})
        page_url = paginate.dynamic_page_url(request, count_from)
        return [page_url(i) for i in range(count_from, count_from + 3)]

    def test_front_page(self):
        self.eq_(self.page_url("/"),
                 [BASE_URL + "/", BASE_URL + "/?page=1",
                  BASE_URL + "/?page=2"])
        self.eq_(self.page_url(""),
                 [BASE_URL, BASE_URL + "?page=1", BASE_URL + "?page=2"])

    def test_count_from(self):
        self.eq_(self.page_url("/", count_from=1),
                 [BASE_URL + "/", BASE_URL + "/?page=2",
                  BASE_URL + "/?page=3"])

    def test_other_parameters_are_kept(self):
        self.eq_(self.page_url("/", "flav=rss&page=1&x=&page=2"),
                 [BASE_URL + "/?flav=rss&amp;x=",
                  BASE_URL + "/?flav=rss&amp;x=&amp;page=1",
                  BASE_URL + "/?flav=rss&amp;x=&amp;page=2"])

    def test_values_are_encoded(self):
        urls = self.page_url('/a b&"<c>/' + DIARY,
                             "q=%3Cb%3E%22'%26+x&%E6%97%A5=%25")
        self.eq_(urls[1],
                 BASE_URL + "/a%20b%26%22%3Cc%3E/" + DIARY +
                 "?q=%3Cb%3E%22%27%26%20x&amp;%E6%97%A5=%25&amp;page=1")

    def test_base_url_is_escaped(self):
        self.eq_(self.page_url("/", base_url='http://x/"><b>')[1],
                 "http://x/&quot;&gt;&lt;b&gt;/?page=1")


class PaginateTestBase(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        self.base = os.path.join(self.get_temp_dir(), "blog")
        self.datadir = os.path.join(self.base, "entries")
        self.flavourdir = os.path.join(self.base, "flavours")
        os.makedirs(self.datadir)

        for flavour in ("html", "rss"):
            d = os.path.join(self.flavourdir, flavour + ".flav")
            os.makedirs(d)
            for name, text in (("content_type", "text/html"),
                               ("head", "<nav>$(page_navigation)</nav>\n"),
                               ("date_head", ""), ("date_foot", ""),
                               ("story", "<p>$(title)</p>\n"),
                               ("foot", "<i>%s</i>\n" % flavour)):
                with open(os.path.join(d, name), "w") as f:
                    f.write(text)

        # a request replaces the configuration and the plugins that
        # these modules hold; put them back for the other tests.
        # plugins are loaded only once per process, so start each
        # test without any.
        self.addCleanup(setattr, tools, "_config", tools._config)
        for name, empty in (("plugins", []), ("callbacks", {}),
                            ("bad_plugins", [])):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))
            setattr(plugin_utils, name, empty)

        # PluginTest leaves a frozen clock and a wrapped run_callback
        # behind in these modules; use the real ones
        for module in (pyblosxom, tools):
            self.addCleanup(setattr, module, "time", module.time)
            module.time = time
        self.addCleanup(setattr, tools, "run_callback", tools.run_callback)
        tools.run_callback = _run_callback

    def write_entries(self, category, count, start=JUNE_2004):
        """Writes entries E1 (the newest) to E<count> in category."""
        for i in range(1, count + 1):
            path = os.path.join(self.datadir, category, "e%d.txt" % i)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("E%d\nbody\n" % i)
            mtime = start - i * 60
            os.utime(path, (mtime, mtime))

    def config(self, **config):
        config.setdefault("datadir", self.datadir)
        config.setdefault("flavourdir", self.flavourdir)
        config.setdefault("blog_title", "Test blog")
        config.setdefault("base_url", BASE_URL)
        config.setdefault("num_entries", 3)
        config.setdefault("load_plugins", ["Pyblosxom.plugins.paginate"])
        config.setdefault("plugin_dirs", [])
        return config

    def render(self, path_info="/", query_string="", environ=None,
               **config):
        env = {"REQUEST_METHOD": "GET",
               "PATH_INFO": path_info,
               "QUERY_STRING": query_string,
               "HTTP_HOST": "example.com",
               "wsgi.url_scheme": "http",
               "wsgi.input": io.BytesIO()}
        env.update(environ or {})
        p = Pyblosxom(self.config(**config), env)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.status, response.read()

    def get(self, path_info="/", query_string="", **config):
        """Renders a page that has to exist and parses it."""
        status, body = self.render(path_info, query_string, **config)
        self.eq_(status, "200 OK", (path_info, query_string))
        page = Page(body)
        # only the tags of the templates and the links of the page
        # navigation, with nothing but class and href
        for tag, attrs in page.tags:
            self.assertIn(tag, ("nav", "p", "a", "i"), body)
            if tag == "a":
                self.eq_([name for name, value in attrs],
                         ["class", "href"], body)
                self.eq_(attrs[0], ("class", "paginate"), body)
            else:
                self.eq_(attrs, [], body)
        return page

    def follow(self, href, **config):
        """Renders the page that a link points to."""
        url = urllib.parse.urlsplit(href)
        self.eq_("%s://%s" % (url.scheme, url.netloc), "http://example.com")
        self.assertTrue(url.path.startswith("/blog"), href)
        return self.get(urllib.parse.unquote(url.path[len("/blog"):]),
                        url.query, **config)

    def entries(self, first, last):
        return ["E%d" % i for i in range(first, last + 1)]


class TestDynamicPaging(PaginateTestBase):
    def setUp(self):
        PaginateTestBase.setUp(self)
        self.write_entries("", 4)
        self.write_entries("cat", 3)

    # 7 entries on the front page, 3 a page: E1-E3 on page 0, E4-E6 on
    # page 1, E7 on page 2.  cat/eN is a bit older than eN.

    def test_front_page(self):
        page = self.get("/")
        self.eq_(len(page.entries), 3)
        self.eq_(page.links, [[BASE_URL + "/?page=1", ">>"]])

        page = self.get("/", "page=1")
        self.eq_(len(page.entries), 3)
        self.eq_(page.hrefs, [BASE_URL + "/", BASE_URL + "/?page=2"])

        page = self.get("/", "page=2")
        self.eq_(len(page.entries), 1)
        self.eq_(page.hrefs, [BASE_URL + "/?page=1"])

    def test_every_entry_is_on_exactly_one_page(self):
        seen = []
        for q in ("", "page=1", "page=2"):
            seen.extend(self.get("/", q).entries)
        self.eq_(sorted(seen), sorted(["E1", "E1", "E2", "E2", "E3", "E3",
                                       "E4"]))
        # newest first: e1, cat/e1, e2, cat/e2, ...
        self.eq_(seen, ["E1", "E1", "E2", "E2", "E3", "E3", "E4"])

    def test_following_the_links(self):
        page = self.get("/")
        first = page.entries
        page = self.follow(page.hrefs[-1])
        second = page.entries
        page = self.follow(page.hrefs[-1])
        self.eq_(page.entries, ["E4"])
        page = self.follow(page.hrefs[0])
        self.eq_(page.entries, second)
        page = self.follow(page.hrefs[0])
        self.eq_(page.entries, first)

    def test_link_style_0_and_first_last(self):
        config = dict(paginate_linkstyle=0, paginate_first_last=1)
        page = self.get("/", "page=1", **config)
        self.eq_(page.links,
                 [[BASE_URL + "/", "<<<"],
                  [BASE_URL + "/", "<<"],
                  [BASE_URL + "/", "0"],
                  [BASE_URL + "/?page=2", "2"],
                  [BASE_URL + "/?page=2", ">>"],
                  [BASE_URL + "/?page=2", ">>>"]])
        for href in page.hrefs:
            self.follow(href, **config)

    def test_count_from_1(self):
        page = self.get("/", paginate_count_from=1)
        self.eq_(page.hrefs, [BASE_URL + "/?page=2"])
        self.assertIn("Page 1 of 3", self.render(
            "/", paginate_count_from=1)[1])
        page = self.get("/", "page=3", paginate_count_from=1)
        self.eq_(page.entries, ["E4"])
        self.eq_(page.hrefs, [BASE_URL + "/?page=2"])
        page = self.get("/", "page=2", paginate_count_from=1)
        self.eq_(page.hrefs, [BASE_URL + "/", BASE_URL + "/?page=3"])
        self.eq_(self.render("/", "page=0", paginate_count_from=1)[0],
                 "404 Not Found")

    def test_category(self):
        page = self.get("/cat/")
        self.eq_(page.entries, ["E1", "E2", "E3"])
        self.eq_(page.hrefs, [])

        page = self.get("/cat/", num_entries=2)
        self.eq_(page.entries, ["E1", "E2"])
        self.eq_(page.hrefs, [BASE_URL + "/cat/?page=1"])
        page = self.follow(page.hrefs[0], num_entries=2)
        self.eq_(page.entries, ["E3"])
        self.eq_(page.hrefs, [BASE_URL + "/cat/"])

        # without the trailing slash
        page = self.get("/cat", num_entries=2)
        self.eq_(page.hrefs, [BASE_URL + "/cat?page=1"])
        self.eq_(self.follow(page.hrefs[0], num_entries=2).entries, ["E3"])

    def test_non_ascii_category(self):
        self.write_entries(DIARY, 5)
        page = self.get("/%s/" % DIARY)
        self.eq_(page.entries, ["E1", "E2", "E3"])
        self.eq_(page.hrefs, [BASE_URL + "/%s/?page=1" % DIARY])
        page = self.follow(page.hrefs[0])
        self.eq_(page.entries, ["E4", "E5"])
        self.eq_(page.hrefs, [BASE_URL + "/%s/" % DIARY])

    def test_category_that_needs_escaping(self):
        name = "a&b c'\"<d>"
        try:
            self.write_entries(name, 4)
        except OSError:
            self.skipTest("the file system doesn't allow %r" % name)
        page = self.get("/%s/" % name, "x=%3Cb%3E%22")
        self.eq_(page.entries, ["E1", "E2", "E3"])
        self.eq_(page.hrefs,
                 [BASE_URL + "/a%26b%20c%27%22%3Cd%3E/?x=%3Cb%3E%22&page=1"])
        page = self.follow(page.hrefs[0])
        self.eq_(page.entries, ["E4"])
        self.eq_(page.hrefs,
                 [BASE_URL + "/a%26b%20c%27%22%3Cd%3E/?x=%3Cb%3E%22"])

    def test_query_string_that_needs_escaping(self):
        status, body = self.render(
            "/", '"><script>=1&x="><b x=1>&page=1')
        self.assertNotIn("<script", body)
        self.assertNotIn("<b ", body)
        page = self.get("/", '"><script>=1&x="><b x=1>&page=1')
        self.eq_(page.hrefs,
                 [BASE_URL + "/?%22%3E%3Cscript%3E=1&x=%22%3E%3Cb%20x%3D1%3E",
                  BASE_URL + "/?%22%3E%3Cscript%3E=1&x=%22%3E%3Cb%20x%3D1%3E"
                  "&page=2"])

    def test_base_url_that_needs_escaping(self):
        status, body = self.render("/", base_url='http://example.com/"><b>')
        self.assertNotIn("<b>", body)
        self.assertIn('href="http://example.com/&quot;&gt;&lt;b&gt;/?page=1"',
                      body)

    def test_date_archive(self):
        # date archives aren't cut down by default, so they aren't paged
        page = self.get("/2004/06")
        self.eq_(len(page.entries), 7)
        self.eq_(page.hrefs, [])

        page = self.get("/2004/06", truncate_date=True)
        self.eq_(len(page.entries), 3)
        self.eq_(page.hrefs, [BASE_URL + "/2004/06?page=1"])
        page = self.follow(page.hrefs[0], truncate_date=True)
        self.eq_(len(page.entries), 3)
        page = self.follow(page.hrefs[-1], truncate_date=True)
        self.eq_(page.entries, ["E4"])

    def test_date_archive_in_category(self):
        page = self.get("/cat/2004/06", num_entries=2, truncate_date=True)
        self.eq_(page.entries, ["E1", "E2"])
        self.eq_(page.hrefs, [BASE_URL + "/cat/2004/06?page=1"])
        page = self.follow(page.hrefs[0], num_entries=2, truncate_date=True)
        self.eq_(page.entries, ["E3"])

    def test_no_truncation_no_paging(self):
        page = self.get("/", truncate_frontpage=False)
        self.eq_(len(page.entries), 7)
        self.eq_(page.hrefs, [])
        page = self.get("/cat/", num_entries=2, truncate_category=False)
        self.eq_(page.entries, ["E1", "E2", "E3"])
        self.eq_(page.hrefs, [])

    def test_single_entry(self):
        page = self.get("/e1.html")
        self.eq_(page.entries, ["E1"])
        self.eq_(page.hrefs, [])

    def test_flavour_in_path(self):
        page = self.get("/index.rss")
        self.assertIn(("i", []), page.tags)
        self.eq_(page.hrefs, [BASE_URL + "/index.rss?page=1"])
        page = self.follow(page.hrefs[0])
        self.eq_(page.hrefs, [BASE_URL + "/index.rss",
                              BASE_URL + "/index.rss?page=2"])
        status, body = self.render("/index.rss", "page=1")
        self.assertIn("<i>rss</i>", body)

        page = self.get("/cat/index.rss", num_entries=2)
        self.eq_(page.hrefs, [BASE_URL + "/cat/index.rss?page=1"])
        self.eq_(self.follow(page.hrefs[0], num_entries=2).entries, ["E3"])

    def test_flavour_in_query_string(self):
        page = self.get("/", "flav=rss")
        self.eq_(page.hrefs, [BASE_URL + "/?flav=rss&page=1"])
        status, body = self.render("/", "flav=rss")
        self.assertIn('href="%s/?flav=rss&amp;page=1"' % BASE_URL, body)
        status, body = self.render("/", "page=1&flav=rss")
        self.assertIn("<i>rss</i>", body)
        self.assertIn('href="%s/?flav=rss"' % BASE_URL, body)
        self.assertIn('href="%s/?flav=rss&amp;page=2"' % BASE_URL, body)

    def test_page_parameter_that_is_not_a_number(self):
        first = self.get("/").entries
        for q in ("page=", "page=abc", "page=1.5", "page=%201", "page=+1",
                  "page=0x1", "page=%D9%A1", "page=%00", "page=1e3"):
            page = self.get("/", q)
            self.eq_(page.entries, first, q)
            self.eq_(page.hrefs, [BASE_URL + "/?page=1"], q)

    def test_repeated_page_parameter_uses_the_first(self):
        page = self.get("/", "page=2&page=1")
        self.eq_(page.entries, ["E4"])
        page = self.get("/", "page=abc&page=2")
        self.eq_(len(page.entries), 3)

    def test_page_that_does_not_exist(self):
        for q in ("page=3", "page=-1", "page=100",
                  "page=" + "9" * 5000, "page=-" + "9" * 5000,
                  "page=999999999999999"):
            status, body = self.render("/", q)
            self.eq_(status, "404 Not Found", q)
        self.eq_(self.get("/", "page=000").entries, self.get("/").entries)
        self.eq_(self.get("/", "page=-0").entries, self.get("/").entries)
        self.eq_(self.get("/", "page=02").entries, ["E4"])

    def test_page_parameter_is_ignored_without_paging(self):
        page = self.get("/cat/", "page=5")
        self.eq_(page.entries, ["E1", "E2", "E3"])

    def test_page_that_is_an_uploaded_file(self):
        boundary = "XyZ"
        payload = ("--%s\r\n"
                   'Content-Disposition: form-data; name="page"; '
                   'filename="f.txt"\r\n'
                   "Content-Type: text/plain\r\n\r\n"
                   "1\r\n--%s--\r\n" % (boundary, boundary)).encode()
        status, body = self.render(
            "/", environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": "multipart/form-data; boundary=" + boundary,
                "CONTENT_LENGTH": str(len(payload)),
                "wsgi.input": io.BytesIO(payload)})
        self.eq_(status, "200 OK")
        page = Page(body)
        self.eq_(page.entries, self.get("/").entries)

    def test_page_in_post_body_is_not_put_into_links(self):
        payload = b"page=1&secret=x"
        status, body = self.render(
            "/", "a=b", environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": "application/x-www-form-urlencoded",
                "CONTENT_LENGTH": str(len(payload)),
                "wsgi.input": io.BytesIO(payload)})
        self.eq_(status, "200 OK")
        self.eq_(Page(body).hrefs, [BASE_URL + "/?a=b",
                                    BASE_URL + "/?a=b&page=2"])

    def test_unusable_configuration(self):
        page = self.get("/", "page=1", paginate_linkstyle="x",
                        paginate_count_from="1")
        self.eq_(page.hrefs, [BASE_URL + "/", BASE_URL + "/?page=2"])
        page = self.get("/", paginate_linkstyle=5)
        self.eq_(page.hrefs, [BASE_URL + "/?page=1"])


class TestStaticRendering(PaginateTestBase):
    def setUp(self):
        PaginateTestBase.setUp(self)
        self.static_dir = os.path.join(self.base, "static")
        self.write_entries("", 4)
        self.write_entries("cat", 3)

    def render_static(self, **config):
        config = self.config(static_dir=self.static_dir,
                             static_yearindexes=False,
                             static_monthnames=False, **config)
        p = Pyblosxom(config, {})
        with contextlib.redirect_stdout(io.StringIO()):
            p.run_static_renderer()

    def read(self, path):
        with open(os.path.join(self.static_dir, path)) as f:
            return Page(f.read())

    def test_static_pages(self):
        self.render_static()
        page = self.read("index.html")
        self.eq_(len(page.entries), 3)
        self.eq_(page.hrefs, [BASE_URL + "/index_page1.html"])
        page = self.read("index_page1.html")
        self.eq_(len(page.entries), 3)
        self.eq_(page.hrefs, [BASE_URL + "/index.html",
                              BASE_URL + "/index_page2.html"])
        page = self.read("index_page2.html")
        self.eq_(page.entries, ["E4"])
        self.eq_(page.hrefs, [BASE_URL + "/index_page1.html"])
        self.assertFalse(os.path.exists(
            os.path.join(self.static_dir, "index_page3.html")))

        # three entries in cat: one page
        self.eq_(self.read("cat/index.html").hrefs, [])
        self.assertFalse(os.path.exists(
            os.path.join(self.static_dir, "cat", "index_page1.html")))

    def test_static_pages_in_category(self):
        self.render_static(num_entries=2, paginate_count_from=1)
        page = self.read("cat/index.html")
        self.eq_(page.entries, ["E1", "E2"])
        self.eq_(page.hrefs, [BASE_URL + "/cat/index_page2.html"])
        page = self.read("cat/index_page2.html")
        self.eq_(page.entries, ["E3"])
        self.eq_(page.hrefs, [BASE_URL + "/cat/index.html"])

    def test_static_page_path(self):
        def pathinfo(path):
            request = Request({}, {"PATH_INFO": path}, {"STATIC": 1})
            paginate.cb_pathinfo({"request": request})
            return (request.get_http()["PATH_INFO"],
                    request.get_data().get("paginate_page"))

        self.eq_(pathinfo("/index_page2.html"), ("/index.html", 2))
        self.eq_(pathinfo("/cat/index_page10.rss"), ("/cat/index.rss", 10))
        self.eq_(pathinfo("/cat/index_page3"), ("/cat/index", 3))
        # only an index is paged
        for path in ("/my_page2.html", "/x_page1/e1.html",
                     "/a_b_page2.html", "/index_pagex.html",
                     "/index_page.html", "/index_page2.html/x",
                     "/index_page" + "9" * 100 + ".html"):
            self.eq_(pathinfo(path), (path, None), path)

        # not during dynamic rendering
        request = Request({}, {"PATH_INFO": "/index_page2.html"}, {})
        paginate.cb_pathinfo({"request": request})
        self.eq_(request.get_http()["PATH_INFO"], "/index_page2.html")

    def test_no_static_pages_for_a_url_with_a_query_string(self):
        request = Request({}, {"PATH_INFO": "/index.html"}, {"STATIC": 1})
        self.assertIsNotNone(paginate.static_page_path(request, 0))
        request = Request({}, {"PATH_INFO": "/index.html",
                               "QUERY_STRING": "flav=rss"}, {"STATIC": 1})
        self.assertIsNone(paginate.static_page_path(request, 0))

    def test_verify_installation(self):
        def verify(config):
            with contextlib.redirect_stdout(io.StringIO()):
                return paginate.verify_installation(Request(config, {}, {}))

        # num_entries defaults to 5
        self.assertTrue(verify({}))
        self.assertTrue(verify({"num_entries": 3}))
        self.assertFalse(verify({"num_entries": 0}))
        self.assertFalse(verify({"num_entries": "x"}))
