#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests that a request path can only name files below the
directories it is meant for."""

import io
import os
import time
import urllib.parse

from Pyblosxom import plugin_utils, pyblosxom, tools
from Pyblosxom.plugins import comments
from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.tests import UnitTestBase

SECRET = "Outside text"

# the test modules are all imported before any test runs, so this is
# still the real one
_run_callback = tools.run_callback


class RequestTestBase(UnitTestBase):
    """Builds a blog in a temporary directory with files next to the
    datadir that no request may reach.

    Layout::

        entries/          the datadir
        entries2/         a sibling whose name starts like the datadir
        outside/          a directory next to the datadir
        comments/         the comment_dir
    """
    def setUp(self):
        UnitTestBase.setUp(self)
        self.base = os.path.join(self.get_temp_dir(), "blog")
        self.datadir = os.path.join(self.base, "entries")
        self.comment_dir = os.path.join(self.base, "comments")
        os.makedirs(self.datadir)
        os.makedirs(self.comment_dir)

        self.write(os.path.join(self.base, "outside", "secret.txt"),
                   "Outside title", SECRET)
        self.write(os.path.join(self.base, "entries2", "secret.txt"),
                   "Sibling title", SECRET)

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
        for module in (pyblosxom, tools, comments):
            self.addCleanup(setattr, module, "time", module.time)
            module.time = time
        self.addCleanup(setattr, tools, "run_callback", tools.run_callback)
        tools.run_callback = _run_callback

    def write(self, path, title, body, mtime=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("%s\n<p>%s</p>\n" % (title, body))
        if mtime is not None:
            os.utime(path, (mtime, mtime))

    def write_entry(self, relpath, title="Entry", body="Inside text",
                    mtime=None):
        self.write(os.path.join(self.datadir, relpath), title, body, mtime)

    def render(self, path_info="/", query_string="", method="GET",
               form=None, **config):
        config.setdefault("datadir", self.datadir)
        config.setdefault("blog_title", "Test blog")
        config.setdefault("base_url", "http://example.com/blog")
        body = b""
        if form is not None:
            body = urllib.parse.urlencode(form).encode("utf-8")
        environ = {"REQUEST_METHOD": method,
                   "PATH_INFO": path_info,
                   "QUERY_STRING": query_string,
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "CONTENT_TYPE": "application/x-www-form-urlencoded",
                   "CONTENT_LENGTH": str(len(body)),
                   "wsgi.input": io.BytesIO(body)}
        p = Pyblosxom(config, environ)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.status, response.read()

    def files_under(self, path):
        found = []
        for dirpath, dirnames, filenames in os.walk(path):
            found.extend(os.path.join(dirpath, f) for f in filenames)
        return sorted(found)


class TestPathInfoOutsideDatadir(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.write_entry("first.txt", "First post")
        self.write_entry("cat/second.txt", "Second post")

    def assert_not_found(self, path_info, **kwargs):
        status, body = self.render(path_info, **kwargs)
        self.eq_(status, "404 Not Found", repr(path_info))
        self.assertNotIn(SECRET, body, repr(path_info))

    def test_file_outside_datadir(self):
        self.assert_not_found("/../outside/secret")
        self.assert_not_found("/../outside/secret.html")
        self.assert_not_found("/../outside/secret.rss")

    def test_directory_outside_datadir(self):
        self.assert_not_found("/../outside/")
        self.assert_not_found("/../outside")
        self.assert_not_found("/../outside/index.html")
        self.assert_not_found("/../outside/index.rss")

    def test_parent_of_datadir(self):
        # walking the parent would list outside/ and entries2/
        self.assert_not_found("/..")
        self.assert_not_found("/../")
        self.assert_not_found("/cat/../..")

    def test_dotdot_in_the_middle(self):
        self.assert_not_found("/cat/../../outside/secret")
        self.assert_not_found("/cat/../../outside/")

    def test_leaving_and_reentering_the_datadir(self):
        status, body = self.render("/../entries/first")
        self.eq_(status, "404 Not Found")
        status, body = self.render("/../entries/")
        self.eq_(status, "404 Not Found")

    def test_sibling_with_datadir_name_as_prefix(self):
        self.assert_not_found("/../entries2/secret")
        self.assert_not_found("/../entries2/")

    def test_backslashes(self):
        self.assert_not_found("/..\\outside\\secret")
        self.assert_not_found("/cat\\..\\..\\outside\\secret")
        self.assert_not_found("\\..\\outside\\secret")

    def test_mixed_and_repeated_slashes(self):
        self.assert_not_found("//../outside/secret")
        self.assert_not_found("/..//outside//secret")
        self.assert_not_found("/./../outside/./secret")
        self.assert_not_found("/../\\outside/secret")

    def test_trailing_dotdot(self):
        self.assert_not_found("/cat/..")
        self.assert_not_found("/cat/../")

    def test_date_after_dotdot(self):
        # the date of the file outside, so that the archive would
        # list it
        secret = os.path.join(self.base, "outside", "secret.txt")
        mtime = time.localtime(os.stat(secret).st_mtime)
        self.assert_not_found(time.strftime("/../outside/%Y", mtime))
        self.assert_not_found(time.strftime("/../outside/%Y/%m", mtime))
        self.assert_not_found(time.strftime("/cat/../../outside/%Y/", mtime))

    def test_percent_decoded_input(self):
        # servers hand PATH_INFO on percent-decoded
        for raw in ("/%2e%2e/outside/secret",
                    "/%2E%2E%2Foutside%2Fsecret",
                    "/cat/%2e%2e/%2e%2e/outside/",
                    "/..%5coutside%5csecret"):
            self.assert_not_found(urllib.parse.unquote(raw))

    def test_absolute_path(self):
        secret = os.path.join(self.base, "outside", "secret")
        self.assert_not_found(secret)
        self.assert_not_found("//" + secret.lstrip("/"))

    def test_nul_byte(self):
        self.assert_not_found("/first\0")
        self.assert_not_found("/../outside/secret\0")


class TestFlavourName(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.write_entry("first.txt", "First post")
        # templates for a flavour named "../evil", outside the datadir
        evil = os.path.join(self.base, "evil.flav")
        os.makedirs(evil)
        for name, text in (("content_type", "text/plain"),
                           ("head", SECRET), ("story", SECRET),
                           ("foot", SECRET)):
            with open(os.path.join(evil, name), "w") as f:
                f.write(text + "\n")

    def test_flavour_with_path_in_query_string(self):
        for flav in ("../evil", "..\\evil", "x/../../evil"):
            status, body = self.render(
                "/", query_string=urllib.parse.urlencode({"flav": flav}))
            # it is treated like any flavour that doesn't exist
            self.eq_(status, "404 Not Found", flav)
            self.assertNotIn(SECRET, body, flav)

    def test_flavour_in_query_string_still_works(self):
        status, body = self.render("/", query_string="flav=rss")
        self.eq_(status, "200 OK")
        self.assertIn("<rss", body)

    def test_repeated_flavour_uses_the_first(self):
        status, body = self.render("/", query_string="flav=rss&flav=html")
        self.eq_(status, "200 OK")
        self.assertIn("<rss", body)
        status, body = self.render("/", query_string="flav=html&flav=rss")
        self.eq_(status, "200 OK")
        self.assertNotIn("<rss", body)

    def test_flavour_that_is_an_uploaded_file(self):
        # the default flavour is used instead of crashing
        boundary = "XyZ"
        payload = ("--%s\r\n"
                   'Content-Disposition: form-data; name="flav"; '
                   'filename="f.txt"\r\n'
                   "Content-Type: text/plain\r\n\r\n"
                   "rss\r\n--%s--\r\n" % (boundary, boundary)).encode()
        environ = {"REQUEST_METHOD": "POST",
                   "PATH_INFO": "/",
                   "QUERY_STRING": "",
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "CONTENT_TYPE": "multipart/form-data; boundary=" + boundary,
                   "CONTENT_LENGTH": str(len(payload)),
                   "wsgi.input": io.BytesIO(payload)}
        p = Pyblosxom({"datadir": self.datadir, "blog_title": "Test blog",
                       "base_url": "http://example.com/blog"}, environ)
        p.run()
        response = p.get_response()
        response.seek(0)
        self.eq_(response.status, "200 OK")
        self.assertNotIn("<rss", response.read())


class TestBaseUrlFromEnvironment(RequestTestBase):
    """base_url is not configured: it is composed from the environment."""
    def setUp(self):
        RequestTestBase.setUp(self)
        self.write_entry("first.txt", "First post")

    def base_url(self, **environ):
        env = {"REQUEST_METHOD": "GET",
               "PATH_INFO": "/",
               "QUERY_STRING": "flav=rss",
               "SCRIPT_NAME": "/blog",
               "wsgi.url_scheme": "http",
               "wsgi.input": io.BytesIO(b"")}
        env.update(environ)
        p = Pyblosxom({"datadir": self.datadir, "blog_title": "Test blog"},
                      env)
        p.run()
        response = p.get_response()
        response.seek(0)
        self.eq_(response.status, "200 OK")
        return p.get_request().get_configuration()["base_url"]

    def test_host_header(self):
        self.eq_(self.base_url(HTTP_HOST="example.com:8080",
                               SERVER_NAME="other", SERVER_PORT="81"),
                 "http://example.com:8080/blog")

    def test_server_name_and_port_without_host_header(self):
        self.eq_(self.base_url(SERVER_NAME="example.com", SERVER_PORT="8080"),
                 "http://example.com:8080/blog")

    def test_ipv6_server_name(self):
        self.eq_(self.base_url(SERVER_NAME="::1", SERVER_PORT="8080"),
                 "http://[::1]:8080/blog")
        self.eq_(self.base_url(SERVER_NAME="::1", SERVER_PORT="80"),
                 "http://[::1]/blog")
        self.eq_(self.base_url(SERVER_NAME="[::1]", SERVER_PORT="8080"),
                 "http://[::1]:8080/blog")

    def test_default_port_is_omitted(self):
        self.eq_(self.base_url(SERVER_NAME="example.com", SERVER_PORT="80"),
                 "http://example.com/blog")
        self.eq_(self.base_url(SERVER_NAME="example.com", SERVER_PORT="443",
                               **{"wsgi.url_scheme": "https"}),
                 "https://example.com/blog")
        # 443 is not the default for http
        self.eq_(self.base_url(SERVER_NAME="example.com", SERVER_PORT="443"),
                 "http://example.com:443/blog")

    def test_server_name_without_port(self):
        self.eq_(self.base_url(SERVER_NAME="example.com"),
                 "http://example.com/blog")

    def test_server_name_is_percent_encoded(self):
        self.eq_(self.base_url(SERVER_NAME='a"b', SERVER_PORT="8080"),
                 "http://a%22b:8080/blog")

    def test_no_host_information_at_all(self):
        # a relative base
        self.eq_(self.base_url(), "/blog")


class TestLegitimatePaths(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        july = time.mktime((2008, 7, 15, 12, 0, 0, 0, 0, -1))
        march = time.mktime((2009, 3, 1, 12, 0, 0, 0, 0, -1))
        self.write_entry("first.txt", "Root entry", mtime=july)
        self.write_entry("cat/second.txt", "Cat entry", mtime=july)
        self.write_entry("cat/sub/third.txt", "Sub entry", mtime=march)
        self.write_entry("v1.2/notes.txt", "Dotted dir entry")
        self.write_entry("a..b.txt", "Double dot entry")
        self.write_entry("cat/..hidden.txt", "Leading dots entry")

    def assert_found(self, path_info, present, absent=()):
        # show every entry, not only the first few
        status, body = self.render(path_info, num_entries=0)
        self.eq_(status, "200 OK", path_info)
        for title in present:
            self.assertIn(title, body, path_info)
        for title in absent:
            self.assertNotIn(title, body, path_info)
        return body

    def test_front_page(self):
        self.assert_found("/", ["Root entry", "Cat entry", "Sub entry"])
        self.assert_found("", ["Root entry"])

    def test_index_with_flavour(self):
        body = self.assert_found("/index.rss", ["Root entry"])
        self.assertIn("<rss", body)
        body = self.assert_found("/cat/index.rss", ["Cat entry"],
                                 ["Root entry"])
        self.assertIn("<rss", body)
        self.assert_found("/cat/index.html", ["Cat entry"], ["Root entry"])

    def test_category(self):
        self.assert_found("/cat", ["Cat entry", "Sub entry"], ["Root entry"])
        self.assert_found("/cat/", ["Cat entry", "Sub entry"],
                          ["Root entry"])

    def test_nested_category(self):
        self.assert_found("/cat/sub/", ["Sub entry"], ["Cat entry"])
        self.assert_found("//cat//sub//", ["Sub entry"], ["Cat entry"])

    def test_single_entry(self):
        self.assert_found("/first", ["Root entry"], ["Cat entry"])
        self.assert_found("/first.html", ["Root entry"], ["Cat entry"])
        self.assert_found("/cat/sub/third.html", ["Sub entry"],
                          ["Cat entry"])

    def test_date_archives(self):
        self.assert_found("/2008/", ["Root entry", "Cat entry"],
                          ["Sub entry"])
        self.assert_found("/2008/07/", ["Root entry", "Cat entry"],
                          ["Sub entry"])
        self.assert_found("/2008/Jul", ["Root entry"], ["Sub entry"])
        self.assert_found("/2009/", ["Sub entry"], ["Root entry"])
        self.assert_found("/cat/2008/", ["Cat entry"],
                          ["Root entry", "Sub entry"])

    def test_names_with_dots(self):
        self.assert_found("/v1.2/", ["Dotted dir entry"], ["Root entry"])
        self.assert_found("/v1.2/notes.html", ["Dotted dir entry"],
                          ["Root entry"])
        self.assert_found("/a..b.html", ["Double dot entry"],
                          ["Root entry"])
        self.assert_found("/a..b", ["Double dot entry"], ["Root entry"])
        self.assert_found("/cat/..hidden.html", ["Leading dots entry"],
                          ["Cat entry"])

    def test_dot_segments(self):
        self.assert_found("/./cat/./sub/", ["Sub entry"], ["Cat entry"])

    def test_missing_entry_is_a_404(self):
        status, body = self.render("/nothing-here.html")
        self.eq_(status, "404 Not Found")


class TestSymbolicLinks(RequestTestBase):
    """Symbolic links inside the datadir are the blog owner's choice
    and keep working; ``..`` is not allowed to go through them."""
    def setUp(self):
        RequestTestBase.setUp(self)
        if not hasattr(os, "symlink"):
            self.skipTest("no symbolic links")
        self.write(os.path.join(self.base, "elsewhere", "linked.txt"),
                   "Linked entry", "Linked text")
        self.write(os.path.join(self.base, "elsewhere", "..", "near.txt"),
                   "Near title", SECRET)
        self.write_entry("first.txt", "Root entry")
        try:
            os.symlink(os.path.join(self.base, "elsewhere"),
                       os.path.join(self.datadir, "linkedcat"))
        except (OSError, NotImplementedError):
            self.skipTest("cannot create symbolic links")

    def test_symlinked_category_works(self):
        status, body = self.render("/linkedcat/")
        self.eq_(status, "200 OK")
        self.assertIn("Linked entry", body)
        status, body = self.render("/linkedcat/linked.html")
        self.eq_(status, "200 OK")
        self.assertIn("Linked entry", body)

    def test_no_dotdot_through_symlink(self):
        for path_info in ("/linkedcat/../near", "/linkedcat/../outside/",
                          "/linkedcat/../../outside/secret"):
            status, body = self.render(path_info)
            self.eq_(status, "404 Not Found", path_info)
            self.assertNotIn(SECRET, body, path_info)


class TestCommentsOutsideCommentDir(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.write_entry("first.txt", "First post")
        self.form = {"title": "A title", "author": "Someone",
                     "body": "A comment"}

    def post(self, path_info):
        return self.render(path_info, method="POST", form=self.form,
                           load_plugins=["Pyblosxom.plugins.comments"],
                           plugin_dirs=[],
                           comment_dir=self.comment_dir)

    def test_comment_on_entry_is_written(self):
        status, body = self.post("/first")
        self.eq_(status, "200 OK")
        written = [f for f in self.files_under(self.comment_dir)
                   if f.endswith(".cmt") and "first-" in f]
        self.eq_(len(written), 1)

    def test_comment_outside_datadir_is_not_written(self):
        before = self.files_under(self.base)
        for path_info in ("/../outside/secret",
                          "/../outside/secret.html",
                          "/cat/../../outside/secret",
                          "/../entries2/secret",
                          urllib.parse.unquote("/%2e%2e/outside/secret")):
            status, body = self.post(path_info)
            self.eq_(status, "404 Not Found", path_info)
        self.eq_(self.files_under(self.base), before)


class TestTrackbackOutsideDatadir(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.write_entry("first.txt", "First post")
        from Pyblosxom.plugins import comments
        self.written = []
        # the trackback plugin hands the entry on to the comments
        # plugin; record which entry that would be
        comments.writeComment = (
            lambda request, config, data, cdict, encoding:
            self.written.append(data["entry_list"][0]["filename"]))
        self.addCleanup(delattr, comments, "writeComment")

    def trackback(self, path_info):
        return self.render(path_info, method="POST",
                           form={"url": "http://example.org/",
                                 "blog_name": "Other blog"},
                           load_plugins=["Pyblosxom.plugins.trackback"],
                           plugin_dirs=[])

    def test_trackback_to_entry(self):
        status, body = self.trackback("/trackback/first")
        self.assertIn("<error>0</error>", body)
        self.eq_(self.written,
                 [os.path.join(self.datadir, "first.txt")])

    def test_trackback_outside_datadir(self):
        secret = os.path.join(self.base, "outside", "secret")
        for path_info in ("/trackback/../outside/secret",
                          "/trackback/cat/../../outside/secret",
                          "/trackback/../entries2/secret",
                          "/trackback/" + secret,
                          "/trackback//" + secret):
            status, body = self.trackback(path_info)
            self.assertIn("<error>1</error>", body, path_info)
        self.eq_(self.written, [])


class TestPagesOutsidePagesdir(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.pagesdir = os.path.join(self.base, "pages")
        self.write(os.path.join(self.pagesdir, "about.txt"),
                   "About", "Page text")

    def render_page(self, path_info):
        return self.render(path_info,
                           load_plugins=["Pyblosxom.plugins.pages"],
                           pagesdir=self.pagesdir)

    def test_page_outside_pagesdir(self):
        blog = os.path.basename(self.base)
        for path_info in ("/pages/../outside/secret",
                          "/pages//../outside/secret",
                          "/pages//../../%s/outside/secret" % blog,
                          "/pages/..\\outside\\secret",
                          "/pages//../entries2/secret.html",
                          "/pages//" + self.base + "/outside/secret",
                          "/pages/.."):
            status, body = self.render_page(path_info)
            self.assertNotIn(SECRET, body, path_info)
            self.eq_(status, "404 Not Found", path_info)

    def test_pages_still_work(self):
        for path_info in ("/pages/about", "/pages/about.html",
                          "/pages/about/"):
            status, body = self.render_page(path_info)
            self.eq_(status, "200 OK", path_info)
            self.assertIn("Page text", body, path_info)


class TestFlavourFiles(RequestTestBase):
    def setUp(self):
        RequestTestBase.setUp(self)
        self.flavourdir = os.path.join(self.base, "flavours")
        self.write_file(os.path.join(self.flavourdir, "html.flav",
                                     "style.css"), "body {}")
        self.write_file(os.path.join(self.flavourdir, "html.flav.bak",
                                     "secret.css"), SECRET)
        self.write_file(os.path.join(self.flavourdir, "secret.css"), SECRET)
        self.write_entry("first.txt", "First post")

    def write_file(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def get(self, path_info, flavourdir=None):
        return self.render(path_info,
                           load_plugins=["Pyblosxom.plugins.flavourfiles"],
                           plugin_dirs=[],
                           flavourdir=flavourdir or self.flavourdir)

    def test_file_in_flavour(self):
        status, body = self.get("/flavourfiles/html/style.css")
        self.eq_(status, "200 OK")
        self.eq_(body, "body {}")

    def test_flavourdir_with_trailing_slash(self):
        status, body = self.get("/flavourfiles/html/style.css",
                                flavourdir=self.flavourdir + os.sep)
        self.eq_(status, "200 OK")
        self.eq_(body, "body {}")

    def test_sibling_of_flavour_directory(self):
        status, body = self.get(
            "/flavourfiles/html/../html.flav.bak/secret.css")
        self.eq_(status, "404 Not Found")
        self.assertNotIn(SECRET, body)

    def test_outside_flavour_directory(self):
        for path_info in ("/flavourfiles/html/../secret.css",
                          "/flavourfiles/html/../../outside/secret.txt",
                          "/flavourfiles/html/..\\secret.css",
                          "/flavourfiles/..\\html.flav.bak/secret.css",
                          "/flavourfiles/html//" + self.base.lstrip("/") +
                          "/outside/secret.txt"):
            status, body = self.get(path_info)
            self.eq_(status, "404 Not Found", path_info)
            self.assertNotIn(SECRET, body, path_info)

    def test_missing_file(self):
        status, body = self.get("/flavourfiles/html/missing.css")
        self.eq_(status, "404 Not Found")


class TestSafeJoin(UnitTestBase):
    def test_joins_relative_paths(self):
        root = os.path.join(os.sep, "srv", "blog")
        self.eq_(tools.safe_join(root, "cat/entry"),
                 os.path.join(root, "cat/entry"))
        self.eq_(tools.safe_join(root, ""), os.path.join(root, ""))
        self.eq_(tools.safe_join(root, "a..b"), os.path.join(root, "a..b"))
        self.eq_(tools.safe_join(root, "v1.2/x"),
                 os.path.join(root, "v1.2/x"))

    def test_refuses_paths_leading_outside(self):
        root = os.path.join(os.sep, "srv", "blog")
        for relpath in ("..", "../x", "cat/../../x", "cat/..",
                        "..\\x", "cat\\..\\x", "x\0", "/etc/passwd",
                        "cat/../x"):
            self.eq_(tools.safe_join(root, relpath), None, repr(relpath))

    def test_is_within(self):
        root = os.path.join(os.sep, "srv", "blog")
        self.assertTrue(tools.is_within(root, root))
        self.assertTrue(tools.is_within(root, root + os.sep))
        self.assertTrue(tools.is_within(root, os.path.join(root, "a")))
        self.assertTrue(tools.is_within(root + os.sep,
                                        os.path.join(root, "a")))
        self.assertFalse(tools.is_within(root, root + "2"))
        self.assertFalse(tools.is_within(root, os.path.join(root, "..")))
        self.assertFalse(tools.is_within(root, os.path.dirname(root)))
