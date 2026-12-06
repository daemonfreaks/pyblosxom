#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for tools.get_logger."""

import logging
import os
import shutil
import tempfile
import unittest

from Pyblosxom import tools


class TestGetLogger(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmpdir)
        self.log_file = os.path.join(self.tmpdir, "channel.log")
        self.addCleanup(self.forget_logger)

    def forget_logger(self):
        logger = logging.getLogger("channel")
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        tools._loghandler_registry.pop("%s|channel" % self.log_file, None)

    def test_custom_log_file_gets_one_handler(self):
        # the channel is named after the file, and asking for it again
        # does not add a second handler
        logger = tools.get_logger(self.log_file)
        self.assertEqual(logger.name, "channel")
        self.assertEqual(len(logger.handlers), 1)
        self.assertIn("%s|channel" % self.log_file,
                      tools._loghandler_registry)

        again = tools.get_logger(self.log_file)
        self.assertIs(again, logger)
        self.assertEqual(len(again.handlers), 1)

    def test_custom_log_file_is_written(self):
        logger = tools.get_logger(self.log_file)
        logger.debug("a message for the file")
        for handler in logger.handlers:
            handler.flush()

        with open(self.log_file) as fp:
            text = fp.read()
        self.assertEqual(text.count("a message for the file"), 1)
        self.assertIn("[DEBUG] channel:", text)
