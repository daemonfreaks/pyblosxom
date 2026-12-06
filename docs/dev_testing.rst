.. highlight:: python
   :linenothreshold: 5

=======
Testing
=======

In the pyblosxom git repository, there are two big things that have
test suites:

1. the Pyblosxom core code
2. the plugins that are in plugins/

These have two separate testing infrastructures, but both are based on
unittest which comes with Python.


Pyblosxom core code testing
===========================

These tests are located in ``Pyblosxom/tests/`` and test the Pyblosxom
core functionality and all core plugins.

Tests are run with `pytest <https://docs.pytest.org/>`_.  Install it
and run it from the top directory of the repository::

   pip install pytest
   pytest

pytest finds the tests in files in ``Pyblosxom/tests/`` where the
filename starts with ``test_`` and ends in ``.py``.

To run the tests in a single file::

   pytest Pyblosxom/tests/test_tools.py

To see how much of the code the tests run, install `pytest-cov
<https://pytest-cov.readthedocs.io/>`_ and add ``--cov``::

   pip install pytest-cov
   pytest --cov --cov-report=term-missing

This prints a table with the coverage of each file in ``Pyblosxom/``
and the lines that no test runs.  The tests themselves are left out of
the table, and files that no test imports are listed at 0%.  The
settings are in ``pyproject.toml``.  Continuous integration prints the
same table in the log of every run and puts a copy on the summary page
of the run.  No minimum is enforced.

The ``Pyblosxom.tests`` package defines helper functions, classes, and
other things to make testing easier.

Writing tests is pretty easy:

1. create a file in ``Pyblosxom/tests/`` with a filename that starts
   with ``test_`` and ends with ``.py``.

2. import ``UnitTestBase`` from ``Pyblosxom.tests``

3. create a subclass of ``UnitTestBase``

4. write some tests using pretty standard unittest stuff

See ``Pyblosxom/tests/`` for examples testing the core as well as core
plugins.


Summary
=======

That's about it!

Writing tests is a great way to start contributing to this project and
it will help you learn the code base.  If you're at all interested,
let us know!

Adding tests for the code we're writing helps us a TON in the quality
department.  Pyblosxom 1.5 is ten times as good as previous versions
because we've got a better testing infrastructure and we're testing
plugin functionality.

Many thanks to Ryan Barret for the awesome work he did a while back
writing tests for plugins.
