#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for the entry point of the ``pyblosxom-cmd`` command."""

import contextlib
import io
import os
import sys
from unittest import mock

from Pyblosxom import commandline
from Pyblosxom.tests import UnitTestBase


class TestMain(UnitTestBase):
    def run_main(self, argv, environ=None):
        """Runs main() in an empty directory and returns its result,
        its output and the sys.path it left behind."""
        tempdir = self.get_temp_dir()
        cwd = os.getcwd()
        os.chdir(tempdir)
        try:
            out = io.StringIO()
            with mock.patch.object(sys, "argv", list(argv)), \
                    mock.patch.object(sys, "path", list(sys.path)), \
                    mock.patch.dict(os.environ), \
                    contextlib.redirect_stdout(out):
                # only what the test asks for
                os.environ.pop("SCRIPT_FILENAME", None)
                os.environ.update(environ or {})
                ret = commandline.main()
                path = list(sys.path)
            return ret, out.getvalue(), path, os.getcwd()
        finally:
            # leave the directory before it is removed
            os.chdir(cwd)

    def test_version(self):
        ret, out, _, _ = self.run_main(["pyblosxom-cmd", "--version"])
        self.assertEqual(ret, 0)
        self.assertIn("pyblosxom-cmd version %s" % commandline.__version__,
                      out)

    def test_current_directory_is_on_sys_path(self):
        # config.py is looked up in the current directory
        _, _, path, cwd = self.run_main(["pyblosxom-cmd", "--version"])
        self.assertEqual(path[0], cwd)

    def test_script_filename_directory_is_on_sys_path(self):
        scriptdir = os.path.join(os.sep, "srv", "blog")
        _, _, path, _ = self.run_main(
            ["pyblosxom-cmd", "--version"],
            {"SCRIPT_FILENAME": os.path.join(scriptdir, "pyblosxom.cgi")})
        self.assertIn(scriptdir, path)
