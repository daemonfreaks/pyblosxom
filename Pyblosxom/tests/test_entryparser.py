#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import os
from unittest import mock

from Pyblosxom import tools
from Pyblosxom.blosxom import blosxom_entry_parser

from Pyblosxom.tests import UnitTestBase


class Testentryparser(UnitTestBase):
    """pyblosxom.blosxom_entry_parser

    This tests parsing entry files.
    """
    def _basic_test(self, req, filedata, output_dict):
        datadir = req.get_configuration()["datadir"]
        if not os.path.exists(datadir):
            os.makedirs(datadir)

        filename = os.path.join(datadir, "firstpost.txt")

        fp = open(filename, "w")
        fp.write(filedata)
        fp.close()

        entry_dict = blosxom_entry_parser(filename, req)

        self.cmpdict(output_dict, entry_dict)

    def test_basic_entry(self):
        req = self.build_request()
        entry = ("First post!\n"
                 "<p>\n"
                 "First post!\n"
                 "</p>")

        self._basic_test(
            req, entry,
            {"title": "First post!", "body": "<p>\nFirst post!\n</p>"})

    def test_meta_data(self):
        req = self.build_request()
        entry = ("First post!\n"
                 "#music the doors\n"
                 "#mood happy\n"
                 "<p>\n"
                 "First post!\n"
                 "</p>")

        self._basic_test(
            req, entry,
            {"title": "First post!",
             "mood": "happy",
             "music": "the doors",
             "body": "<p>\nFirst post!\n</p>"})

    def test_meta_no_value(self):
        req = self.build_request()
        entry = ("First post!\n"
                 "#foo\n"
                 "<p>\n"
                 "First post!\n"
                 "</p>")

        self._basic_test(
            req, entry,
            {"title": "First post!", "foo": "1",
             "body": "<p>\nFirst post!\n</p>"})

    def _write_bytes(self, req, data):
        datadir = req.get_configuration()["datadir"]
        os.makedirs(datadir, exist_ok=True)
        filename = os.path.join(datadir, "bad.txt")
        with open(filename, "wb") as fp:
            fp.write(data)
        return filename

    def test_undecodable_bytes_are_replaced_and_logged(self):
        req = self.build_request()
        filename = self._write_bytes(req, b"Bad \xff title\n<p>ok</p>\n")
        with mock.patch.object(tools, "get_logger") as get_logger:
            entry_dict = blosxom_entry_parser(filename, req)
        self.cmpdict({"title": "Bad \ufffd title", "body": "<p>ok</p>\n"},
                     entry_dict)
        warning = get_logger.return_value.warning
        self.eq_(warning.call_count, 1)
        self.assertIn(filename, warning.call_args[0][1:])

    def test_valid_file_is_not_logged(self):
        req = self.build_request()
        filename = self._write_bytes(
            req, "T\u00e9st\n<p>ok</p>\n".encode("utf-8"))
        with mock.patch.object(tools, "get_logger") as get_logger:
            entry_dict = blosxom_entry_parser(filename, req)
        self.eq_(entry_dict["title"], "T\u00e9st")
        self.eq_(get_logger.call_count, 0)

    def test_replacement_fits_the_blog_encoding(self):
        # euc_jp has no replacement character; the page is sent in the
        # blog encoding, so the entry has to be encodable in it
        req = self.build_request(cfg={"blog_encoding": "euc_jp"})
        filename = self._write_bytes(
            req, "\u65e5\u8a18".encode("euc_jp") + b" \xff\n<p>ok</p>\n")
        with mock.patch.object(tools, "get_logger"):
            entry_dict = blosxom_entry_parser(filename, req)
        self.eq_(entry_dict["title"], "\u65e5\u8a18 ?")
        entry_dict["title"].encode("euc_jp")

    def test_codec_that_refuses_the_file(self):
        # odd length, and no byte order mark
        for encoding in ("utf-16", "utf-32"):
            req = self.build_request(cfg={"blog_encoding": encoding})
            filename = self._write_bytes(req, b"Bad\n<p>ok</p>\n\xff")
            with mock.patch.object(tools, "get_logger"):
                entry_dict = blosxom_entry_parser(filename, req)
            self.assertIn("title", entry_dict, encoding)

    def test_line_endings_of_a_damaged_file(self):
        req = self.build_request()
        filename = self._write_bytes(req, b"Bad \xff\r\n<p>a</p>\r\n<p>b</p>")
        with mock.patch.object(tools, "get_logger"):
            entry_dict = blosxom_entry_parser(filename, req)
        self.cmpdict({"title": "Bad \ufffd", "body": "<p>a</p>\n<p>b</p>"},
                     entry_dict)

    def test_blog_encoding_is_used(self):
        req = self.build_request(cfg={"blog_encoding": "latin-1"})
        filename = self._write_bytes(req, b"T\xe9st\n<p>ok</p>\n")
        self.eq_(blosxom_entry_parser(filename, req)["title"], "T\u00e9st")
