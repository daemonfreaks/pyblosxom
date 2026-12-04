#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
Tests for the mail notification of the comments plugin.
"""

import email
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from Pyblosxom.plugins import comments


ENTRY = {"file_path": "cat/entry", "absolute_path": "cat", "fn": "entry"}

COMMENT = {
    "author": "José",
    "description": "café 日本語",
    "ipaddress": "192.0.2.1",
    "email": "jose@example.com",
    "link": "http://example.com/",
    "pubDate": "1165000000.0",
}


# the stand-in for the MTA command is a shell script
needs_sh = unittest.skipUnless(os.name == "posix", "needs /bin/sh")


class TestCommentMail(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmpdir)

        self.config = {
            "base_url": "http://blog.example",
            "comment_dir": os.path.join(self.tmpdir, "comments"),
            "comment_smtp_to": "me@example.com",
            "comment_smtp_from": "blog@example.com",
        }

        self.logger = mock.Mock()
        patcher = mock.patch.object(
            comments.tools, "get_logger", return_value=self.logger)
        patcher.start()
        self.addCleanup(patcher.stop)

        # no name lookups in the tests
        patcher = mock.patch("socket.gethostbyaddr", side_effect=OSError)
        patcher.start()
        self.addCleanup(patcher.stop)

    def send(self):
        """Sends the mail in a thread, so that a send that blocks
        fails the test instead of stopping the test run."""
        thread = threading.Thread(
            target=comments.send_email,
            args=(self.config, ENTRY, dict(COMMENT),
                  self.config["comment_dir"], "entry-1.cmt"),
            daemon=True)
        thread.start()
        thread.join(30)
        self.assertFalse(thread.is_alive(), "send_email did not return")

    def make_mta(self, script):
        """Writes a stand-in for the MTA command and returns the file
        it stores its arguments and its input in."""
        mta = os.path.join(self.tmpdir, "mta.sh")
        out = os.path.join(self.tmpdir, "mta.out")
        with open(mta, "w") as fp:
            fp.write("#!/bin/sh\n")
            fp.write('echo "ARGS: $@" > "%s"\n' % out)
            fp.write('cat >> "%s"\n' % out)
            fp.write(script)
        os.chmod(mta, 0o755)
        self.config["comment_mta_cmd"] = mta
        return out

    @needs_sh
    def test_mta_command(self):
        out = self.make_mta("echo queued\n")
        self.send()

        with open(out, encoding="utf-8") as fp:
            text = fp.read()
        self.assertIn("ARGS: -s", text)
        self.assertIn("me@example.com", text.splitlines()[0])
        self.assertIn("From: blog@example.com", text)
        self.assertIn("To: me@example.com", text)
        self.assertIn("Subject: comment on http://blog.example/cat/entry",
                      text)
        self.assertIn("Name: José", text)
        self.assertIn("café 日本語", text)

        self.logger.error.assert_not_called()

    @needs_sh
    def test_mta_command_reports_stderr(self):
        self.make_mta("echo 'no such user' >&2\n")
        self.send()

        self.logger.error.assert_called_once()
        self.assertIn("no such user", str(self.logger.error.call_args))

    @needs_sh
    def test_mta_command_reports_exit_status(self):
        self.make_mta("exit 3\n")
        self.send()

        self.logger.error.assert_called_once()
        self.assertIn("exit status 3", str(self.logger.error.call_args))

    @needs_sh
    def test_mta_command_with_large_output(self):
        # more than a pipe holds: the command must not block
        out = self.make_mta("head -c 300000 /dev/zero | tr '\\0' 'x'\n")
        self.send()

        self.assertTrue(os.path.exists(out))
        self.logger.error.assert_not_called()

    def test_mta_command_that_does_not_exist(self):
        self.config["comment_mta_cmd"] = os.path.join(self.tmpdir, "nope")
        self.send()

        self.logger.error.assert_called_once()

    def test_smtp_server(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host):
                sent["host"] = host

            def sendmail(self, from_addr, to_addrs, msg):
                sent.update(from_addr=from_addr, to_addrs=to_addrs, msg=msg)

            def quit(self):
                sent["quit"] = True

        self.config["comment_smtp_server"] = "mail.example"
        with mock.patch("smtplib.SMTP", FakeSMTP):
            self.send()

        self.assertEqual(sent["host"], "mail.example")
        self.assertEqual(sent["from_addr"], "blog@example.com")
        self.assertEqual(sent["to_addrs"], "me@example.com")
        self.assertTrue(sent["quit"])

        msg = email.message_from_string(sent["msg"])
        self.assertEqual(msg["Subject"],
                         "comment on http://blog.example/cat/entry")
        self.assertEqual(msg.get_content_charset(), "utf-8")
        body = msg.get_payload(decode=True).decode("utf-8")
        self.assertIn("Name: José", body)
        self.assertIn("café 日本語", body)

        self.logger.error.assert_not_called()

    def test_no_python_2_mail_helper(self):
        # createhtmlmail needed modules that only exist in Python 2
        # and nothing called it
        self.assertFalse(hasattr(comments, "createhtmlmail"))
