#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import io
import json
import pickle
import tempfile
import shutil
import os
import sys
import types
from unittest import mock

from Pyblosxom import plugin_utils, tools
from Pyblosxom.forms import parse_form
from Pyblosxom.tests import PluginTest, UnitTestBase
from Pyblosxom.plugins import tags
from Pyblosxom.pyblosxom import Pyblosxom, Request

class TagsTest(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, tags)
        self.tmpdir = tempfile.mkdtemp()

    def get_datadir(self):
        return os.path.join(self.tmpdir, "datadir")

    def tearDown(self):
        PluginTest.tearDown(self)
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_get_tagsfile(self):
        req = Request({"datadir": self.get_datadir()}, {}, {})

        cfg = {"datadir": self.get_datadir()}
        self.assertEqual(tags.get_tagsfile(cfg),
                          os.path.join(self.get_datadir(), os.pardir,
                                       "tags.index"))

        tags_filename = os.path.join(self.get_datadir(), "tags.db")
        cfg = {"datadir": self.get_datadir(), "tags_filename": tags_filename}
        self.assertEqual(tags.get_tagsfile(cfg), tags_filename)

    def test_tag_cloud_no_tags(self):
        # test no tags
        self.request.get_data()["tagsdata"] = {}

        tags.cb_head(self.args)
        self.assertEqual(
            str(self.args["entry"]["tagcloud"]),
            "\n".join(
                ["<p>",
                 "</p>"]))

    def test_tag_cloud_one_tag(self):
        # test no tags
        self.request.get_data()["tagsdata"] = {
            "tag2": ["a"],
            }

        tags.cb_head(self.args)
        self.assertEqual(
            str(self.args["entry"]["tagcloud"]),
            "\n".join(
                ["<p>",
                 '<a class="smallestTag" href="http://bl.og//tag/tag2">tag2</a>',
                 "</p>"]))

    def test_tag_cloud_many_tags(self):
        # test no tags
        self.request.get_data()["tagsdata"] = {
            "tag1": ["a", "b", "c", "d", "e", "f"],
            "tag2": ["a", "b", "c", "d"],
            "tag3": ["a"]
            }

        tags.cb_head(self.args)
        self.assertEqual(
            str(self.args["entry"]["tagcloud"]),
            "\n".join(
                ["<p>",
                 '<a class="biggestTag" href="http://bl.og//tag/tag1">tag1</a>',
                 '<a class="mediumTag" href="http://bl.og//tag/tag2">tag2</a>',
                 '<a class="smallestTag" href="http://bl.og//tag/tag3">tag3</a>',
                 "</p>"]))


class TagsEscapingTest(PluginTest):
    """The values that go into the tag links are escaped for where they
    land, and the flavour from the request is only used if it looks
    like a flavour name."""

    HOSTILE_FLAVOUR = '"><script>alert(1)</script>'

    def setUp(self):
        PluginTest.setUp(self, tags)
        self.config["tags_item"] = (
            '<a href="%(tagurl)s?flav=%(flavour)s">%(tag)s</a>')
        self.config["tags_list_item"] = (
            '<a href="%(tagurl)s.%(flavour)s">%(tag)s</a>')
        self.config["tags_cloud_item"] = (
            '<a href="%(base_url)s/tag/%(tag)s.%(flavour)s">%(tag)s</a>')

    def tearDown(self):
        PluginTest.tearDown(self)

    def set_query_string(self, query_string):
        self.request._form = parse_form(
            io.BytesIO(b""),
            {"REQUEST_METHOD": "GET", "QUERY_STRING": query_string})

    def story_tags(self, tagsline):
        self.entry["tags"] = tagsline
        tags.cb_story(self.args)
        return self.entry["tags"]

    def head(self, tagsdata):
        self.request.get_data()["tagsdata"] = tagsdata
        tags.cb_head(self.args)
        return self.entry["tagslist"], self.entry["tagcloud"]

    def test_flavour_from_request(self):
        self.set_form_data({"flav": "rss20"})
        self.assertEqual(
            self.story_tags("a"),
            '<a href="http://bl.og//tag/a?flav=rss20">a</a>')
        tagslist, tagcloud = self.head({"a": ["x"]})
        self.assertIn('<a href="http://bl.og//tag/a.rss20">a</a>', tagslist)
        self.assertIn('<a href="http://bl.og//tag/a.rss20">a</a>', tagcloud)

    def test_hostile_flavour_falls_back_to_default(self):
        self.set_form_data({"flav": self.HOSTILE_FLAVOUR})
        self.assertEqual(
            self.story_tags("a"),
            '<a href="http://bl.og//tag/a?flav=html">a</a>')
        tagslist, tagcloud = self.head({"a": ["x"]})
        for output in (tagslist, tagcloud):
            self.assertNotIn("<script", output)
            self.assertIn('<a href="http://bl.og//tag/a.html">a</a>', output)

    def test_unusable_flavour_falls_back_to_configured_default(self):
        self.config["default_flavour"] = "xhtml"
        for value in ("a b", "../x", "a.b", "html\n"):
            self.set_form_data({"flav": value})
            self.assertEqual(
                self.story_tags("a"),
                '<a href="http://bl.og//tag/a?flav=xhtml">a</a>',
                repr(value))
            tagslist, tagcloud = self.head({"a": ["x"]})
            self.assertIn('<a href="http://bl.og//tag/a.xhtml">a</a>',
                          tagslist, repr(value))

    def test_flavour_given_twice(self):
        self.set_query_string("flav=rss&flav=atom")
        self.assertEqual(
            self.story_tags("a"),
            '<a href="http://bl.og//tag/a?flav=rss">a</a>')
        tagslist, tagcloud = self.head({"a": ["x"]})
        self.assertIn('<a href="http://bl.og//tag/a.rss">a</a>', tagslist)

    def test_tag_names_are_escaped(self):
        del self.config["tags_item"]
        del self.config["tags_list_item"]
        del self.config["tags_cloud_item"]
        tag = 'a&b<i>"x\' #?%'
        self.assertEqual(
            self.story_tags(tag),
            '<a href="http://bl.og//tag/a&amp;b%3Ci%3E%22x&#x27;%20%23%3F%25">'
            'a&amp;b&lt;i&gt;&quot;x&#x27; #?%</a>')
        self.assertEqual(
            self.entry["feed_tags"],
            '<category domain="http://bl.og/">'
            'a&amp;b&lt;i&gt;&quot;x&#x27; #?%</category>')
        tagslist, tagcloud = self.head({tag: ["x"]})
        self.assertIn(
            ' <a href="http://bl.og//tag/a&amp;b%3Ci%3E%22x&#x27;%20%23%3F%25">'
            'a&amp;b&lt;i&gt;&quot;x&#x27; #?%</a> ',
            tagslist)
        self.assertIn(
            '<a class="smallestTag" '
            'href="http://bl.og//tag/a&amp;b%3Ci%3E%22x&#x27;%20%23%3F%25">'
            'a&amp;b&lt;i&gt;&quot;x&#x27; #?%</a>',
            tagcloud)

    def test_non_ascii_tag_names_are_unchanged(self):
        del self.config["tags_item"]
        del self.config["tags_list_item"]
        del self.config["tags_cloud_item"]
        self.assertEqual(
            self.story_tags("日記"),
            '<a href="http://bl.og//tag/日記">日記</a>')
        tagslist, tagcloud = self.head({"日記": ["x"]})
        self.assertIn(' <a href="http://bl.og//tag/日記">日記</a> ', tagslist)
        self.assertIn(
            '<a class="smallestTag" href="http://bl.og//tag/日記">日記</a>',
            tagcloud)

    def test_base_url_is_escaped(self):
        del self.config["tags_item"]
        self.config["base_url"] = 'http://bl.og/"><script>'
        self.assertEqual(
            self.story_tags("a"),
            '<a href="http://bl.og/&quot;&gt;&lt;script&gt;/tag/a">a</a>')
        self.assertEqual(
            self.entry["feed_tags"],
            '<category domain="http://bl.og/&quot;&gt;&lt;script&gt;">'
            'a</category>')
        tagslist, tagcloud = self.head({"a": ["x"]})
        self.assertNotIn("<script", tagslist)
        self.assertNotIn("<script", tagcloud)

    def test_feed_item_can_use_tagurl(self):
        self.config["tags_feed_item"] = '<category>%(tagurl)s</category>'
        self.story_tags("a<b")
        self.assertEqual(self.entry["feed_tags"],
                         "<category>http://bl.og//tag/a%3Cb</category>")


class TagsIndexTest(UnitTestBase):
    """The tags index is a JSON file, and a file that is not one is
    ignored with a warning."""

    def setUp(self):
        UnitTestBase.setUp(self)
        self.indexfile = os.path.join(self.get_temp_dir(), "tags.index")
        self.index = {"a": ["/blog/one.txt", "/blog/日本/two.txt"],
                      "日記": ["/blog/日本/two.txt"]}

    def load(self, path=None):
        with mock.patch.object(tools, "get_logger") as get_logger:
            tagdata = tags.loadfile(path or self.indexfile)
        return tagdata, get_logger.return_value.warning

    def write_bytes(self, data):
        with open(self.indexfile, "wb") as f:
            f.write(data)

    def test_round_trip(self):
        tags.savefile(self.indexfile, self.index)
        tagdata, warning = self.load()
        self.eq_(tagdata, self.index)
        self.eq_(warning.call_count, 0)

    def test_file_is_utf8_json(self):
        tags.savefile(self.indexfile, self.index)
        with open(self.indexfile, "rb") as f:
            raw = f.read()
        self.eq_(json.loads(raw.decode("utf-8")), self.index)
        self.assertIn("日記".encode("utf-8"), raw)

    def test_missing_file_is_an_error(self):
        with self.assertRaises(OSError):
            tags.loadfile(self.indexfile)

    def test_bad_index_is_ignored_with_a_warning(self):
        bad = {
            "pickle 1.5 (protocol 0)": b"(dp0\nS'a'\np1\n(lp2\nS'/x.txt'\n"
                                       b"p3\nass.\n",
            "pickle (binary)": pickle.dumps({"a": ["/x.txt"]}, 4),
            "garbage": b"\xff\xfe not json at all",
            "empty": b"",
            "truncated": b'{"a": ["/x.txt"',
            "list": b'["a"]',
            "null": b"null",
            "string value": b'{"a": "/x.txt"}',
            "number in list": b'{"a": ["/x.txt", 3]}',
            "null value": b'{"a": null}',
            "nested too deep": b"[" * 100000,
        }
        for name, data in bad.items():
            self.write_bytes(data)
            tagdata, warning = self.load()
            self.eq_(tagdata, {}, name)
            self.eq_(warning.call_count, 1, name)
            self.assertIn("buildtags", warning.call_args[0][0], name)

    def test_logging_cannot_break_loading(self):
        self.write_bytes(b"garbage")
        with mock.patch.object(tools, "get_logger",
                               side_effect=RuntimeError("no log")):
            self.eq_(tags.loadfile(self.indexfile), {})

    def test_failed_save_keeps_the_old_index(self):
        tags.savefile(self.indexfile, self.index)
        with open(self.indexfile, "rb") as f:
            before = f.read()

        def fail(obj, fp, **kwargs):
            fp.write('{"a": [')
            raise RuntimeError("cannot serialise")

        with mock.patch.object(json, "dump", fail):
            with self.assertRaises(RuntimeError):
                tags.savefile(self.indexfile, {"b": ["/x.txt"]})

        with open(self.indexfile, "rb") as f:
            self.eq_(f.read(), before)
        self.eq_(os.listdir(self.get_temp_dir()), ["tags.index"])

    def test_failed_first_save_leaves_no_file(self):
        with mock.patch.object(json, "dump", side_effect=ValueError):
            with self.assertRaises(ValueError):
                tags.savefile(self.indexfile, self.index)
        self.eq_(os.listdir(self.get_temp_dir()), [])

    def test_cb_start_with_a_bad_index_logs_once(self):
        self.write_bytes(pickle.dumps({"a": ["/x.txt"]}, 0))
        request = Request({"datadir": self.get_temp_dir(),
                           "tags_filename": self.indexfile}, {}, {})
        with mock.patch.object(tools, "get_logger") as get_logger:
            tags.cb_start({"request": request})
        self.eq_(request.get_data()["tagsdata"], {})
        self.eq_(get_logger.return_value.warning.call_count, 1)


class TagsEndToEndTest(UnitTestBase):
    """A blog with tagged entries, from buildtags to a tag page."""

    def setUp(self):
        UnitTestBase.setUp(self)
        root = self.get_temp_dir()
        self.datadir = os.path.join(root, "blogdata")
        self.indexfile = os.path.join(root, "tags.index")
        self.flavourdir = os.path.join(root, "flavours")

        # a request replaces the configuration and the plugins that
        # these modules hold; put them back for the other tests
        self.addCleanup(setattr, tools, "_config", tools._config)
        for name in ("plugins", "callbacks", "bad_plugins"):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))

        self.write(os.path.join(self.datadir, "one.txt"),
                   "Post one\n#tags a, b\n<p>one</p>\n")
        self.write(os.path.join(self.datadir, "日本", "two.txt"),
                   "Post two\n#tags a, 日記\n<p>two</p>\n")
        self.write(os.path.join(self.datadir, "three.txt"),
                   "Post three\n<p>three</p>\n")
        # same mtime, so that the order of the tag page can't depend on it
        for name in ("one.txt", os.path.join("日本", "two.txt")):
            os.utime(os.path.join(self.datadir, name), (1.6e9, 1.6e9))

        flav = os.path.join(self.flavourdir, "html.flav")
        self.write(os.path.join(flav, "content_type"), "text/html")
        self.write(os.path.join(flav, "head"),
                   "[$(tagslist)|$(tagcloud)]\n")
        self.write(os.path.join(flav, "story"),
                   "<div>$title:$(tags):$(feed_tags)</div>\n")
        self.write(os.path.join(flav, "foot"), "\n")

        self.config = {"datadir": self.datadir,
                       "flavourdir": self.flavourdir,
                       "blog_title": "Test blog",
                       "base_url": "http://example.com/blog",
                       "tags_filename": self.indexfile,
                       "load_plugins": ["Pyblosxom.plugins.tags"]}

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def buildtags(self):
        module = types.ModuleType("config")
        module.py = dict(self.config)
        with mock.patch.dict(sys.modules, {"config": module}):
            self.eq_(tags.buildtags("buildtags", []), 0)

    def render(self, path_info="/"):
        environ = {"REQUEST_METHOD": "GET",
                   "PATH_INFO": path_info,
                   "QUERY_STRING": "",
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "wsgi.input": io.BytesIO()}
        p = Pyblosxom(dict(self.config), environ)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.status, response.read()

    def test_buildtags_writes_json(self):
        self.buildtags()
        with open(self.indexfile, encoding="utf-8") as f:
            index = json.load(f)
        self.eq_(sorted(index), ["a", "b", "日記"])
        self.eq_(sorted(os.path.basename(f) for f in index["a"]),
                 ["one.txt", "two.txt"])
        self.eq_([os.path.basename(f) for f in index["日記"]], ["two.txt"])

    def test_tag_page(self):
        self.buildtags()
        status, body = self.render("/tag/a")
        self.eq_(status, "200 OK")
        self.assertIn("Post one", body)
        self.assertIn("Post two", body)
        self.assertNotIn("Post three", body)

        status, body = self.render("/tag/b")
        self.assertIn("Post one", body)
        self.assertNotIn("Post two", body)

    def test_index_entries_that_are_gone_or_outside_the_datadir(self):
        self.buildtags()
        outside = os.path.join(os.path.dirname(self.datadir), "out.txt")
        self.write(outside, "Outside post\n#tags a\nbody\n")
        with open(self.indexfile, encoding="utf-8") as f:
            index = json.load(f)
        index["a"].append(outside)
        index["a"].append(os.path.join(self.datadir, "gone.txt"))
        with open(self.indexfile, "w", encoding="utf-8") as f:
            json.dump(index, f)

        status, body = self.render("/tag/a")
        self.eq_(status, "200 OK")
        self.assertIn("Post one", body)
        self.assertNotIn("Outside post", body)

    def test_buildtags_leaves_out_empty_tags(self):
        self.write(os.path.join(self.datadir, "four.txt"),
                   "Post four\n#tags a, , \nbody\n")
        self.buildtags()
        with open(self.indexfile, encoding="utf-8") as f:
            self.assertNotIn("", json.load(f))

    def test_non_ascii_tag_page(self):
        self.buildtags()
        status, body = self.render("/tag/日記")
        self.eq_(status, "200 OK")
        self.assertIn("Post two", body)
        self.assertNotIn("Post one", body)

    def test_tag_page_with_flavour_extension(self):
        self.buildtags()
        status, body = self.render("/tag/b.html")
        self.eq_(status, "200 OK")
        self.assertIn("Post one", body)

    def test_unknown_tag_page_is_a_404(self):
        self.buildtags()
        status, body = self.render("/tag/nothing")
        self.eq_(status, "404 Not Found")

    def test_tag_variables(self):
        self.buildtags()
        status, body = self.render("/")
        self.eq_(status, "200 OK")
        # $(tagslist) and $(tagcloud)
        self.assertIn(
            ' <a href="http://example.com/blog/tag/日記">日記</a> ', body)
        self.assertIn(
            '<a class="biggestTag" href="http://example.com/blog/tag/a">a</a>',
            body)
        # $(tags)
        self.assertIn('Post two:<a href="http://example.com/blog/tag/a">a</a>'
                      ', <a href="http://example.com/blog/tag/日記">日記</a>:',
                      body)
        # an entry without tags has no tag links
        self.assertIn("<div>Post three::</div>", body)

    def test_pages_without_an_index(self):
        # no index at all: tag pages are empty, other pages work
        status, body = self.render("/tag/a")
        self.eq_(status, "404 Not Found")
        status, body = self.render("/")
        self.eq_(status, "200 OK")

    def test_old_pickle_index_does_not_break_the_blog(self):
        with open(self.indexfile, "wb") as f:
            pickle.dump({"a": [os.path.join(self.datadir, "one.txt")]}, f, 0)
        with mock.patch.object(tools, "get_logger") as get_logger:
            status, body = self.render("/tag/a")
            self.eq_(status, "404 Not Found")
            status, body = self.render("/")
            self.eq_(status, "200 OK")
        self.assertIn("Post one", body)
        # once for each request
        self.eq_(get_logger.return_value.warning.call_count, 2)

    def test_category_to_tags_keeps_the_blog_encoding(self):
        module = types.ModuleType("config")
        module.py = dict(self.config, blog_encoding="euc-jp")
        path = os.path.join(self.datadir, "日本", "euc.txt")
        with open(path, "w", encoding="euc-jp") as f:
            f.write("日記\n<p>本文</p>\n")
        with mock.patch.dict(sys.modules, {"config": module}):
            with mock.patch("builtins.print"):
                tags.category_to_tags("categorytotags", [])
        with open(path, encoding="euc-jp") as f:
            self.eq_(f.read(), "日記\n#tags 日本\n<p>本文</p>\n")
