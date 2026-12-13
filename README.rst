.. image:: https://github.com/daemonfreaks/pyblosxom/actions/workflows/tests.yml/badge.svg?branch=master
   :target: https://github.com/daemonfreaks/pyblosxom/actions/workflows/tests.yml
   :alt: Tests
   
=================
 About Pyblosxom
=================

About this fork
===============

This repository (``daemonfreaks/pyblosxom``) is an independent fork of
the `original Pyblosxom project`_, which is archived and no longer
developed.  The fork is not affiliated with the original developers
and was not handed over by them.  It continues the code under the same
MIT license so that Pyblosxom keeps working on current versions of
Python.

* Pyblosxom 1.5.3 is the last release of the original project.
  Everything after it comes from this fork: 1.5.4, the last version
  for Python 2, and the 2.x versions, which need Python 3.11 or later.
* Pyblosxom 2.0 is not a drop-in replacement for 1.5.  Some plugins
  are removed and some behaviour has changed; see ``WHATSNEW``.
* The ``pyblosxom`` package on PyPI belongs to the original project
  and ends at 1.5.3.  This fork is not published there; install it
  from GitHub as described below.
* Report bugs in the `issue tracker`_ of this repository and
  vulnerabilities as described in ``SECURITY.rst``, not to the
  original project.
* The documentation for the original project is on its `old website`_.

.. _original Pyblosxom project: https://github.com/pyblosxom/pyblosxom
.. _issue tracker: https://github.com/daemonfreaks/pyblosxom/issues
.. _old website: https://pyblosxom.github.io/


What is Pyblosxom
=================

Pyblosxom is a lightweight blog system.  It was originally a Python
clone of `Blosxom`_ but has since evolved into a blog system of its
own reminiscent of `Blosxom`_.

.. _Blosxom: https://www.blosxom.com/

Pyblosxom focuses on three things:

**simplicity**

  Pyblosxom stores all data on the file system in plain text files.
  This allows you to use any text editor to create, update and
  manipulate entries.  You can also use existing text-manipulation
  tools, version control, scripts, grep, ...  for managing your blog.

  Pyblosxom can run as a CGI script, WSGI component or you can use it
  to statically compile your website into HTML/XML files.

  Your workflow is your workflow.

**extensibility**

  Pyblosxom has a plugin framework enabling you to augment and enhance
  Pyblosxom's default behavior.  Plugins are written in Python.  We
  Plugins aren't hard to write.  See ``docs/dev_writing_plugins.rst``
  if you want to write one.

**community**

  Pyblosxom users have different needs and run it on a variety of
  operating systems in a variety of environments.  Issues and pull
  requests are welcome on GitHub.

Pyblosxom is built to let you use existing text-manipulation tools
without having to build the whole ecology from scratch.

Pyblosxom can be run as:

* a "static renderer" and compile your blog
* a CGI script
* a WSGI application


Why you might not want to use Pyblosxom
=======================================

Pyblosxom is a small open source project and while there is a
community, it's pretty small.  Pyblosxom's features are great but make
it a niche blog system.

Pyblosxom is a *file-based* blog system.  Each blog entry is a
separate file stored in a directory hierarchy on your file system.  By
default, the hierarchy is a category tree meaning each blog entry
belongs in a single category.  By default, mtimes are used as the blog
entry timestamp.  There are plugins that change this behavior, but
require extra configuration to use.

There are a lot of other blog systems out there.  If it's apparent
that Pyblosxom won't work for you, don't force it---use something
else.


Overview of Pyblosxom
=====================

Entries, categories, storage:

* Pyblosxom stores everything as files on the file system---there is
  no database.
* Each blog entry is a file.
* Blog entry files are stored in a directory hierarchy in your *datadir*.
* Each subdirectory in your *datadir* corresponds to a category of
  your blog.

Themes:

* Themes in Pyblosxom are called *flavours*.
* A flavour consists of a set of *templates*.
* Flavours are stored in a directory called the *flavourdir*.
* Pyblosxom comes with several flavours: html, rss20, and atom.
* There's more information on flavours and templates in
  the Flavours and Templates chapter of the manual
  (``docs/flavours_and_templates.rst`` if you're looking at the source).

Plugins:

* Pyblosxom has a plugin system.
* Plugins are written in Python.
* Plugins are loaded using the ``plugin_dirs`` and ``load_plugins``
  configuration variables.
* For more information on using plugins, see Plugins in the manual
  (``docs/plugins.rst`` if you're looking at the source).
* For more information on writing plugins see Writing Plugins
  (``docs/dev_writing_plugins.rst`` if you're looking at the source).


.. _project-details-and-contact:

Project details, contact information, and where to go for help
==============================================================

* Source code: https://github.com/daemonfreaks/pyblosxom
* Issue tracker: https://github.com/daemonfreaks/pyblosxom/issues

The ``master`` branch holds the Python 3 version (2.x).  The
Python 2 version, Pyblosxom 1.5.x, is kept on the ``Pyblosxom-1.5``
branch.


Requirements
============

* Python 3.11 or higher (3.11 to 3.14 are supported)
* (optional) Sphinx for building documentation
* (optional) other things depending on what plugins you install


How to install Pyblosxom
========================

Releases are published on GitHub
(https://github.com/daemonfreaks/pyblosxom/releases).  The ``pyblosxom``
package on PyPI belongs to the original project and holds only the old
Python 2 releases.  Install from GitHub into a virtual environment,
naming the tag of the release::

    python3 -m venv ~/venvs/pyblosxom
    source ~/venvs/pyblosxom/bin/activate
    pip install 'git+https://github.com/daemonfreaks/pyblosxom.git@v2.0.0'

If you're installing for the first time, be sure to read Installing
Pyblosxom in the manual (``INSTALL`` if you're looking at the source).

If you're upgrading from a previous Pyblosxom version, read Upgrading
Pyblosxom in the manual (``UPGRADE`` if you're looking at the source)
as well as What's New in the manual (``WHATSNEW`` if you're looking at
the source) which covers what's new in this version and what you'll
need to change in your blog.


How to find comprehensive documentation
=======================================

The Pyblosxom manual is at https://daemonfreaks.github.io/pyblosxom/.
It is the manual of the ``master`` branch, so it can describe things
that are not in the latest release yet.

Its source is in the ``docs/`` directory of the source tree.  It is
written for Sphinx; ``CONTRIBUTING.rst`` says how to build it.

The manual for the original Python 2 releases is on the `old website`_.


How to contribute and report bugs
=================================

If you have a problem with Pyblosxom, please report it in the `issue
tracker <https://github.com/daemonfreaks/pyblosxom/issues>`_.

If you're able to fix the bug, that helps a ton!  Open a pull request
against the ``master`` branch.  When sending a patch, it helps a lot to
know the details of the bug as well as how you fixed it and whether
there are outstanding issues.  See ``docs/dev_contributing.rst`` for
more.


Security
========

Please do not report security vulnerabilities in the public issue
tracker.  See `SECURITY.rst
<https://github.com/daemonfreaks/pyblosxom/blob/master/SECURITY.rst>`_
for how to report them privately.


How to run unit tests
=====================

Tests are written with the Python unittest module and are run with
`pytest <https://docs.pytest.org/>`_.  They live in ``Pyblosxom/tests``.

To run the tests, do this from the top directory of the repository::

    pip install pytest
    pytest

If you would like to add tests to the test suite, please do and send
us patches!
