=================
 Release process
=================

This is how this fork of Pyblosxom (https://github.com/daemonfreaks/pyblosxom)
numbers and makes its releases.  Releases are tagged in git and
published as GitHub Releases.


Version numbers
===============

Versions are ``MAJOR.MINOR.PATCH`` in the form that :pep:`440`
defines:

* ``2.0.0``, ``2.0.1``, ``2.1.0`` - releases.  ``PATCH`` goes up for
  releases with fixes only, ``MINOR`` for new features, ``MAJOR`` for
  changes that need blogs or plugins to be changed.

* ``2.0.0rc1``, ``2.0.0rc2`` - release candidates, published before
  a release so that it can be tried on real blogs.

* ``2.0.0.dev`` - the version on ``master`` between releases: the
  next release followed by ``.dev``.  Tools that follow :pep:`440`
  write it as ``2.0.0.dev0``, for example in the names of built
  files.

The version is set in one place, ``__version__`` in
``Pyblosxom/_version.py``; ``pyproject.toml`` reads it from there.

The tag of a release is ``v`` followed by the version: ``v2.0.0``,
``v2.0.0rc1``.  Tags are annotated tags, like the tags of earlier
versions (``v1.5.4``).


Making a release
================

Releases are made from ``master``.  The examples are for ``2.0.0``;
for a release candidate, use ``2.0.0rc1`` and ``v2.0.0rc1`` instead.

1. In a pull request to ``master``:

   * In ``WHATSNEW``, change the heading of the section for the
     release from "(not released yet)" to the month and year, for
     example "What's new in 2.0.0 (January 2027)", and check that the
     section is complete.  Release candidates keep "(not released
     yet)".

   * For a release (not for a release candidate), check the
     installation instructions in ``README.rst``, ``INSTALL``,
     ``UPGRADE`` and the ``WHATSNEW`` section: they must name the tag
     of the release (``@v2.0.0``) where they install from GitHub, and
     must not say that nothing has been released.

   * Set the version in ``Pyblosxom/_version.py``::

         __version__ = "2.0.0"

   * Set ``version`` and ``release`` in ``docs/conf.py``.

   Merge it once the tests pass.

2. Get the merged ``master`` and run the tests on every supported
   Python version (3.11 to 3.14)::

       git switch master
       git pull
       for v in 3.11 3.12 3.13 3.14; do
           uv run --no-project --python "$v" --with pytest python -m pytest
       done

   The GitHub Actions run of the merge must pass as well.

3. Build the sdist and the wheel and check them::

       rm -rf dist
       python -m build
       python -m twine check dist/*

   ``python -m build`` needs the ``build`` package and ``twine
   check`` the ``twine`` package (``pip install build twine``, or
   ``uv run --no-project --with build python -m build``).  Check that
   the file names carry the version (``pyblosxom-2.0.0.tar.gz``,
   ``pyblosxom-2.0.0-py3-none-any.whl``), then install the wheel into
   a new virtual environment and try it::

       python3 -m venv /tmp/relcheck
       /tmp/relcheck/bin/pip install dist/pyblosxom-2.0.0-py3-none-any.whl
       /tmp/relcheck/bin/pyblosxom-cmd --version
       (cd /tmp && /tmp/relcheck/bin/pyblosxom-cmd create relblog)
       (cd /tmp/relblog && /tmp/relcheck/bin/pyblosxom-cmd test)

   ``/tmp/relcheck`` and ``/tmp/relblog`` must not exist beforehand.
   The parentheses keep the shell in the repository for the next
   steps.

4. Tag the release commit and push the tag::

       git tag -a v2.0.0 -m "Version 2.0.0"
       git push origin v2.0.0

5. Create the GitHub Release from the tag and attach the sdist and
   the wheel.  For the notes, put the ``WHATSNEW`` section of the
   release into a file (``notes.md`` here; GitHub reads it as
   Markdown)::

       gh release create v2.0.0 --verify-tag --title "Pyblosxom 2.0.0" \
           --notes-file notes.md \
           dist/pyblosxom-2.0.0.tar.gz dist/pyblosxom-2.0.0-py3-none-any.whl

   For a release candidate, add ``--prerelease``.

6. In a pull request to ``master``, set the version to the next
   version followed by ``.dev`` (``2.0.1.dev`` after ``2.0.0``;
   ``2.0.0.dev`` again after ``2.0.0rc1``) and add a section "What's
   new in 2.0.1 (not released yet)" at the top of ``WHATSNEW``.  After
   a release candidate ``WHATSNEW`` does not change: the section of
   the coming release stays as it is.


Installing a release
====================

Users install a release from GitHub with pip, naming its tag::

    pip install 'git+https://github.com/daemonfreaks/pyblosxom.git@v2.0.0'

The wheel attached to the GitHub Release can be installed as well::

    pip install pyblosxom-2.0.0-py3-none-any.whl


PyPI
====

This fork does not publish to PyPI.  The ``pyblosxom`` project there
belongs to the original maintainers and has the old 1.5.3.  Whether
releases will also go to PyPI is not decided yet
(https://github.com/daemonfreaks/pyblosxom/issues/12).
