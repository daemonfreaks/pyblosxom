#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import io
import tempfile
import shutil
import os

from Pyblosxom.forms import parse_form
from Pyblosxom.tests import PluginTest
from Pyblosxom.plugins import tags
from Pyblosxom.pyblosxom import Request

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
