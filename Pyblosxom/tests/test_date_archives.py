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

from Pyblosxom import blosxom, tools
from Pyblosxom.tests import UnitTestBase


def local_time(year, month, day):
    return time.mktime((year, month, day, 12, 0, 0, 0, 0, -1))


class TestDateArchives(UnitTestBase):
    """The entries of a date archive (``/2008/``, ``/2008/Jul/``,
    ``/2008/07/21/``) are picked by their time.
    """
    entries = (("one.txt", (2008, 7, 21)),
               ("two.txt", (2008, 7, 5)),
               ("three.txt", (2008, 3, 1)),
               ("four.txt", (2007, 7, 21)),
               ("five.txt", (2025, 1, 2)))

    def setUp(self):
        UnitTestBase.setUp(self)
        self.addCleanup(setattr, tools, "_config", tools._config)
        self.datadir = os.path.join(self.get_temp_dir(), "blogdata")
        os.makedirs(self.datadir)
        for name, date in self.entries:
            filename = os.path.join(self.datadir, name)
            with open(filename, "w") as f:
                f.write("Title of %s\nbody\n" % name)
            mtime = local_time(*date)
            os.utime(filename, (mtime, mtime))
        tools.initialize({"datadir": self.datadir})
        self.parsed = []

    def parser(self, filename, request):
        self.parsed.append(os.path.basename(filename))
        return blosxom.blosxom_entry_parser(filename, request)

    def file_list(self, year="", month="", day=""):
        req = self.build_request(
            cfg={"datadir": self.datadir, "num_entries": 0},
            data={"extensions": {"txt": self.parser},
                  "bl_type": "dir",
                  "root_datadir": self.datadir,
                  "pi_yr": year, "pi_mo": month, "pi_da": day})
        return blosxom.blosxom_file_list_handler({"request": req})

    def names(self, entry_list):
        return [os.path.basename(e.get_id()) for e in entry_list]

    def test_year(self):
        self.eq_(self.names(self.file_list("2008")),
                 ["one.txt", "two.txt", "three.txt"])

    def test_month_number(self):
        self.eq_(self.names(self.file_list("2008", "07")),
                 ["one.txt", "two.txt"])

    def test_month_name(self):
        # month names come from the locale (tools.initialize)
        july = tools.num2month["07"]
        self.eq_(self.names(self.file_list("2008", july)),
                 ["one.txt", "two.txt"])

    def test_day(self):
        self.eq_(self.names(self.file_list("2008", "07", "21")),
                 ["one.txt"])

    def test_no_entries(self):
        self.eq_(self.file_list("2010"), [])

    def test_no_date(self):
        self.eq_(self.names(self.file_list()),
                 ["five.txt", "one.txt", "two.txt", "three.txt", "four.txt"])

    def test_picking_entries_does_not_parse_them(self):
        # parsing an entry can be expensive (the rst_parser plugin
        # runs docutils on it), so only the entries that are shown
        # should be parsed
        entry_list = self.file_list("2008", "07")
        self.eq_(self.parsed, [])

        # the entries are parsed when their data is used
        self.eq_(entry_list[0]["title"], "Title of one.txt")
        self.eq_(self.parsed, ["one.txt"])
