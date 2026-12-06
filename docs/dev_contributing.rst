.. _dev-contributing:

==============
 Contributing
==============

This covers the basics you need to know for contributing to
PyBlosxom.  The short version is in `CONTRIBUTING.rst
<https://github.com/daemonfreaks/pyblosxom/blob/master/CONTRIBUTING.rst>`_
in the repository root.

.. Note::

   If you think you found a security vulnerability, do not report it in
   the public issue tracker.  See `SECURITY.rst
   <https://github.com/daemonfreaks/pyblosxom/blob/master/SECURITY.rst>`_
   for how to report it privately.


How to clone the project
========================

`PyBlosxom is on GitHub <https://github.com/daemonfreaks/pyblosxom>`_.


If you have a GitHub account [Recommended]
-------------------------------------------

This is the ideal way to contribute because GitHub makes things simple
and convenient .

Go to the project page (https://github.com/daemonfreaks/pyblosxom) and click on
"Fork" at the top right on the screen. GitHub will create a copy of the 
PyBlosxom repository in your account for you to work on.

Create a new branch off of master for any new work that you do.

When you want to send it upstream, create a pull request.

If you need help with this process, `see the GitHub documentation
<http://help.github.com/>`_.


If you don't have a GitHub account
----------------------------------

Clone the project using git::

    git clone https://github.com/daemonfreaks/pyblosxom.git

Set ``user.name`` and ``user.email`` git configuration::

    git config user.name "your name"
    git config user.email "your@email.address"

Create a new branch off of master for any new work that you do.

When you want to send it upstream, do::

    git format-patch --stdout origin/master > NAME_OF_PATCH_FILE.patch

where ``NAME_OF_PATCH_FILE`` is a nice name that's short and
descriptive of what the patch holds and master should be replaced with your 
branch name

Then attach that ``.patch`` file to an issue in the `issue tracker
<https://github.com/daemonfreaks/pyblosxom/issues>`_.


Code conventions
================

Follow `PEP-8 <http://www.python.org/dev/peps/pep-0008/>`_.

Continuous integration checks the code with `ruff
<https://docs.astral.sh/ruff/>`_, and the check has to pass.
``CONTRIBUTING.rst`` in the top directory of the repository says how to
run it yourself.


Tests
=====

Changes to the code are made test first: commit the tests on their
own, see in CI that they fail (or, for a change that is not meant to
change behaviour, that they pass), then commit the change and see that
everything passes.  ``CONTRIBUTING.rst`` in the top directory of the
repository has the steps and the exceptions.

Tests go in ``Pyblosxom/tests/``.  Run them with ``pytest`` from the top
directory of the repository (see :doc:`dev_hacking`).

Continuous integration runs the tests on Python 3.11 to 3.14 for every
pull request, and it has to pass.


Pull requests
=============

* Target the ``master`` branch.
* Write pull requests, commit messages and issues in English.
* Do not add runtime dependencies without discussing it in an issue
  first.


Licensing
=========

Pyblosxom is released under the MIT license and stays that way.  A
contribution must be your own work, or come from a source whose license is
compatible with MIT.  Code derived from GPL or other incompatible sources,
or of unknown origin, cannot be accepted.


Documentation
=============

New features should come with appropriate changes to the documentation.

Documentation is in the ``docs/`` directory, written using
`restructured text <http://docutils.sourceforge.net/rst.html>`_, and
built with `Sphinx <http://sphinx.pocoo.org/>`_.
