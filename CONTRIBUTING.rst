=========================
Contributing to Pyblosxom
=========================

Thank you for helping.  Issues and pull requests are welcome.


Security problems
=================

Do not report vulnerabilities in the public issue tracker.  See
`SECURITY.rst <SECURITY.rst>`_ for how to report them privately.


Reporting bugs
==============

Report bugs and ask questions in the `issue tracker
<https://github.com/daemonfreaks/pyblosxom/issues>`_.  Please include
the Pyblosxom version or commit, your Python version, and the steps to
reproduce the problem.


Development environment
=======================

You need Python 3.11 or higher and git.

::

    git clone https://github.com/daemonfreaks/pyblosxom.git
    cd pyblosxom
    python3 -m venv venv
    source venv/bin/activate
    pip install -e .
    pip install pytest
    pytest

On Windows, activate the environment with ``venv\Scripts\activate``
instead of the ``source`` line.

Run ``pytest`` from the root of the repository.  The tests are in
``Pyblosxom/tests``.  See ``docs/dev_hacking.rst`` and
``docs/dev_testing.rst`` for more.


Pull requests
=============

* Target the ``master`` branch.
* Write the pull request description, commit messages and code comments
  in English.
* Add or update tests for changes in behaviour.
* CI must pass on Python 3.11 to 3.14.
* Do not add runtime dependencies without discussing it in an issue
  first.
* Update the documentation in ``docs/`` when you change or add a
  feature.
* Documentation files are written in reStructuredText (``.rst``), not
  Markdown.  The only exception is ``SECURITY.md``, a pointer to
  ``SECURITY.rst`` that GitHub needs to show the security policy.


Licensing
=========

Pyblosxom is released under the `MIT license <LICENSE>`_ and stays that
way.  A contribution must be your own work, or come from a source whose
license is compatible with MIT.  Code derived from GPL or other
incompatible sources, or of unknown origin, cannot be accepted.
