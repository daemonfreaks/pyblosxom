#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import time
import os

from Pyblosxom.blosxom import blosxom_entry_parser
from Pyblosxom.tests import PluginTest, TIMESTAMP
from Pyblosxom.plugins import yeararchives

class Test_yeararchives(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, yeararchives)

    def tearDown(self):
        PluginTest.tearDown(self)

    def test_parse_path_info(self):
        for testin, testout in [
            ("", None),
            ("/", None),
            ("/2003", ("2003", None)),
            ("/2003/", ("2003", None)),
            ("/2003/index", ("2003", None)),
            ("/2003/index.flav", ("2003", "flav")),
            ]:
 
            self.assertEqual(yeararchives.parse_path_info(testin),
                              testout)


class Test_yeararchives_flavour(PluginTest):
    """The flavour from the request is only put into links if it looks
    like a flavour name, and base_url is escaped."""

    def setUp(self):
        PluginTest.setUp(self, yeararchives)
        self.request.get_data()["extensions"] = {
            "txt": blosxom_entry_parser}
        filename = os.path.join(self.datadir, "cat1", "entry.txt")
        os.makedirs(os.path.dirname(filename))
        with open(filename, "w") as fp:
            fp.write("Title\nbody\n")
        self.year = time.strftime("%Y", time.localtime(
            os.stat(filename).st_mtime))

    def tearDown(self):
        PluginTest.tearDown(self)

    def year_summary(self, path_info):
        self.request.get_http()["PATH_INFO"] = path_info
        entry_list = yeararchives.cb_filelist(self.args)
        return "\n".join(e.get_data() for e in entry_list)

    def archivelinks(self):
        yeararchives.cb_prepare(self.args)
        return str(self.request.get_data()["archivelinks"])

    def test_flavour_from_path(self):
        body = self.year_summary("/%s/index.rss" % self.year)
        self.assertEqual(self.request.get_data()["flavour"], "rss")
        self.assertIn('<a href="http://bl.og//cat1/entry.rss">', body)

    def test_flavour_from_data(self):
        self.request.get_data()["flavour"] = "atom"
        body = self.year_summary("/%s/" % self.year)
        self.assertEqual(self.request.get_data()["flavour"], "atom")
        self.assertIn('<a href="http://bl.og//cat1/entry.atom">', body)

    def test_hostile_flavour_from_path_falls_back_to_default(self):
        self.request.get_data()["flavour"] = '"><b>x'
        for flavour in ('"><b>x', "a%z", "a%(title)s"):
            body = self.year_summary("/%s/index.%s" % (self.year, flavour))
            self.assertEqual(self.request.get_data()["flavour"], "html")
            self.assertIn('<a href="http://bl.og//cat1/entry.html">', body)
            self.assertNotIn("<b>", body)

    def test_base_url_is_escaped(self):
        self.config["base_url"] = 'http://bl.og/%s"><b>'
        body = self.year_summary("/%s/index.html" % self.year)
        self.assertIn('<a href="http://bl.og/%s&quot;&gt;&lt;b&gt;/cat1/', body)

    def test_archivelinks(self):
        self.request.get_data()["flavour"] = "rss"
        self.assertEqual(
            self.archivelinks(),
            '<a href="http://bl.og//%s/index.rss">%s</a><br />'
            % (self.year, self.year))

    def test_archivelinks_request_values_are_escaped(self):
        self.config["archive_template"] = "%(pi_bl)s|%(flavour)s|%(Y)s"
        data = self.request.get_data()
        data["pi_bl"] = "/<img src=x>"
        data["flavour"] = '"><i>'
        self.assertEqual(
            self.archivelinks(),
            "/&lt;img src=x&gt;|&quot;&gt;&lt;i&gt;|%s" % self.year)

    def test_archivelinks_hostile_flavour_and_base_url(self):
        self.config["base_url"] = 'http://bl.og/"><b>'
        self.request.get_data()["flavour"] = '"><i>x'
        self.assertEqual(
            self.archivelinks(),
            '<a href="http://bl.og/&quot;&gt;&lt;b&gt;/%s/index.html">'
            '%s</a><br />' % (self.year, self.year))
