#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for what the ``Pyblosxom`` package itself offers."""

import unittest

import Pyblosxom
import Pyblosxom.tools


class TestPackage(unittest.TestCase):
    def test_version_is_a_string(self):
        self.assertIsInstance(Pyblosxom.__version__, str)
        self.assertTrue(Pyblosxom.__version__)

    def test_star_import_gives_the_loaded_modules(self):
        # the package does not limit what "import *" gives, so a
        # module that has been imported comes with it
        namespace = {}
        exec("from Pyblosxom import *", namespace)
        self.assertIs(namespace.get("tools"), Pyblosxom.tools)
