#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import sys


from Pyblosxom.tests import PluginTest
from Pyblosxom.plugins import readmore
from Pyblosxom.pyblosxom import Request


class ReadmoreTest(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, readmore)

    def test_story_no_break(self):
        req = Request({"base_url": "/"}, {}, {"bl_type": "file"})

        args = {"entry": {"body": "no break",
                          "file_path": ""},
                "request": req}

        readmore.cb_story(args)
        self.assertEqual(args["entry"]["body"], "no break")

    def test_story_break_single_file(self):
        # if showing a single file, then we nix the BREAK bit.
        req = Request({"base_url": "/"}, {}, {"bl_type": "file"})

        args = {"entry": {"body": "no BREAK break",
                          "file_path": ""},
                "request": req}

        readmore.cb_story(args)
        self.assertEqual(args["entry"]["body"], "no  break")

    def test_story_break_index(self):
        # if showing the entry in an index, then we replace the BREAK
        # with the template and nix everything after BREAK.
        req = Request({"readmore_template": "FOO", "base_url": "/"},
                      {},
                      {"bl_type": "dir"})

        args = {"entry": {"body": "no BREAK break",
                          "file_path": ""},
                "request": req}

        readmore.cb_story(args)
        self.assertEqual(args["entry"]["body"], "no FOO")

    def break_index(self, config, data):
        config = dict({"readmore_template": "%(url)s|%(flavour)s"}, **config)
        data = dict({"bl_type": "dir"}, **data)
        args = {"entry": {"body": "no BREAK break",
                          "file_path": "cat/entry"},
                "request": Request(config, {}, data)}
        readmore.cb_story(args)
        return args["entry"]["body"]

    def test_story_break_index_url(self):
        self.assertEqual(
            self.break_index({"base_url": "http://bl.og"},
                             {"flavour": "rss"}),
            "no http://bl.og/cat/entry.rss|rss")
        self.assertEqual(
            self.break_index({"base_url": "http://bl.og"}, {}),
            "no http://bl.og/cat/entry.html|html")

    def test_story_break_index_hostile_flavour(self):
        self.assertEqual(
            self.break_index({"base_url": "http://bl.og",
                              "default_flavour": "xhtml"},
                             {"flavour": '"><b>x'}),
            "no http://bl.og/cat/entry.xhtml|xhtml")

    def test_story_break_index_base_url_is_escaped(self):
        self.assertEqual(
            self.break_index({"base_url": 'http://bl.og/"><b>'},
                             {"flavour": "html"}),
            "no http://bl.og/&quot;&gt;&lt;b&gt;/cat/entry.html|html")

    # FIXME: write test for cb_start -- requires docutils or
    # mocking framework
