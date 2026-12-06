#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests for the python code blocks of the pages plugin."""

import subprocess
import sys
import unittest

from Pyblosxom.plugins import pages
from Pyblosxom.pyblosxom import Request


def evaluate(body, http=None):
    return pages.eval_python_blocks(Request({}, http or {}, {}), body)


class TestCodeBlocks(unittest.TestCase):
    def test_body_without_blocks_is_unchanged(self):
        self.assertEqual(evaluate("<p>plain %> text</p>\n"),
                         "<p>plain %> text</p>\n")

    def test_block_is_replaced_with_what_it_prints(self):
        self.assertEqual(evaluate("a <% print('x' * 3) %> b"),
                         "a xxx\n b")

    def test_blocks_share_their_names(self):
        self.assertEqual(
            evaluate("<% n = 2 %>[<% print(n + 1, end='') %>]"),
            "[3]")

    def test_request_is_available(self):
        body = "<% print(request.get_http()['PATH_INFO'], end='') %>"
        self.assertEqual(evaluate(body, {"PATH_INFO": "/pages/x"}),
                         "/pages/x")

    def test_what_goes_to_stderr_is_part_of_the_output(self):
        body = "<% import sys; sys.stderr.write('oops') %>"
        self.assertEqual(evaluate(body), "oops")

    def test_error_in_a_block_is_reported_in_its_place(self):
        self.assertEqual(evaluate("a <% 1/0 %> b <% print(2) %>"),
                         "a ERROR in processing: division by zero\n b 2\n")

    def test_empty_block(self):
        self.assertEqual(evaluate("a<%>b<% %>c"), "abc")

    def test_stdout_and_stderr_are_put_back(self):
        out, err = sys.stdout, sys.stderr
        evaluate("<% print(1) %><% 1/0 %>")
        self.assertIs(sys.stdout, out)
        self.assertIs(sys.stderr, err)


class TestCodeBlockOutput(unittest.TestCase):
    """What a block prints is output.  It is never read as code."""

    def setUp(self):
        self.addCleanup(vars(pages).pop, "ran", None)

    def test_printed_block_is_not_run(self):
        http = {"QUERY_STRING":
                "<% import Pyblosxom.plugins.pages as p; p.ran = 1 %>"}
        body = "a <% print(request.get_http()['QUERY_STRING'], end='') %> b"

        self.assertEqual(evaluate(body, http),
                         "a " + http["QUERY_STRING"] + " b")
        self.assertFalse(hasattr(pages, "ran"))

    def test_printed_block_split_over_two_blocks_is_not_run(self):
        # the start comes from one block and the end from the next
        body = ("<% print('<' + '% import Pyblosxom.plugins.pages as p;'"
                " 'p.ran = 1', end='') %>"
                "<% print(' %' + '>', end='') %>")

        self.assertEqual(
            evaluate(body),
            "<% import Pyblosxom.plugins.pages as p;p.ran = 1 %>")
        self.assertFalse(hasattr(pages, "ran"))

    def test_block_after_printed_block_start_still_runs(self):
        body = "<% print('<' + '%', end='') %> and <% print(1 + 1, end='') %>"
        self.assertEqual(evaluate(body), "<% and 2")


class TestCodeBlockWithoutEnd(unittest.TestCase):
    """These went on for ever, so each runs in a process of its own
    that can be stopped."""

    def evaluate(self, body):
        code = ("import sys\n"
                "from Pyblosxom.plugins import pages\n"
                "from Pyblosxom.pyblosxom import Request\n"
                "out = pages.eval_python_blocks(Request({}, {}, {}), %r)\n"
                "sys.stdout.write(out)\n" % body)
        try:
            proc = subprocess.run([sys.executable, "-c", code],
                                  stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE,
                                  timeout=20, check=False)
        except subprocess.TimeoutExpired:
            self.fail("eval_python_blocks did not return")
        self.assertEqual(proc.returncode, 0,
                         proc.stderr.decode("utf-8", "replace"))
        return proc.stdout.decode("utf-8")

    def test_block_without_end_is_left_as_text(self):
        self.assertEqual(self.evaluate("a <% print(1)"), "a <% print(1)")

    def test_block_without_end_after_a_block(self):
        self.assertEqual(self.evaluate("<% print(1, end='') %> b <% c"),
                         "1 b <% c")

    def test_printed_block_start_without_end(self):
        self.assertEqual(self.evaluate("a <% print('<' + '%', end='') %> b"),
                         "a <% b")
