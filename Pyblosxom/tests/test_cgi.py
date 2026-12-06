#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""Tests that run the ``pyblosxom.cgi`` script made by
``pyblosxom-cmd create`` the way a web server runs a CGI script.
"""

import os
import stat
import subprocess
import sys

import Pyblosxom
from Pyblosxom.tests import UnitTestBase

# The directory that holds the Pyblosxom package.
CODEBASE = os.path.dirname(os.path.dirname(os.path.abspath(Pyblosxom.__file__)))

CREATE_BLOG = ("import sys\n"
               "from Pyblosxom.commandline import command_line_handler\n"
               "sys.exit(command_line_handler('pyblosxom-cmd', sys.argv))\n")

JAPANESE = "日本語の記事"


def base_environ():
    """A small environment that does not depend on the caller's.

    The locale is fixed to C and Python's text streams to ASCII, so a
    response that went through a text stream instead of being written
    as bytes fails loudly on non-ASCII content.
    """
    env = {"PATH": os.environ.get("PATH", os.defpath),
           "LC_ALL": "C",
           "LANG": "C",
           "PYTHONIOENCODING": "ascii"}
    # Windows cannot start Python without these.
    for name in ("SYSTEMROOT", "TEMP", "TMP"):
        if name in os.environ:
            env[name] = os.environ[name]
    return env


class TestCGI(UnitTestBase):
    def setUp(self):
        UnitTestBase.setUp(self)
        tempdir = self.get_temp_dir()
        # tearDown isn't run if setUp fails
        self.addCleanup(self.tearDown)
        self.blogdir = os.path.join(tempdir, "blog")
        # run everything from a directory that is neither the blog nor
        # the source tree
        self.cwd = os.path.join(tempdir, "elsewhere")
        os.mkdir(self.cwd)

        env = base_environ()
        env["PYTHONPATH"] = CODEBASE
        subprocess.run([sys.executable, "-c", CREATE_BLOG,
                        "create", "--quiet", self.blogdir],
                       cwd=self.cwd, env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=60)

        self.script = os.path.join(self.blogdir, "pyblosxom.cgi")

        # The CGI script finds Pyblosxom through the codebase setting,
        # not through PYTHONPATH, like on a web server where Pyblosxom
        # is not installed.
        with open(os.path.join(self.blogdir, "config.py"), "a",
                  encoding="utf-8") as f:
            f.write("\npy['codebase'] = %r\n" % CODEBASE)

    def write_entry(self, filename, text):
        path = os.path.join(self.blogdir, "entries", filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def run_cgi(self, method="GET", path_info="/", query_string="",
                body=None, extra_env=None):
        env = base_environ()
        env.update({"GATEWAY_INTERFACE": "CGI/1.1",
                    "SERVER_PROTOCOL": "HTTP/1.1",
                    "SERVER_NAME": "localhost",
                    "SERVER_PORT": "80",
                    "SCRIPT_NAME": "/blog/pyblosxom.cgi",
                    "HTTP_HOST": "localhost",
                    "REQUEST_METHOD": method,
                    "PATH_INFO": path_info,
                    "QUERY_STRING": query_string})
        if body is not None:
            env["CONTENT_TYPE"] = "application/x-www-form-urlencoded"
            env["CONTENT_LENGTH"] = str(len(body))
        if extra_env:
            env.update(extra_env)

        proc = subprocess.run([sys.executable, self.script],
                              input=body or b"", cwd=self.cwd, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=60, check=False)
        self.assertEqual(proc.returncode, 0,
                         proc.stderr.decode("utf-8", "replace"))
        self.stderr = proc.stderr
        return proc.stdout

    def parse_response(self, output):
        """Splits CGI output into (status, headers, body bytes)."""
        self.assertIn(b"\r\n\r\n", output)
        head, body = output.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        headers = {}
        for line in lines:
            name, value = line.split(":", 1)
            headers[name.strip().lower()] = value.strip()
        status = headers.pop("status", "200 OK")
        if "content-length" in headers:
            self.assertEqual(int(headers["content-length"]), len(body))
        return status, headers, body

    def test_template_is_python3(self):
        with open(self.script, encoding="utf-8") as f:
            source = f.read()
        self.assertTrue(source.startswith("#!/usr/bin/env python3\n"),
                        source.splitlines()[0])
        self.assertNotIn("has_key", source)

    def test_script_is_executable(self):
        if os.name != "posix":
            self.skipTest("execute permission is a POSIX thing")
        mode = os.stat(self.script).st_mode
        self.assertTrue(mode & stat.S_IXUSR)

    def test_get_front_page(self):
        status, headers, body = self.parse_response(self.run_cgi())
        self.assertEqual(status, "200 OK")
        self.assertTrue(headers["content-type"].startswith("text/html"))
        self.assertIn(b"First post!", body)
        self.assertIn(b"This is your first post!", body)

    def test_get_rss_flavour(self):
        status, headers, body = self.parse_response(
            self.run_cgi(query_string="flav=rss"))
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["content-type"], "text/xml")
        self.assertIn(b"<rss", body)
        self.assertIn(b"First post!", body)

    def test_post_form_is_read(self):
        status, headers, body = self.parse_response(
            self.run_cgi(method="POST", body=b"flav=rss"))
        self.assertEqual(status, "200 OK")
        self.assertEqual(headers["content-type"], "text/xml")
        self.assertIn(b"<rss", body)

    SECRETS = {"HTTP_COOKIE": "session=cookie-secret-4711",
               "HTTP_AUTHORIZATION": "Basic YXV0aC1zZWNyZXQtNDcxMQ==",
               "SERVER_SECRET": "server-secret-4711"}

    def assert_no_secrets(self, data):
        for name, value in self.SECRETS.items():
            self.assertNotIn(name.encode("ascii"), data)
            self.assertNotIn(value.encode("ascii"), data)

    def test_entries_are_not_a_flavour(self):
        # the flavourdir and the datadir are next to each other
        for path_info in ("/", "/../entries"):
            status, headers, body = self.parse_response(
                self.run_cgi(path_info=path_info, query_string="flav=txt",
                             extra_env=self.SECRETS))
            self.assertEqual(status, "404 Not Found", path_info)
            self.assertIn(b"Flavour error", body)
            self.assert_no_secrets(body)
            self.assertNotIn(b"Traceback", self.stderr)

    def test_crash_page_reveals_nothing(self):
        plugins = os.path.join(self.blogdir, "plugins")
        with open(os.path.join(plugins, "crashy.py"), "w",
                  encoding="utf-8") as f:
            f.write("def cb_start(args):\n"
                    "    raise RuntimeError('crashy plugin')\n")
        with open(os.path.join(self.blogdir, "config.py"), "a",
                  encoding="utf-8") as f:
            f.write("\npy['load_plugins'] = ['crashy']\n")

        status, headers, body = self.parse_response(
            self.run_cgi(query_string="q=1", extra_env=self.SECRETS))
        self.assertEqual(status, "500 Internal Server Error")
        self.assert_no_secrets(body)
        for text in (b"Traceback", b"crashy", self.blogdir.encode(),
                     b"Python"):
            self.assertNotIn(text, body)

        # the details are in the web server's error log, without the
        # request headers and the environment
        self.assertIn(b"Traceback", self.stderr)
        self.assertIn(b"RuntimeError: crashy plugin", self.stderr)
        self.assertIn(b"QUERY_STRING='q=1'", self.stderr)
        self.assert_no_secrets(self.stderr)

    def test_non_ascii_entry_is_utf8(self):
        self.write_entry("japanese.txt",
                         "%s\n<p>%s</p>\n" % (JAPANESE, JAPANESE * 2))
        status, headers, body = self.parse_response(
            self.run_cgi(path_info="/japanese.html"))
        self.assertEqual(status, "200 OK")
        self.assertIn("charset=utf-8", headers["content-type"])
        text = body.decode("utf-8")
        self.assertIn(JAPANESE * 2, text)

    def test_non_ascii_path_info(self):
        # the web server passes PATH_INFO on as the bytes of the
        # percent-decoded path, which browsers encode as UTF-8
        if os.name != "posix":
            self.skipTest("the environment holds bytes on POSIX only")
        try:
            os.makedirs(os.path.join(self.blogdir, "entries", "日記"))
        except UnicodeEncodeError:
            self.skipTest("the file system cannot hold Japanese names")
        self.write_entry(os.path.join("日記", "日本語.txt"),
                         "%s\n<p>Diary text</p>\n" % JAPANESE)
        # the script reads the names in the datadir as UTF-8, whatever
        # the locale
        utf8 = {"PYTHONUTF8": "1"}

        status, headers, body = self.parse_response(self.run_cgi(
            path_info="/日記/日本語.html".encode("utf-8"),
            extra_env=utf8))
        self.assertEqual(status, "200 OK")
        text = body.decode("utf-8")
        self.assertIn("Diary text", text)
        self.assertIn(JAPANESE, text)
        self.assertIn(": &#x2F;日記&#x2F;日本語.html</title>", text)
        self.assertIn('href="http://localhost/blog/pyblosxom.cgi/'
                      '%E6%97%A5%E8%A8%98/%E6%97%A5%E6%9C%AC%E8%AA%9E.html"',
                      text)

        status, headers, body = self.parse_response(self.run_cgi(
            path_info="/日記/".encode("utf-8"), extra_env=utf8))
        self.assertEqual(status, "200 OK")
        self.assertIn("Diary text", body.decode("utf-8"))

        # bytes that are not UTF-8, among them overlong encodings of
        # "." and "/"
        for path_info in (b"/\xff\xfe.html", b"/\xe6\x97.html",
                          b"/\xc0\xae\xc0\xae/\xc0\xae\xc0\xae/config.py",
                          b"/\xc0\xae\xc0\xae\xc0\xafentries"):
            status, headers, body = self.parse_response(self.run_cgi(
                path_info=path_info, extra_env=utf8))
            self.assertEqual(status, "404 Not Found", path_info)
            self.assertNotIn(b"Traceback", self.stderr)
            self.assertNotIn(b"Diary text", body)

    def test_https_base_url(self):
        # base_url isn't set in the config, so the links are built
        # from the scheme of the request
        for value in ("on", "yes", "1"):
            status, headers, body = self.parse_response(
                self.run_cgi(extra_env={"HTTPS": value}))
            self.assertEqual(status, "200 OK")
            self.assertIn(b"https://localhost/blog/pyblosxom.cgi", body)

        status, headers, body = self.parse_response(self.run_cgi())
        self.assertIn(b"http://localhost/blog/pyblosxom.cgi", body)
        self.assertNotIn(b"https://", body)

    def test_executable_bit_respects_umask(self):
        if os.name != "posix":
            self.skipTest("POSIX permissions only")
        blogdir = os.path.join(self.get_temp_dir(), "blog2")
        env = base_environ()
        env["PYTHONPATH"] = CODEBASE
        subprocess.run([sys.executable, "-c",
                        "import os\nos.umask(0o017)\n" + CREATE_BLOG,
                        "create", "--quiet", blogdir],
                       cwd=self.cwd, env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=60)
        mode = stat.S_IMODE(os.stat(os.path.join(blogdir,
                                                 "pyblosxom.cgi")).st_mode)
        # readable by owner and group, but the umask takes the
        # executable bit away from the group
        self.assertEqual(mode, 0o760)

    def test_without_request_method_runs_test_command(self):
        env = base_environ()
        proc = subprocess.run([sys.executable, self.script],
                              cwd=self.cwd, env=env,
                              stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=60, check=False)
        out = proc.stdout.decode("ascii", "replace")
        err = proc.stderr.decode("ascii", "replace")
        self.assertNotIn("Traceback", err)
        self.assertEqual(proc.returncode, 0, err)
        self.assertIn("pyblosxom.cgi version", out)
        self.assertIn("datadir", out)
