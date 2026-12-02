.. _hacking-chapter:

======================
 Hacking on PyBlosxom
======================

This will cover installing PyBlosxom from the git repositories in a
way that won't interfere with the packages or modules already installed on 
the system.

Installing PyBlosxom to hack on it is a little different since you:

1. want to be running PyBlosxom from a git clone

2. want PyBlosxom installed such that you don't have to keep
   reinstalling it after every change (an *editable* install)

3. want Paste installed so you can test locally


As such, this document covers installing Pyblosxom into a virtual environment 
and deploying it using Paste.


Requirements
============

This requires:

* Python 3.11 or higher (3.11 to 3.14 are supported)
* `git`_
* the ``venv`` module that comes with Python
* `pytest`_, if you want to run the tests
* `PasteScript`_, the command-line frontend for the Python Paste web
  development utilities

.. _git: http://git-scm.com/
.. _pytest: https://docs.pytest.org/
.. _PasteScript: http://pypi.python.org/pypi/PasteScript

Installation
============

To install:

1. Create a virtual environment for Pyblosxom into a directory of your
   choosing as denoted by ``<VIRTUAL-ENV-DIR>``::

      python3 -m venv <VIRTUAL-ENV-DIR>

   This is the virtual environment that Pyblosxom will run in.  If you
   decide to delete Pyblosxom at some point, you can just remove this
   virtual environment directory.

2. Activate the virtual environment::

      source <VIRTUAL-ENV-DIR>/bin/activate

   Remember to activate the virtual environment **every** time you do
   something with Pyblosxom.

   Additionally, if you're running Pyblosxom from CGI or a cron job,
   you want to use the ``python`` interpreter located in the ``bin``
   directory of your virtual environment--not the system one.

3. Using git, clone the Pyblosxom repository::

      git clone https://github.com/daemonfreaks/pyblosxom.git

4. Change directories into the ``pyblosxom`` directory and run::

      pip install -e .

5. To run the tests, install pytest and run it from the top directory
   of the repository::

      pip install pytest
      pytest

   The tests are in ``Pyblosxom/tests``.  See :doc:`dev_testing` for
   more.


Running Pyblosxom
=================

When you want to run Pyblosxom from your git clone in your virtual
environment, you will:

1. Make sure the virtual environment is activated and if it isn't do::

      source <VIRTUAL-ENV-DIR>/bin/activate

2. Change directories into where you have your blog and do::

      paster serve blog.ini
	  
Note: If you get an error message about "paster" not being currently 
installed, or about the system not finding PyBlosxom, it is likely
that you have Paster and PyBlosxom installed in different places.
To ensure Paster is installed in your virtualenv, make sure it 
is activated (see step 1) and then use pip to install paste.

Note 2: Due to a bug in some linux distributions, it is recommended
to install paste in the following three steps::

	pip install paste
	pip install pastedeploy 
	pip install pastescript


Updating Pyblosxom
==================

Because you installed Pyblosxom with ``pip install -e .``, when you
make changes to the Pyblosxom code, they'll be available in the
environment---you don't need to reinstall it.


Where to go from here
======================

Once set up, you can continue to :ref:`Creating a blog` in the
installation chapter.
