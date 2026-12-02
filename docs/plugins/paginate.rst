
.. only:: text

   This document file was automatically generated.  If you want to edit
   the documentation, DON'T do it here--do it in the docstring of the
   appropriate plugin.  Plugins are located in ``Pyblosxom/plugins/``.

===================================================
 paginate - Allows navigation by page for index... 
===================================================

Summary
=======

Plugin for paging long index pages.

Pyblosxom uses the ``num_entries`` configuration variable to prevent
more than ``num_entries`` being rendered by cutting the list down to
``num_entries`` entries.  So if your ``num_entries`` is set to 20, you
will only see the first 20 entries rendered.

The paginate plugin overrides this functionality and allows for
paging.

Paging happens where Pyblosxom would otherwise cut the list down: on
the front page (``truncate_frontpage``), on category pages
(``truncate_category``), on date archives if ``truncate_date`` is set
(by default all entries of a date archive are shown, so it isn't
paged), and on the pages of plugins that use the same mechanism, such
as the tag pages of the tags plugin (``truncate_tags``).  A page that
has no more than ``num_entries`` entries has no page navigation.


Install
=======

This plugin comes with Pyblosxom.  To install, do the following:

1. Add ``Pyblosxom.plugins.paginate`` to your ``load_plugins`` list
   variable in your ``config.py`` file.

   Make sure it's the first plugin in the ``load_plugins`` list so
   that it has a chance to operate on the entry list before other
   plugins.

2. Add the ``$(page_navigation)`` variable to your head or foot (or
   both) templates.  This is where the page navigation HTML will
   appear.

3. Optionally, style the links with the CSS class ``paginate``.


Configuration
=============

Here are some additional configuration variables to adjust the
behavior:

``paginate_count_from``

   Defaults to 0.

   This is the number to start counting from.  Some folks like their
   pages to start at 0 and others like it to start at 1.  This enables
   you to set it as you like.

   Example::

      py["paginate_count_from"] = 1


``paginate_previous_text``

   Defaults to "&lt;&lt;".

   This is the text for the "previous page" link.  It is HTML.


``paginate_next_text``

   Defaults to "&gt;&gt;".

   This is the text for the "next page" link.  It is HTML.


``paginate_first_last``

   Defaults to 0.

   Set this to 1 to add links to the first and last page.


``paginate_first_text``

   Defaults to "&lt;&lt;&lt;".

   This is the text for the "first page" link.  It is HTML.


``paginate_last_text``

   Defaults to "&gt;&gt;&gt;".

   This is the text for the "last page" link.  It is HTML.


``paginate_linkstyle``

   Defaults to 1.

   This allows you to change the link style of the paging.

   Style 0::

       [1] 2 3 4 5 6 7 8 9 ... >>

   Style 1::

      Page 1 of 4 >>

   If you want a style different than that, you'll have to copy the
   plugin and implement your own style.


Page URLs
=========

The page to show is taken from the ``page`` query string parameter.
The links to the other pages are the URL of the page being shown
(``base_url`` followed by the path of the request) with the
``page`` parameter set; other query string parameters, such as
``flav``, are kept.  The link to the first page has no ``page``
parameter.  For example, with ``num_entries`` set to 5,
``paginate_count_from`` set to 1 and 12 entries in the ``dev``
category::

    http://example.com/blog/dev/             entries 1 to 5
    http://example.com/blog/dev/?page=2      entries 6 to 10
    http://example.com/blog/dev/?page=3      entries 11 and 12
    http://example.com/blog/dev/?page=4      404 Not Found

A ``page`` value that is not a number is ignored and the first page is
shown.  A number for a page that doesn't exist (too big, or smaller
than ``paginate_count_from``) shows the "not found" page.  If the
parameter is given more than once, the first one is used.  A list that
fits on one page is not paged at all: ``page`` is ignored there.


Note about static rendering
===========================

This plugin works with static rendering, but the urls look
different. Instead of adding a ``page=4`` kind of thing to the
querystring, this adds it to the file name of the index.

For example, say your front page was ``/index.html``,
``paginate_count_from`` was 1 and you had 5 pages of entries.  Then
the urls would look like this::

    /index.html           first page
    /index_page2.html     second page
    /index_page3.html     third page
    ...

With the default ``paginate_count_from`` of 0, the second page is
``/index_page1.html``.

When the first page of an index is rendered, the other pages of that
index are rendered as well.  This works for the index pages that the
static renderer renders (``.../index.<flavour>``).  Other pages, such
as the pages of ``static_urls`` and urls with a query string, are cut
down to ``num_entries`` entries and get no page navigation when they
are rendered statically.

During static rendering, a file name of the form
``index_page<number>.<flavour>`` always means a page of an index, so
don't give an entry such a name.


License
=======

Plugin is distributed under license: MIT
