#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import io
import locale
import os
from unittest import mock

from Pyblosxom import plugin_utils, tools
from Pyblosxom.pyblosxom import Pyblosxom
from Pyblosxom.tests import UnitTestBase

MTIME = 1216659060  # Mon, 21 Jul 2008 16:51:00 GMT


class TestLatestDates(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        root = self.get_temp_dir()
        self.addCleanup(setattr, tools, "_config", tools._config)
        for name in ("plugins", "callbacks", "bad_plugins"):
            self.addCleanup(setattr, plugin_utils, name,
                            getattr(plugin_utils, name))

        datadir = os.path.join(root, "blogdata")
        flav = os.path.join(root, "flavours", "html.flav")
        os.makedirs(datadir)
        os.makedirs(flav)
        entry = os.path.join(datadir, "one.txt")
        with open(entry, "w") as f:
            f.write("Post one\nbody\n")
        os.utime(entry, (MTIME, MTIME))
        for name, text in (("content_type", "text/html"),
                           ("head", ("[$(latest_rfc822date)]"
                                     "[$(latest_w3cdate)]\n")),
                           ("story", "$(title)\n"),
                           ("foot", "\n")):
            with open(os.path.join(flav, name), "w") as f:
                f.write(text)
        self.config = {"datadir": datadir,
                       "flavourdir": os.path.join(root, "flavours"),
                       "blog_encoding": "utf-8",
                       "base_url": "http://example.com",
                       "load_plugins": []}

    def render(self):
        environ = {"REQUEST_METHOD": "GET",
                   "PATH_INFO": "/",
                   "QUERY_STRING": "",
                   "HTTP_HOST": "example.com",
                   "wsgi.url_scheme": "http",
                   "wsgi.input": io.BytesIO()}
        p = Pyblosxom(dict(self.config), environ)
        p.run()
        response = p.get_response()
        response.seek(0)
        return response.read()

    def test_latest_dates(self):
        body = self.render()
        self.assertIn("[Mon, 21 Jul 2008 16:51 GMT]", body)
        self.assertIn("[2008-07-21T16:51:00Z]", body)

    def test_latest_dates_under_non_english_locale(self):
        old_locale = locale.setlocale(locale.LC_ALL)
        self.addCleanup(locale.setlocale, locale.LC_ALL, old_locale)
        try:
            locale.setlocale(locale.LC_TIME, "ja_JP.UTF-8")
        except locale.Error:
            self.skipTest("ja_JP.UTF-8 locale is not available")
        self.assertIn("[Mon, 21 Jul 2008 16:51 GMT]", self.render())

    def test_rendering_leaves_the_locale_alone(self):
        with mock.patch("locale.setlocale") as setlocale:
            self.render()
        self.eq_(setlocale.call_count, 0)
