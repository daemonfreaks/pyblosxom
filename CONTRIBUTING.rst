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

The code is checked with `ruff <https://docs.astral.sh/ruff/>`_.  CI
runs it on every pull request, with the version below, and it has to
pass::

    pip install ruff==0.17.6
    ruff check .

The rules are in ``pyproject.toml``: the ones that catch bugs (unused
names, syntax errors, common mistakes), not style rules.

The manual in ``docs/`` is built with `Sphinx
<https://www.sphinx-doc.org/>`_.  CI builds it on every pull request,
with the Sphinx version in ``docs/requirements.txt``, and the build
has to finish without a warning::

    pip install -r docs/requirements.txt
    python -m sphinx -b html -W --keep-going -n docs docs/_build/html

The pages are then in ``docs/_build/html``.  The pinned Sphinx version
may need a newer Python than Pyblosxom itself does.


Tests come first
================

Changes to the code are made test first.  A pull request that changes
code goes in this order:

1. Add the tests, without the change itself, as a commit of their own.
   Push it, open the pull request (as a draft, if you like), and look
   at the CI result.  CI runs for pull requests, not for a branch that
   is only pushed.

   * For a bug fix or a new behaviour, the new tests fail, and they
     fail for the reason you expect.
   * For a change that is not meant to change behaviour (a refactoring,
     a cleanup that a linter asks for), the new tests describe the
     current behaviour, and they pass.

2. Add the change as a later commit.  Push it and look at the CI result
   again: the new tests pass and no other test is broken.

3. Say in the pull request description what CI showed at each of the
   two steps: which tests failed at step 1, or that they passed, and
   that everything passed at step 2.

Keep the commits apart, so that the history shows the tests before the
change.  Do not squash them.

If the existing tests already cover the behaviour you are changing, you
do not have to add new ones.  There is no step 1 then: name the tests
that cover the behaviour in the pull request description, and say that
CI passes with the change.

A pull request that only adds or changes tests has no step 2: CI has to
pass, and that is all.

Changes that cannot be tested this way are exempt: changes to the
documentation only, and changes to the CI or packaging configuration
only.

If you send a patch instead of a pull request (see
``docs/dev_contributing.rst``), CI does not run for it.  Keep the same
order of commits in the patch, run the tests yourself after each of the
two steps, and say in the issue what they showed.


Pull requests
=============

* Target the ``master`` branch.
* Write the pull request description, commit messages and code comments
  in English.
* Write the tests first, as described above.
* CI must pass: the tests on Python 3.11 to 3.14, ``ruff check``, and
  the build of the manual.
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
