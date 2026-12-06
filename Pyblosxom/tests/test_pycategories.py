#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import io
import unittest
import os

from Pyblosxom.forms import parse_form

from Pyblosxom.tests import PluginTest
from Pyblosxom.plugins import pycategories

def parse_text():
    return

class Test_pycategories(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, pycategories)
        self.request.get_data()["extensions"] = {"txt": parse_text}

    def tearDown(self):
        PluginTest.tearDown(self)

    def test_cb_prepare(self):
        self.assertTrue("categorylinks" not in self.request.get_data())
        pycategories.cb_prepare(self.args)
        self.assertTrue("categorylinks" in self.request.get_data())

    def test_verify_installation(self):
        self.assertTrue(pycategories.verify_installation)

    def test_no_categories(self):
        pycategories.cb_prepare(self.args)
        self.assertEqual(
            str(self.request.get_data()["categorylinks"]),
            "<ul class=\"categorygroup\">\n\n</ul>")

    def generate_entry(self, filename):
        filename = os.path.join(self.datadir, filename)
        if not os.path.exists(os.path.dirname(filename)):
            os.makedirs(os.path.dirname(filename))
            
        file = open(filename, "w")
        file.write("Test entry at %s\nbody body body\n" % filename)
        file.close()

    def test_categories(self):
        self.generate_entry("test1.txt")
        self.generate_entry("cat1/test_cat1.txt")
        self.generate_entry("cat2/test_cat2.txt")

        pycategories.cb_prepare(self.args)
        self.assertEqual(
            str(self.request.get_data()["categorylinks"]),
            "\n".join(
                ['<ul class="categorygroup">',
                 '<li><a href="http://bl.og//index.html">/</a> (3)</li>',
                 '<li><ul class="categorygroup">',
                 '<li><a href="http://bl.og//cat1/index.html">cat1/</a> (1)</li>',
                 '<li><a href="http://bl.og//cat2/index.html">cat2/</a> (1)</li>',
                 '</ul></li>',
                 '</ul>']))

    @unittest.skipUnless(os.sep == "/", "the expected links use /")
    def test_nested_categories_are_closed(self):
        # going from a deep category back to a top-level one closes
        # one list per level
        self.generate_entry("cat1/sub/deep/test_deep.txt")
        self.generate_entry("cat2/test_cat2.txt")

        pycategories.cb_prepare(self.args)
        self.assertEqual(
            str(self.request.get_data()["categorylinks"]),
            "\n".join(
                ['<ul class="categorygroup">',
                 '<li><a href="http://bl.og//index.html">/</a> (2)</li>',
                 '<li><ul class="categorygroup">',
                 '<li><a href="http://bl.og//cat1/index.html">cat1/</a> (1)</li>',
                 '<li><ul class="categorygroup">',
                 '<li><a href="http://bl.og//cat1/sub/index.html">sub/</a> (1)</li>',
                 '<li><ul class="categorygroup">',
                 '<li><a href="http://bl.og//cat1/sub/deep/index.html">deep/</a> (1)</li>',
                 '</ul></li>',
                 '</ul></li>',
                 '<li><a href="http://bl.og//cat2/index.html">cat2/</a> (1)</li>',
                 '</ul></li>',
                 '</ul>']))


class Test_pycategories_escaping(PluginTest):
    """The values that go into the category links are escaped for
    where they land, and the flavour from the request is only used if
    it looks like a flavour name."""

    HOSTILE_FLAVOUR = '"><script>alert(1)</script>'

    def setUp(self):
        PluginTest.setUp(self, pycategories)
        self.request.get_data()["extensions"] = {"txt": parse_text}

    def tearDown(self):
        PluginTest.tearDown(self)

    def generate_entry(self, filename):
        filename = os.path.join(self.datadir, filename)
        if not os.path.exists(os.path.dirname(filename)):
            os.makedirs(os.path.dirname(filename))
        with open(filename, "w") as fp:
            fp.write("Test entry\nbody body body\n")

    def set_query_string(self, query_string):
        self.request._form = parse_form(
            io.BytesIO(b""),
            {"REQUEST_METHOD": "GET", "QUERY_STRING": query_string})

    def categorylinks(self):
        pycategories.cb_prepare(self.args)
        return str(self.request.get_data()["categorylinks"])

    def test_flavour_from_request(self):
        self.generate_entry("cat1/test.txt")
        self.set_form_data({"flav": "rss20"})
        output = self.categorylinks()
        self.assertIn('href="http://bl.og//cat1/index.rss20"', output)

    def test_hostile_flavour_falls_back_to_default(self):
        self.generate_entry("cat1/test.txt")
        self.set_form_data({"flav": self.HOSTILE_FLAVOUR})
        output = self.categorylinks()
        self.assertNotIn("<script", output)
        self.assertIn('href="http://bl.og//cat1/index.html"', output)

    def test_unusable_flavour_falls_back_to_configured_default(self):
        self.config["default_flavour"] = "xhtml"
        self.generate_entry("cat1/test.txt")
        for value in ("a b", "../x", "a.b", "html\n"):
            self.set_form_data({"flav": value})
            output = self.categorylinks()
            self.assertIn('href="http://bl.og//cat1/index.xhtml"', output,
                          repr(value))

    def test_flavour_given_twice(self):
        self.generate_entry("cat1/test.txt")
        self.set_query_string("flav=rss&flav=atom")
        output = self.categorylinks()
        self.assertIn('href="http://bl.og//cat1/index.rss"', output)

    def test_category_names_are_escaped(self):
        self.generate_entry('a&b<i>"x\'/test.txt')
        output = self.categorylinks()
        self.assertNotIn("<i>", output)
        self.assertIn(
            '<li><a href="http://bl.og//a%26b%3Ci%3E%22x%27/index.html">'
            'a&amp;b&lt;i&gt;&quot;x&#x27;/</a> (1)</li>',
            output)

    def test_fullcategory_is_escaped(self):
        self.config["category_item"] = "%(fullcategory)s|%(category)s"
        self.generate_entry("a<b>/c&d/test.txt")
        output = self.categorylinks()
        self.assertIn("a&lt;b&gt;/c&amp;d/|c&amp;d/", output)

    def test_non_ascii_category_names_are_unchanged(self):
        self.generate_entry("日記/test.txt")
        output = self.categorylinks()
        self.assertIn(
            '<li><a href="http://bl.og//%E6%97%A5%E8%A8%98/index.html">'
            '日記/</a> (1)</li>',
            output)

    def test_base_url_is_escaped(self):
        self.config["base_url"] = 'http://bl.og/"><script>'
        self.generate_entry("cat1/test.txt")
        output = self.categorylinks()
        self.assertNotIn("<script", output)
        self.assertIn('href="http://bl.og/&quot;&gt;&lt;script&gt;/cat1/',
                      output)
