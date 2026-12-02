#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import os
import time

from Pyblosxom.tests import PluginTest
from Pyblosxom.plugins import pyarchives


def parse_text():
    return


class Test_pyarchives(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, pyarchives)
        self.request.get_data()["extensions"] = {"txt": parse_text}
        filename = os.path.join(self.datadir, "entry.txt")
        with open(filename, "w") as fp:
            fp.write("Title\nbody\n")
        self.timetuple = time.localtime(os.stat(filename).st_mtime)

    def tearDown(self):
        PluginTest.tearDown(self)

    def archivelinks(self):
        pyarchives.cb_prepare(self.args)
        return str(self.request.get_data()["archivelinks"])

    def test_archivelinks(self):
        self.assertEqual(
            self.archivelinks(),
            time.strftime('<a href="http://bl.og//%Y/%b">%Y-%b</a><br />',
                          self.timetuple))

    def test_base_url_is_escaped(self):
        self.config["base_url"] = 'http://bl.og/"><b>'
        self.assertEqual(
            self.archivelinks(),
            time.strftime('<a href="http://bl.og/&quot;&gt;&lt;b&gt;/%Y/%b">'
                          '%Y-%b</a><br />', self.timetuple))

    def test_request_values_are_escaped(self):
        self.config["archive_template"] = "%(pi_bl)s|%(flavour)s|%(Y)s"
        data = self.request.get_data()
        data["pi_bl"] = "/<img src=x>"
        data["flavour"] = '"><i>'
        self.assertEqual(
            self.archivelinks(),
            time.strftime("/&lt;img src=x&gt;|&quot;&gt;&lt;i&gt;|%Y",
                          self.timetuple))
