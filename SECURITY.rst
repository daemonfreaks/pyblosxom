===============
Security Policy
===============

Supported versions
==================

Pyblosxom is maintained by volunteers.  Only the latest state of the
``master`` branch and the latest 2.x release (once one has been
released) receive security fixes.

The 1.5.x line (Python 2, branch ``Pyblosxom-1.5``, last release 1.5.4)
is no longer maintained and gets no fixes, security fixes included.


Reporting a vulnerability
=========================

Please report vulnerabilities privately.  Do **not** open a public
issue, pull request or discussion for a vulnerability.

Use GitHub's private vulnerability reporting: open the repository's
**Security** tab and choose **Report a vulnerability**, or go directly
to https://github.com/daemonfreaks/pyblosxom/security/advisories/new.

A useful report includes:

* the version of Pyblosxom, or the commit of ``master``, that you tested
* the Python version and how Pyblosxom is run (CGI, WSGI or static
  rendering)
* the relevant configuration and the plugins that are involved
* the steps to reproduce the problem
* the impact, meaning what an attacker can do and what they need for it


What to expect
==============

This is a volunteer-run project, so there are no guaranteed response
times.  Reports are acknowledged and handled as time allows.  Fixes are
developed privately and released as part of a normal update.  Details
of the vulnerability are kept private: the project does not publish
advisories that describe how to exploit it.
