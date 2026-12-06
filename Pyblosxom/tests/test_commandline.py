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
import re
import sys
from unittest import mock

from Pyblosxom import commandline, plugin_utils
from Pyblosxom.pyblosxom import Pyblosxom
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


class TestCommands(UnitTestBase):
    """The commands of ``pyblosxom-cmd`` and how main() picks one."""

    def run_main(self, argv):
        """Runs main() in an empty directory and returns its result
        and what it wrote to stdout and to stderr."""
        tempdir = self.get_temp_dir()
        cwd = os.getcwd()
        os.chdir(tempdir)
        try:
            out = io.StringIO()
            err = io.StringIO()
            with mock.patch.object(sys, "argv", list(argv)), \
                    mock.patch.object(sys, "path", list(sys.path)), \
                    mock.patch.dict(os.environ), \
                    contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                os.environ.pop("SCRIPT_FILENAME", None)
                ret = commandline.main()
            return ret, out.getvalue(), err.getvalue()
        finally:
            # leave the directory before it is removed
            os.chdir(cwd)

    def files_under(self, path):
        found = {}
        for root, _dirs, files in os.walk(path):
            for name in files:
                full = os.path.join(root, name)
                with open(full) as fp:
                    found[os.path.relpath(full, path)] = fp.read()
        return found

    def test_unknown_command_lists_the_commands(self):
        ret, _, err = self.run_main(["pyblosxom-cmd", "nosuchcommand"])
        self.assertEqual(ret, 1)
        self.assertIn("Command 'nosuchcommand' does not exist.", err)
        for name, _func, _help in commandline.DEFAULT_HANDLERS:
            self.assertRegex(err, r"(?m)^    %s " % re.escape(name))

    def test_create_makes_a_blog_with_the_flavours(self):
        # "create" is found among the commands and run, and the blog
        # it makes holds a copy of every flavour file
        ret, _, _ = self.run_main(["pyblosxom-cmd", "create", "newblog"])
        self.assertEqual(ret, 0)

        blog = os.path.join(self.get_temp_dir(), "newblog")
        for name in ("config.py", "blog.ini", "pyblosxom.cgi"):
            self.assertTrue(os.path.isfile(os.path.join(blog, name)), name)
        self.assertTrue(
            os.path.isfile(os.path.join(blog, "entries", "firstpost.txt")))

        source = os.path.join(os.path.dirname(commandline.__file__),
                              "flavours")
        expected = self.files_under(source)
        self.assertIn(os.path.join("html.flav", "story"), expected)
        self.assertEqual(
            self.files_under(os.path.join(blog, "flavours")), expected)

    def test_test_command_reports_each_plugin(self):
        # a plugin that can verify its installation is listed with its
        # name, file and version, and with the result
        plugin = mock.Mock(spec=["__name__", "__file__", "__version__",
                                 "verify_installation"])
        plugin.__name__ = "exampleplugin"
        plugin.__file__ = "/plugins/exampleplugin.py"
        plugin.__version__ = "4.5.6"
        plugin.verify_installation.return_value = 1

        datadir = self.get_temp_dir()
        blog = Pyblosxom({"datadir": datadir}, {})
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["pyblosxom-cmd", "test"]), \
                mock.patch.object(commandline, "build_pyblosxom",
                                  return_value=blog), \
                mock.patch.object(plugin_utils, "plugins", [plugin]), \
                mock.patch.object(plugin_utils, "bad_plugins", []), \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            ret = commandline.test_installation(
                "test", ["pyblosxom-cmd", "test"])

        self.assertIsNone(ret)
        text = out.getvalue()
        self.assertIn("plugin:  exampleplugin", text)
        self.assertIn("file:    /plugins/exampleplugin.py", text)
        self.assertIn("version: 4.5.6", text)
        self.assertIn("PASS", text)
        plugin.verify_installation.assert_called_once()
