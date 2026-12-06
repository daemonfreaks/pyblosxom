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
import uuid

from Pyblosxom import tools


class TestGetLogger(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmpdir)

        # a channel of its own, so that no other logger is touched;
        # loggers live as long as the process, so what the test
        # changes on it is put back
        self.name = "pyblosxom-test-%s" % uuid.uuid4().hex
        self.log_file = os.path.join(self.tmpdir, self.name + ".log")
        self.key = "%s|%s" % (self.log_file, self.name)
        logger = logging.getLogger(self.name)
        self.addCleanup(self.restore_logger, list(logger.handlers),
                        logger.level, logger.propagate)

    def restore_logger(self, handlers, level, propagate):
        logger = logging.getLogger(self.name)
        for handler in list(logger.handlers):
            if handler not in handlers:
                logger.removeHandler(handler)
                handler.close()
        logger.setLevel(level)
        logger.propagate = propagate
        tools._loghandler_registry.pop(self.key, None)

    def test_custom_log_file_gets_one_handler(self):
        # the channel is named after the file, and asking for it again
        # does not add a second handler
        logger = tools.get_logger(self.log_file)
        self.assertEqual(logger.name, self.name)
        self.assertEqual(len(logger.handlers), 1)
        self.assertIn(self.key, tools._loghandler_registry)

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
        self.assertIn("[DEBUG] %s:" % self.name, text)
