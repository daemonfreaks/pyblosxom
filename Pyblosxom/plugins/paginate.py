#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (c) 2004-2012 Will Kahn-Greene
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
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

"""

__author__ = "Will Kahn-Greene"
__email__ = "willg at bluesock dot org"
__version__ = "2026-12-02"
__url__ = "http://pyblosxom.github.com/"
__description__ = (
    "Allows navigation by page for indexes that have too many entries.")
__category__ = "display"
__license__ = "MIT"
__registrytags__ = "1.5, core"


import html
import posixpath
import re
import urllib.parse

from Pyblosxom import forms
from Pyblosxom.tools import pwrap_error, quote_url_path, render_url_statically


# A page number in the query string.  Anything else is not a page
# number and is ignored.
PAGE_RE = re.compile(r"-?[0-9]+")

# Page numbers with more digits than this can't be the number of a
# page that exists; they aren't converted to int at all.
MAX_PAGE_DIGITS = 15

# The file name of a page of an index during static rendering:
# "index_page2.html" is page 2 of "index.html".
STATIC_PAGE_RE = re.compile(
    r"index_page([0-9]{1,%d})((?:\.[^./]*)?)" % MAX_PAGE_DIGITS)


def verify_installation(request):
    config = request.get_configuration()
    num_entries = config.get("num_entries", 5)
    if not (isinstance(num_entries, int) and num_entries > 0):
        pwrap_error(
            "The config property 'num_entries' is not a positive "
            "integer.  paginate won't do anything then.  Either set "
            "num_entries to a positive integer (it defaults to 5), or "
            "disable the paginate plugin.  "
            "See the documentation at the top of the paginate plugin "
            "code file for more details.")
        return False
    return True


def _int_config(config, name, default):
    value = config.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value


class PageDisplay:
    """Renders the page navigation.

    :param page_url: function that takes a page number and returns the
        URL of that page, escaped for an HTML attribute value
    :param current_page: the number of the page being shown
    :param first_page: the number of the first page
    :param last_page: the number of the last page
    """
    def __init__(self, page_url, current_page, first_page, last_page,
                 previous_text, next_text, linkstyle, first_last,
                 first_text, last_text):
        self._page_url = page_url
        self._current_page = current_page
        self._first_page = first_page
        self._last_page = last_page
        self._previous = previous_text
        self._next = next_text
        self._linkstyle = linkstyle
        self._first_last = first_last
        self._first = first_text
        self._last = last_text

    def _link(self, page, text):
        return '<a class="paginate" href="%s">%s</a>' % (
            self._page_url(page), text)

    def __str__(self):
        current = self._current_page
        output = []

        if current != self._first_page:
            if self._first_last:
                output.append(self._link(self._first_page, self._first)
                              + "&nbsp;")
            output.append(self._link(current - 1, self._previous)
                          + "&nbsp;")

        if self._linkstyle == 0:
            for i in range(self._first_page, self._last_page + 1):
                if i == current:
                    output.append("[%d]" % i)
                else:
                    output.append(self._link(i, str(i)))
        else:
            output.append(" Page %d of %d " % (current, self._last_page))

        if current != self._last_page:
            output.append("&nbsp;" + self._link(current + 1, self._next))
            if self._first_last:
                output.append("&nbsp;" + self._link(self._last_page,
                                                    self._last))

        return " ".join(output)


def requested_page(request, count_from):
    """Returns the page number asked for in the query string,
    ``count_from`` if there is none, or ``None`` if it is a number that
    can't be the number of a page.
    """
    value = request.get_form().getfirst("page")
    if not (isinstance(value, str) and PAGE_RE.fullmatch(value)):
        return count_from
    if len(value.lstrip("-")) > MAX_PAGE_DIGITS:
        return None
    return int(value)


def dynamic_page_url(request, count_from):
    """Returns a function that makes the URL of a page of the page
    being shown: ``base_url`` and the path of the request, with the
    ``page`` parameter set in the query string.
    """
    config = request.get_configuration()
    http = request.get_http()

    # the path is the one Pyblosxom found the entries for; it is
    # percent-encoded the same way as data["url"]
    path = http.get("PATH_INFO", "")
    if not isinstance(path, str):
        path = ""
    url = config.get("base_url", "") + quote_url_path(path)

    query = http.get("QUERY_STRING", "")
    try:
        params = urllib.parse.parse_qsl(
            query if isinstance(query, str) else "",
            keep_blank_values=True, encoding=forms.ENCODING,
            errors=forms.ERRORS, max_num_fields=forms.MAX_NUM_FIELDS)
    except ValueError:
        params = []
    params = [(k, v) for k, v in params if k != "page"]

    def page_url(page):
        p = list(params)
        if page != count_from:
            p.append(("page", str(page)))
        if p:
            return html.escape(
                url + "?" + urllib.parse.urlencode(
                    p, quote_via=urllib.parse.quote))
        return html.escape(url)

    return page_url


def static_page_path(request, count_from):
    """During static rendering, returns a function that makes the path
    (below ``base_url``) of a page of the index being rendered, or
    ``None`` if what is being rendered isn't an index.
    """
    http = request.get_http()
    path = http.get("PATH_INFO", "")
    if not isinstance(path, str):
        return None
    if http.get("QUERY_STRING"):
        # the other pages would be rendered without the query string
        return None
    directory, filename = posixpath.split(path)
    name, ext = posixpath.splitext(filename)
    if name != "index":
        return None
    directory = directory.rstrip("/")

    def page_path(page):
        if page == count_from:
            return "%s/index%s" % (directory, ext)
        return "%s/index_page%d%s" % (directory, page, ext)

    return page_path


def page(request, num_entries, entry_list):
    """Returns the entries of the page to show, or ``None`` if the
    list is not paged.  Sets ``page_navigation`` in the data dict if
    the list is paged.
    """
    config = request.get_configuration()
    data = request.get_data()

    if not (isinstance(entry_list, list) and isinstance(num_entries, int)
            and 0 < num_entries < len(entry_list)):
        return None

    count_from = _int_config(config, "paginate_count_from", 0)
    last_page = count_from + (len(entry_list) - 1) // num_entries

    static = data.get("STATIC")
    if static:
        page_path = static_page_path(request, count_from)
        if page_path is None:
            # we can't make URLs for the other pages
            return None
        base_url = config.get("base_url", "")
        page_url = lambda page: html.escape(
            base_url + quote_url_path(page_path(page)))
        current = data.get("paginate_page", count_from)
    else:
        page_url = dynamic_page_url(request, count_from)
        current = requested_page(request, count_from)

    if current is None or not count_from <= current <= last_page:
        # there is no such page
        return []

    linkstyle = _int_config(config, "paginate_linkstyle", 1)
    if linkstyle > 1:
        linkstyle = 1

    data["page_navigation"] = PageDisplay(
        page_url, current, count_from, last_page,
        config.get("paginate_previous_text", "&lt;&lt;"),
        config.get("paginate_next_text", "&gt;&gt;"),
        linkstyle,
        bool(config.get("paginate_first_last", 0)),
        config.get("paginate_first_text", "&lt;&lt;&lt;"),
        config.get("paginate_last_text", "&gt;&gt;&gt;"))

    # When the first page of an index is rendered statically, the
    # other pages of the index are rendered as well.  (Pages are also
    # rendered with STATIC set by "pyblosxom-cmd renderurl", which
    # doesn't need a static_dir and doesn't write files.)
    if static and "paginate_page" not in data and config.get("static_dir"):
        for i in range(count_from + 1, last_page + 1):
            print("   rendering page %s ..." % page_path(i))
            render_url_statically(dict(config), page_path(i), "")

    begin = (current - count_from) * num_entries
    return entry_list[begin:begin + num_entries]


def cb_truncatelist(args):
    request = args["request"]
    data = request.get_data()

    # page where Pyblosxom would cut the list down to num_entries
    if not data.get("truncate"):
        return None

    return page(request, request.get_configuration().get("num_entries", 5),
                args["entry_list"])


def cb_pathinfo(args):
    request = args["request"]
    data = request.get_data()

    # This only kicks in during static rendering.
    if not data.get("STATIC"):
        return

    http = request.get_http()
    path = http.get("PATH_INFO", "")
    if not isinstance(path, str):
        return

    # Handle the http://example.com/index_page5.html case.  If we see
    # that, put the page number in the data dict under
    # "paginate_page" and turn the path into the one of the index.
    directory, filename = posixpath.split(path)
    match = STATIC_PAGE_RE.fullmatch(filename)
    if match is None:
        return

    http["PATH_INFO"] = posixpath.join(directory, "index" + match.group(2))
    data["paginate_page"] = int(match.group(1))
