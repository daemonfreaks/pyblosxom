#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2010-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

import os
import pickle

from Pyblosxom.cache.entrypickle import BlosxomCache
from Pyblosxom.tests import UnitTestBase, req_

# what Python 2 wrote with protocol 1 for {'body': '\xe6\x97\xa5'}
# (a byte string that isn't ASCII): Python 3 can't load it
PYTHON2_PICKLE = b"}q\x00U\x04bodyq\x01U\x03\xe6\x97\xa5q\x02s."


class TestEntryPickle(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        root = self.get_temp_dir()
        self.cachedir = os.path.join(root, "cache")
        os.makedirs(self.cachedir)
        self.entry = os.path.join(root, "entry.txt")
        with open(self.entry, "w") as f:
            f.write("Title\nbody\n")
        self.cache = BlosxomCache(req_(), self.cachedir)
        self.cache.load(self.entry)

    def write_cachefile(self, content):
        with open(self.cache._cachefile, "wb") as f:
            f.write(content)

    def test_round_trip(self):
        self.assertFalse(self.cache.isCached())
        self.cache.saveEntry({"title": "Title", "body": "日本語"})
        self.assertTrue(self.cache.isCached())
        self.eq_(self.cache.getEntry(),
                 {"title": "Title", "body": "日本語",
                  "realfilename": self.entry})
        self.eq_(self.cache.keys(), [self.entry])

    def test_python2_pickle_is_what_we_think_it_is(self):
        self.assertRaises(UnicodeDecodeError, pickle.loads, PYTHON2_PICKLE)

    def test_unreadable_cache_file_is_a_miss(self):
        for content in (PYTHON2_PICKLE, b"", b"not a pickle",
                        pickle.dumps(["a", "list"])):
            self.write_cachefile(content)
            self.eq_(self.cache.getEntry(), None, content)
            # the entries read the cache like this, and parse the
            # entry file again when they get None
            self.assertIn(self.entry, self.cache)
            self.eq_(self.cache[self.entry], None)

    def test_missing_cache_file_is_a_miss(self):
        self.eq_(self.cache.getEntry(), None)

    def test_keys_removes_unreadable_cache_files(self):
        self.cache.saveEntry({"title": "Title"})
        bad = os.path.join(self.cachedir, "bad.entrypickle")
        with open(bad, "wb") as f:
            f.write(PYTHON2_PICKLE)
        nokey = os.path.join(self.cachedir, "nokey.entrypickle")
        with open(nokey, "wb") as f:
            pickle.dump({"title": "x"}, f)

        # the cache file of an entry that has been deleted since
        gone = os.path.join(os.path.dirname(self.entry), "gone.txt")
        with open(gone, "w") as f:
            f.write("Title\nbody\n")
        self.cache.load(gone)
        self.cache.saveEntry({"title": "Gone"})
        gone_cachefile = self.cache._cachefile
        os.remove(gone)

        self.eq_(self.cache.keys(), [self.entry])
        self.assertFalse(os.path.exists(gone_cachefile))
        self.assertFalse(os.path.exists(bad))
        self.assertFalse(os.path.exists(nokey))
