#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import os
import unittest

from Pyblosxom.tests import PluginTest

try:
    from Pyblosxom.plugins import markdown_parser
except ImportError:
    # the plugin needs the markdown package, which is optional
    markdown_parser = None


@unittest.skipIf(markdown_parser is None, "the markdown package is missing")
class TestMarkdownParser(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, markdown_parser)

    def test_readfile(self):
        filename = os.path.join(self.datadir, "entry.mkd")
        with open(filename, "wb") as f:
            f.write("日記\n#tags a\n*emphasis*\n".encode("utf-8"))
        entry = markdown_parser.readfile(filename, self.request)
        self.assertEqual(entry["title"], "日記")
        self.assertEqual(entry["tags"], "a")
        self.assertIn("<em>emphasis</em>", entry["body"])

    def test_readfile_with_undecodable_bytes(self):
        filename = os.path.join(self.datadir, "entry.mkd")
        with open(filename, "wb") as f:
            f.write(b"Bad \xff\n*emphasis*\n")
        entry = markdown_parser.readfile(filename, self.request)
        self.assertEqual(entry["title"], "Bad �")
        self.assertIn("<em>emphasis</em>", entry["body"])
