#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import locale

from Pyblosxom.plugins import conditionalhttp
from Pyblosxom.pyblosxom import Request
from Pyblosxom.tests import UnitTestBase

MTIME = 1037786892  # Wed, 20 Nov 2002 10:08:12 GMT
HTTP_DATE = "Wed, 20 Nov 2002 10:08:12 GMT"


class FakeRenderer:
    def __init__(self):
        self.headers = {}
        self.content = "content"
        self.rendered = False

    def add_header(self, name, value):
        self.headers[name] = value

    def set_content(self, content):
        self.content = content

    def render(self):
        self.rendered = True


class TestConditionalHTTP(UnitTestBase):
    def prepare(self, **http):
        renderer = FakeRenderer()
        request = Request({}, http,
                          {"entry_list": [{"mtime": MTIME}],
                           "renderer": renderer})
        conditionalhttp.cb_prepare({"request": request})
        return renderer

    def assert_200(self, renderer):
        self.eq_(renderer.headers, {"ETag": '"%s"' % MTIME,
                                    "Last-Modified": HTTP_DATE})
        self.eq_(renderer.content, "content")
        self.assertFalse(renderer.rendered)

    def assert_304(self, renderer):
        self.eq_(renderer.headers, {"Status": "304 Not Modified",
                                    "ETag": '"%s"' % MTIME,
                                    "Last-Modified": HTTP_DATE})
        self.eq_(renderer.content, None)
        self.assertTrue(renderer.rendered)

    def test_no_condition(self):
        self.assert_200(self.prepare())

    def test_if_none_match(self):
        self.assert_304(self.prepare(HTTP_IF_NONE_MATCH='"%s"' % MTIME))
        self.assert_304(self.prepare(HTTP_IF_NONE_MATCH='%s' % MTIME))
        self.assert_200(self.prepare(HTTP_IF_NONE_MATCH='"1"'))

    def test_if_modified_since(self):
        self.assert_304(self.prepare(HTTP_IF_MODIFIED_SINCE=HTTP_DATE))
        self.assert_304(self.prepare(
            HTTP_IF_MODIFIED_SINCE="Thu, 21 Nov 2002 10:08:12 GMT"))
        self.assert_200(self.prepare(
            HTTP_IF_MODIFIED_SINCE="Wed, 20 Nov 2002 10:08:11 GMT"))

    def test_if_none_match_comes_first(self):
        later = "Thu, 21 Nov 2002 10:08:12 GMT"
        self.assert_200(self.prepare(HTTP_IF_NONE_MATCH='"1"',
                                     HTTP_IF_MODIFIED_SINCE=later))
        self.assert_304(self.prepare(HTTP_IF_NONE_MATCH='"%s"' % MTIME,
                                     HTTP_IF_MODIFIED_SINCE="not-a-date"))

    def test_if_modified_since_that_is_not_a_date(self):
        for value in ("not-a-date", "0", " ", "Wed, 20 Nov 2002",
                      "Wed, 20 Nov 99999 10:08:12 GMT",
                      "Wed, 99 Nov 2002 10:08:12 GMT",
                      "水, 20 11月 2002 10:08:12 GMT",
                      "x" * 5000):
            self.assert_200(self.prepare(HTTP_IF_MODIFIED_SINCE=value))

    def test_dates_do_not_depend_on_the_locale(self):
        old = locale.setlocale(locale.LC_TIME)
        self.addCleanup(locale.setlocale, locale.LC_TIME, old)
        try:
            locale.setlocale(locale.LC_TIME, "ja_JP.UTF-8")
        except locale.Error:
            self.skipTest("ja_JP.UTF-8 locale is not available")
        self.assert_304(self.prepare(HTTP_IF_MODIFIED_SINCE=HTTP_DATE))
        self.assert_200(self.prepare())
