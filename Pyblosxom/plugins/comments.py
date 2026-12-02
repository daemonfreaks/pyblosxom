#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2003-2011 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
Summary
=======

Adds comments to your blog.  Supports preview, AJAX posting, SMTP
notifications, plugins for rejecting comments (and thus reducing
spam), ...

Comments are stored in a directory that parallels the data directory.
The comments themselves are stored as XML files named
entryname-datetime.suffix.  The comment system allows you to specify
the directory where the comment directory tree will stored, and the
suffix used for comment files.  You need to make sure that this
directory is writable by whatever is running Pyblosxom.

Comments are stored one or more per file in a parallel hierarchy to
the datadir hierarchy.  The filename of the comment is the filename of
the blog entry, plus the creation time of the comment as a float, plus
the comment extension.

Comments now follow the ``blog_encoding`` variable specified in
``config.py``.  If you don't include a ``blog_encoding`` variable,
this will default to utf-8.

Comments will be shown for a given page if one of the following is
true:

1. the page has only one blog entry on it and the request is for a
   specific blog entry as opposed to a category with only one entry
   in it

2. if "showcomments=yes" is in the querystring then comments will
   be shown


.. Note::

   This comments plugin does not work with static rendering.  If you
   are using static rendering to build your blog, you won't be able to
   use this plugin.


Install
=======

This plugin comes with Pyblosxom.  To install, do the following:

1. Add ``Pyblosxom.plugins.comments`` to the ``load_plugins`` list of
   your ``config.py`` file.

   Example::

       py["load_plugins"] = ["Pyblosxom.plugins.comments"]

2. Configure as documented below in the Configuration section.

3. Add templates to your html flavour as documented in the Flavour
   templates section.


Configuration
=============

1. Set ``py['comment_dir']`` to the directory (in your data directory)
   where you want the comments to be stored.  The default value is a
   directory named "comments" in your datadir.

2. (optional) The comment system can notify you via e-mail when new
   comments/trackbacks/pingbacks are posted.  If you want to enable
   this feature, create the following config.py entries:

      py['comment_smtp_from'] - the email address sending the notification
      py['comment_smtp_to']   - the email address receiving the notification

   If you want to use an SMTP server, then set::

      py['comment_smtp_server'] - your SMTP server hostname/ip address

   **OR** if you want to use a mail command, set::

      py['comment_mta_cmd']     - the path to your MTA, e.g. /usr/bin/mail

   Example 1::

      py['comment_smtp_from']   = "joe@joe.com"
      py['comment_smtp_to']     = "joe@joe.com"
      py['comment_smtp_server'] = "localhost"

   Example 2::

      py['comment_smtp_from']   = "joe@joe.com"
      py['comment_smtp_to']     = "joe@joe.com"
      py['comment_mta_cmd']     = "/usr/bin/mail"

3. (optional) Set ``py['comment_ext']`` to the change comment file
   extension.  The default file extension is "cmt".


This module supports the following config parameters (they are not
required):

``comment_dir``

   The directory we're going to store all our comments in.  This
   defaults to datadir + "comments".

   Example::

      py["comment_dir"] = "/home/joe/blog/comments/"

``comment_ext``

   The file extension used to denote a comment file.  This defaults
   to "cmt".

``comment_draft_ext``

   The file extension used for new comments that have not been
   manually approved by you.  This defaults to the value in
   ``comment_ext``---i.e. there is no draft stage.

``comment_smtp_server``

   The smtp server to send comments notifications through.

``comment_mta_cmd``

   Alternatively, a command line to invoke your MTA (e.g.  sendmail)
   to send comment notifications through.

``comment_smtp_from``

   The email address comment notifications will be from.  If you're
   using SMTP, this should be an email address accepted by your SMTP
   server.  If you omit this, the from address will be the e-mail
   address as input in the comment form.

``comment_smtp_to``

   The email address to send comment notifications to.

``comment_nofollow``

   Set this to 1 to add ``rel="nofollow"`` attributes to the links in
   comments and to ``$cmt_optionally_linked_author``.  This is applied
   when comments are shown, so it also covers comments posted before
   you changed it.

``comment_disable_after_x_days``

   Set this to a positive integer and users won't be able to leave
   comments on entries older than x days.

``comment_extra_fields``

   A list of names of additional form fields to store with each
   comment, for plugins or templates that need them.  Defaults to
   ``[]``.  The values are stored and shown as plain text, as
   ``$cmt_<name>``.  Names must start with a letter and contain only
   letters, digits and underscores, and can't be one of the fields
   the plugin sets itself (``title``, ``author``, ``description``,
   ``link``, ``email``, ``pubDate``, ``source``, ``ipaddress`` and so
   on).

   Example::

      py["comment_extra_fields"] = ["location"]

   Other form fields are not stored.  They are still passed to the
   ``comment_reject`` callbacks in the comment dict, so plugins like
   ``check_nonhuman`` keep working.


Related files
=============

.. only:: text

   You can find the comment-story file in the docs at
   http://pyblosxom.github.com/ or in the tarball under
   docs/_static/plugins/comments/.


This plugin has related files like flavour templates, javascript file,
shell scripts and such.  All of these files can be gotten from `here
<../_static/plugins/comments/>`_


Flavour templates
=================

The comments plugin requires at least the ``comment-story``,
``comment``, and ``comment-form`` templates.

The way the comments plugin assembles flavour files is like this::

    comment-story
    comment (zero or more)
    comment-form

Thus if you want to have your entire comment section in a div
container, you'd start the div container at the top of
``comment-story`` and end it at the bottom of ``comment-form``.


comment-story
-------------

The ``comment-story`` template comes at the beginning of the comment
section before the comments and the comment form.


Variables available:

   $num_comments - Contains an integer count of the number of comments
                   associated with this entry


.. only:: text

   You can find the comment-story file in the docs at
   http://pyblosxom.github.com/ or in the tarball under
   docs/_static/plugins/comments/.


Link to file: `comment-story <../_static/plugins/comments/comment-story>`_

.. literalinclude:: ../_static/plugins/comments/comment-story
   :language: html


comment
-------

The ``comment`` template is used to format a single entry that has
comments.

Variables available::

   $cmt_title - the title of the comment
   $cmt_description - the content of the comment or excerpt of the
                      trackback/pingback, as HTML
   $cmt_link - the URL the commenter gave, or the pingback link
               referring to this entry
   $cmt_author - the author of the comment or trackback
   $cmt_optionally_linked_author - the author, wrapped in an <a href> tag
                                   to their link if one was provided
   $cmt_email - the e-mail address the commenter gave
   $cmt_pubDate - the date and time of the comment/trackback/pingback
   $cmt_w3cdate - the same in W3C format, in UTC
   $cmt_date - the date of the comment, in UTC
   $cmt_time - the time of the comment in seconds since the epoch
   $cmt_source - the source of the trackback

All of these are already escaped: ``$cmt_description`` and
``$cmt_optionally_linked_author`` are safe HTML, and every other
variable is escaped text that can be put into HTML text and into
quoted attribute values (``value="$(cmt_author)"``).  Don't escape
them again in HTML templates.  ``$cmt_link`` is empty unless it's an
``http``, ``https`` or ``mailto`` URL.  In feed templates, use
``$(cmt_description_escaped)`` as usual.

The values are cleaned up when comments are shown, not only when they
are posted, so this also holds for comments stored by older versions
of this plugin.


.. only:: text

   You can find the comment-story file in the docs at
   http://pyblosxom.github.com/ or in the tarball under
   docs/_static/plugins/comments/.


Link to file: `comment <../_static/plugins/comments/comment>`_

.. literalinclude:: ../_static/plugins/comments/comment
   :language: html


comment-form
------------

The ``comment-form`` comes at the end of all the comments.  It has the
comment form used to enter new comments.

.. only:: text

   You can find the comment-story file in the docs at
   http://pyblosxom.github.com/ or in the tarball under
   docs/_static/plugins/comments/.


Link to file: `comment-form <../_static/plugins/comments/comment-form>`_

.. literalinclude:: ../_static/plugins/comments/comment-form
   :language: html


What commenters can write
=========================

The name, title and e-mail address are plain text.  The URL must be
an ``http``, ``https`` or ``mailto`` URL; ``http://`` is added if it
has no scheme, and other URLs are dropped.

In the body of a comment:

* Line breaks are kept.  ``<p>`` and ``<br>`` also make line breaks.

* These tags can be used, without attributes: ``<b>``, ``<i>``,
  ``<em>``, ``<strong>``, ``<abbr>``, ``<acronym>``, ``<big>``,
  ``<small>``, ``<cite>``, ``<code>``, ``<dfn>``, ``<kbd>``,
  ``<pre>``, ``<sub>``, ``<sup>``, ``<tt>``, ``<var>``,
  ``<blockquote>``, ``<ul>``, ``<ol>`` and ``<li>``.

* ``<a href="...">`` makes a link if the URL is an ``http``,
  ``https`` or ``mailto`` URL or a relative one.  Its other
  attributes are dropped, and links with other URLs are shown as
  their text only.

* ``http://`` and ``https://`` URLs become links, and so does
  ``[URL text]`` (for ``http``, ``https`` and ``mailto`` URLs).

* ``*text*`` is shown in bold and ``_text_`` in italics.

* Any other tag is shown as text, as typed, and so are character
  references such as ``&amp;``.

Images can't be included: ``[URL text]`` with the URL of an image
makes a link to it, and images in comments stored by older versions
are shown as links.


Dealing with comment spam
=========================

You'll probably have comment spam.  There are a bunch of core plugins
that will help you reduce the comment spam that come with Pyblosxom as
well as ones that don't.

Best to check the core plugins first.


Compacting comments
===================

This plugin always writes each comment to its own file, but as an
optimization, it supports files that contain multiple comments.  You
can use ``compact_comments.sh`` to compact comments into a single file
per entry.

.. only:: text

   compact_comments.sh is located in docs/_static/plugins/comments/


You can find ``compact_comments.sh`` `here
<../_static/plugins/comments/>`_.


Implementing comment preview
============================

.. Note::

   Comment preview is implemented by default---all the bits listed
   below are in the comment-form and comment-preview templates.

   This documentation is here in case you had an older version of the
   comments plugin or you want to know what to remove to remove
   comment preview.


If you would like comment previews, you need to do 2 things.

1. Add a preview button to the ``comment-form`` template like this::

      <input name="preview" type="submit" value="Preview" />

   You may change the contents of the value attribute, but the name of
   the input must be "preview".  I put it next to the "Submit" button.

2. Still in your ``comment-form.html`` template, you need to use the
   comment values to fill in the values of your input fields like so::

      <input name="author" type="text" value="$(cmt_author)">
      <input name="email" type="text" value="$(cmt_email)">
      <input name="url" type="text" value="$(cmt_link)">
      <textarea name="body">$(cmt_description)</textarea>

   If there is no preview available, these variables will be stripped
   from the text and cause no problem.

3. Create a ``comment-preview`` template.  This can be a copy of your
   ``comment`` template if you like with some additional text along the
   lines of **"This is a preview!"**

   All of the available variables from the ``comment`` template are
   available in the ``comment-preview`` template.

.. only:: text

   You can find the comment-story file in the docs at
   http://pyblosxom.github.com/ or in the tarball under
   docs/_static/plugins/comments/.


comment-preview
---------------

Link to file: `comment-preview <../_static/plugins/comments/comment-preview>`_

.. literalinclude:: ../_static/plugins/comments/comment-preview
   :language: html


AJAX support
============

Comment previewing and posting can optionally use AJAX, as opposed to
full HTTP POST requests. This avoids a full-size roundtrip and
re-render, so commenting feels faster and more lightweight.

AJAX commenting degrades gracefully in older browsers.  If JavaScript
is disabled or not supported in the user's browser, or if it doesn't
support XmlHttpRequest, comment posting and preview will use normal
HTTP POST.  This will also happen if comment plugins that use
alternative protocols are detected, like ``comments_openid.py``.

To add AJAX support, you need to make the following modifications to your
``comment-form`` template:

1. The comment-anchor tag must be the first thing in the
   ``comment-form`` template::

      <p id="comment-anchor" />

2. Change the ``<form...>`` tag to something like this::

      <form method="post" action="$(base_url)/$(file_path)#comment-anchor"
         name="comments_form" id="comments_form" onsubmit="return false;">

   .. Note::

      If you run pyblosxom inside cgiwrap, you'll probably need to
      remove ``#comment-anchor`` from the URL in the action attribute.
      They're incompatible.

      Your host may even be using cgiwrap without your knowledge. If
      AJAX comment previewing and posting don't work, try removing
      ``#comment-anchor``.

3. Add ``onclick`` handlers to the button input tags::

      <input value="Preview" name="preview" type="button" id="preview"
          onclick="send_comment('preview');" />
      <input value="Submit" name="submit" type="button" id="post"
          onclick="send_comment('post');" />

4. Copy ``comments.js`` file to a location on your server that's
   servable by your web server.

   You can find this file `here <../_static/plugins/comments/>`_.

   .. only:: text

      You can find comments.js in docs/_static/plugins/comments/.

5. Include this script tag somewhere after the ``</form>`` closing tag::

      <script type="text/javascript" src="/comments.js"></script>

   Set the url for ``comments.js`` to the url for where
   ``comments.js`` is located on your server from step 4.

   .. Note::

      Note the separate closing ``</script>`` tag!  It's for IE;
      without it, IE won't actually run the code in ``comments.js``.


nofollow support
================

This implements Google's nofollow support for links in the body of the
comment and in ``$cmt_optionally_linked_author`` (see
``comment_nofollow``).  If you display ``$cmt_link`` in your own link
in your HTML template then you must add the ``rel="nofollow"``
attribute to your template as well


Note to developers who are writing plugins that create comments
===============================================================

Each entry has to have the following properties in order to work with
comments:

1. ``absolute_path`` - the category of the entry.

   Example: "dev/pyblosxom" or ""

2. ``fn`` - the filename of the entry without the file extension and without
   the directory.

   Example: "staticrendering"

3. ``file_path`` - the absolute_path plus the fn.

   Example: "dev/pyblosxom/staticrendering"

Comments written with ``write_comment()`` may have other fields, but
their names must be XML names (and not ``item``); fields with other
names are not stored.  ``pubDate`` must be the time of the comment as
a number of seconds, like ``str(time.time())``.  When comments are
shown, ``description`` is read as HTML and cleaned up, ``title`` and
``author`` are read as HTML and shown as text, and other fields are
shown as text.

Also, if you don't want comments for an entry, add::

   #nocomments 1

to the entry or set ``nocomments`` to ``1`` in the properties of the
entry.

"""

__author__ = "Ted Leung, et al"
__email__ = "pyblosxom-devel at sourceforge dot net"
__version__ = "2011-12-17"
__url__ = "http://pyblosxom.github.com/"
__description__ = "Adds comments to a blog entry."
__category__ = "comments"
__license__ = "MIT"
__registrytags__ = "1.4, 1.5, core"


import glob
import html
import re
import time
import pickle
import os
import sys
import subprocess
import traceback
import urllib

from email.mime.text import MIMEText
from html.parser import HTMLParser
from xml.sax.saxutils import escape
from Pyblosxom import tools
from Pyblosxom.renderers import blosxom
from Pyblosxom.tools import pwrap, pwrap_error

LATEST_PICKLE_FILE = 'LATEST.cmt'


# ---------------------------------------------------------------------
# Making comment values safe for HTML
#
# Every value that ends up in a $cmt_* template variable goes through
# template_vars(), both for comments read from disk and for comments
# built from the form (previews, rejected comments, AJAX responses).
# So what was stored by older versions of this plugin, or by other
# plugins, is made safe when it is rendered, not only when a comment
# is posted.
# ---------------------------------------------------------------------

# URL schemes that links in comments may use.
SAFE_URL_SCHEMES = ('http', 'https', 'mailto')

# Tags that commenters may use in the body of a comment.  None of them
# may have attributes, except <a>, which must have an href with a safe
# URL.
ALLOWED_TAGS = frozenset([
    'a', 'abbr', 'acronym', 'b', 'big', 'blockquote', 'br', 'cite',
    'code', 'dfn', 'em', 'i', 'kbd', 'li', 'ol', 'p', 'pre', 'small',
    'strong', 'sub', 'sup', 'tt', 'ul', 'var'])

# Whitespace after these tags is dropped when a comment is posted, so
# that lists don't get line breaks between their items.
_STRIP_SPACE_AFTER = frozenset(['ul', '/ul', 'ol', '/ol', '/li'])

# The form fields that are stored with a comment, and the names they
# are stored under.  title, author and body are required.
FORM_FIELDS = {'title': 'title',
               'author': 'author',
               'body': 'description',
               'url': 'link',
               'email': 'email',
               'openid_url': 'openid_url'}

# Names that only this plugin sets: other form fields are never stored
# or made available under these names.
RESERVED_NAMES = frozenset(list(FORM_FIELDS) + list(FORM_FIELDS.values()) + [
    'pubDate', 'w3cdate', 'date', 'time', 'source', 'ipaddress', 'type',
    'item', 'items', 'optionally_linked_author', 'error'])

# Field names that may be stored in a comment file: XML names, without
# the ones XML reserves and without "item", which delimits comments.
_FIELD_NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_.\-]{0,63}\Z')

# Form fields that are copied into the comment dict for the
# comment_reject callbacks (check_nonhuman, for example, looks for one).
_EXTRA_FIELD_NAME_RE = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')

# Characters that are not allowed in XML 1.0 documents.
_XML_INVALID_RE = re.compile(
    '[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')

# Characters that browsers strip from either end of a URL, and the
# ones they remove anywhere in it.
_URL_STRIP = ''.join(chr(i) for i in range(0x21))
_URL_REMOVE_RE = re.compile('[\t\n\r]')
_URL_CONTROL_RE = re.compile('[\x00-\x1f\x7f]')
_URL_SCHEME_RE = re.compile(r'([A-Za-z][A-Za-z0-9+.\-]*):')
_HOST_PORT_RE = re.compile(r'[A-Za-z0-9.\-]+:[0-9]+(?:[/?#]|\Z)')


# What write_comment() accepts as the timestamp of a comment; it ends
# up in the file name.
_PUBDATE_RE = re.compile(r'[0-9]{1,15}(?:\.[0-9]{1,9})?\Z')


def _is_inside(directory, path):
    """Returns whether ``path`` is ``directory`` or below it, comparing
    normalized absolute paths (symbolic links are not resolved).
    """
    directory = os.path.normpath(os.path.abspath(directory))
    path = os.path.normpath(os.path.abspath(path))
    return path == directory or path.startswith(directory.rstrip(os.sep)
                                                + os.sep)


def is_valid_field_name(name):
    """Returns whether ``name`` can be stored as a field of a comment
    file.
    """
    return (isinstance(name, str)
            and bool(_FIELD_NAME_RE.match(name))
            and not name.lower().startswith('xml')
            and name not in ('item', 'items'))


def safe_url(url, allow_relative=False):
    """Returns ``url`` if a link to it can't run script, otherwise ''.

    Absolute URLs must use one of ``SAFE_URL_SCHEMES``.  Relative URLs
    (including scheme-relative ones like ``//example.com/``) are only
    accepted if ``allow_relative`` is true.

    The URL is taken as it is: it must not contain character
    references.  Leading and trailing whitespace and control
    characters are dropped and tabs and line breaks are removed, like
    browsers do; any other control character makes the URL unsafe.

    The result is not escaped.
    """
    if not isinstance(url, str):
        return ''
    url = _URL_REMOVE_RE.sub('', url.strip(_URL_STRIP))
    if not url or _URL_CONTROL_RE.search(url):
        return ''
    match = _URL_SCHEME_RE.match(url)
    if match:
        if match.group(1).lower() in SAFE_URL_SCHEMES:
            return url
        return ''
    if not allow_relative:
        return ''
    # without a valid scheme, a colon before the first /, ? or # would
    # be odd; don't guess what a browser makes of it.
    if ':' in re.split(r'[/?#]', url, maxsplit=1)[0]:
        return ''
    return url


def massage_link(linkstring):
    """Turns what a commenter typed into the URL field into a safe
    absolute URL, or '' if that isn't possible.

    Prepends ``http://`` if there is no scheme.  Only the schemes in
    ``SAFE_URL_SCHEMES`` are accepted.
    """
    if not isinstance(linkstring, str):
        return ''
    for c in "<>'\"":
        linkstring = linkstring.replace(c, '')
    linkstring = _URL_REMOVE_RE.sub('', linkstring.strip(_URL_STRIP))
    if not linkstring:
        return ''
    if linkstring.startswith('//'):
        linkstring = 'http:' + linkstring
    elif (not _URL_SCHEME_RE.match(linkstring)
          or _HOST_PORT_RE.match(linkstring)):
        linkstring = 'http://' + linkstring
    return safe_url(linkstring)


def escape_attr(s):
    """Escapes ``s`` for HTML text and for quoted attribute values."""
    return html.escape(s, quote=True)


def _anchor(url, text_html, nofollow):
    """Returns an <a> element.  ``url`` must be a safe, unescaped URL;
    ``text_html`` must be safe HTML.
    """
    rel = 'rel="nofollow" ' if nofollow else ''
    return '<a %shref="%s">%s</a>' % (rel, escape_attr(url), text_html)


class _TextExtractor(HTMLParser):
    """Collects the text of an HTML fragment, without any markup."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(fragment):
    """Returns the text of the HTML ``fragment``, with character
    references decoded and all markup dropped.
    """
    if not fragment:
        return ''
    parser = _TextExtractor()
    parser.feed(fragment)
    parser.close()
    return ''.join(parser.parts)


def _collapse_space(text):
    return ' '.join(text.split())


# The wiki-like syntax in comment bodies: [url text] and plain URLs
# become links.
_LINK_RE = re.compile(
    r'\[(?P<burl>[A-Za-z][A-Za-z0-9+.\-]*:[^\s\]]+)[ \t]+(?P<btext>[^\]\n]*)\]'
    r'|(?<![^\s.:;?\-\]<(])'
    r'(?P<url>https?://[-\w;/?:@&=+$.!~*\'()%,#]+[\w/])'
    r'(?=$|[\s.:;?\-\[\]>)])')
# *strong* and _emphasis_
_EMPHASIS_RE = re.compile(r'\*(?P<b>\w[^\n]*?)\*|\b_(?P<em>\w[^\n]*?)_\b')


class _CommentCleaner(HTMLParser):
    """Turns a comment body into safe HTML.

    The input is parsed and only the tags in ``ALLOWED_TAGS`` are
    written out again, without attributes, except for the href of <a>,
    which must be a safe URL.  Text is always escaped.

    There are two modes:

    * ``posting``: the input is what a commenter typed.  Character
      references are shown as typed (``&amp;`` stays ``&amp;``),
      tags that aren't allowed are shown as text, line breaks become
      <br />, and the wiki-like syntax is turned into links and
      emphasis.  <p> and <br> become line breaks.

    * otherwise the input is HTML stored by this plugin (by this or an
      older version, or by another plugin).  Tags that aren't allowed
      are dropped, but their text is kept; images become links.

    The output of either mode comes out of the second mode unchanged,
    so stored comments can be cleaned again every time they are
    rendered.
    """

    def __init__(self, posting, nofollow):
        super().__init__(convert_charrefs=True)
        self.posting = posting
        self.nofollow = nofollow
        # ('text', text, inside_a) or ('html', markup, tag)
        self.items = []
        # open tags: (tag, written)
        self.stack = []

    # -- collecting -------------------------------------------------

    def _in_anchor(self):
        return any(tag == 'a' and written for tag, written in self.stack)

    def _text(self, text):
        if text:
            self.items.append(('text', text, self._in_anchor()))

    def _html(self, markup, tag):
        self.items.append(('html', markup, tag))

    def _close_to(self, tag):
        while self.stack:
            open_tag, written = self.stack.pop()
            if written:
                self._html('</%s>' % open_tag, '/' + open_tag)
            if open_tag == tag:
                return

    def handle_starttag(self, tag, attrs):
        if tag in ('br', 'p') and self.posting:
            self._text('\n' if tag == 'br' else '\n\n')
            return
        if tag == 'br':
            self._html('<br />', 'br')
            return
        if tag == 'img' and not self.posting:
            # older versions made images out of [url.png alt]; show
            # them as links to the image
            src = safe_url(dict(attrs).get('src') or '')
            if src:
                alt = dict(attrs).get('alt') or src
                if self._in_anchor():
                    self._text(alt)
                else:
                    self._html(_anchor(src, escape_attr(alt), self.nofollow),
                               'img')
            return
        if tag not in ALLOWED_TAGS:
            if self.posting:
                self._text(self.get_starttag_text())
            return
        if tag == 'a':
            if self._in_anchor():
                self._close_to('a')
            href = None
            for name, value in attrs:
                if name == 'href':
                    href = value
                    break
            url = safe_url(href or '', allow_relative=True)
            if not url:
                # keep the text, drop the link
                self.stack.append(('a', False))
                return
            rel = 'rel="nofollow" ' if self.nofollow else ''
            self._html('<a %shref="%s">' % (rel, escape_attr(url)), 'a')
            self.stack.append(('a', True))
            return
        self._html('<%s>' % tag, tag)
        self.stack.append((tag, True))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in ALLOWED_TAGS and tag not in ('br', 'p'):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in ('br', 'p') and self.posting:
            self._text('\n' if tag == 'br' else '\n\n')
            return
        if tag == 'br':
            self._html('<br />', 'br')
            return
        if tag in ALLOWED_TAGS and any(t == tag for t, _ in self.stack):
            self._close_to(tag)
            return
        if self.posting:
            self._text('</%s>' % tag)

    def handle_data(self, data):
        self._text(data)

    def _as_text(self, text):
        if self.posting:
            self._text(text)

    def handle_comment(self, data):
        self._as_text('<!--%s-->' % data)

    def handle_decl(self, decl):
        self._as_text('<!%s>' % decl)

    def handle_pi(self, data):
        self._as_text('<?%s>' % data)

    def unknown_decl(self, data):
        self._as_text('<![%s]>' % data)

    # -- writing ----------------------------------------------------

    def _format_plain(self, text):
        out = html.escape(text, quote=False)
        if self.posting:
            out = out.replace('\n', '<br />\n')
            out = re.sub('  +', '&#160; ', out)
        return out

    def _format_emphasis(self, text):
        out = []
        pos = 0
        for match in _EMPHASIS_RE.finditer(text):
            out.append(self._format_plain(text[pos:match.start()]))
            if match.group('b') is not None:
                out.append('<b>%s</b>' % self._format_plain(match.group('b')))
            else:
                out.append('<em>%s</em>'
                           % self._format_plain(match.group('em')))
            pos = match.end()
        out.append(self._format_plain(text[pos:]))
        return ''.join(out)

    def _format_wiki(self, text):
        out = []
        pos = 0
        for match in _LINK_RE.finditer(text):
            if match.group('burl') is not None:
                url = safe_url(match.group('burl'))
                link_text = match.group('btext').strip() or url
            else:
                url = safe_url(match.group('url'))
                link_text = url
            if not url:
                continue
            out.append(self._format_emphasis(text[pos:match.start()]))
            out.append(_anchor(url, self._format_plain(link_text),
                               self.nofollow))
            pos = match.end()
        out.append(self._format_emphasis(text[pos:]))
        return ''.join(out)

    def result(self):
        if self.posting:
            # let the parser handle all it can, then show what's left
            # (like an unfinished tag at the end) as text instead of
            # dropping it
            self.goahead(0)
            rest, self.rawdata = self.rawdata, ''
            self._text(html.unescape(rest))
        self.close()
        self._close_to(None)

        # merge neighbouring text
        items = []
        for item in self.items:
            if item[0] == 'text' and items and items[-1][0] == 'text':
                items[-1] = ('text', items[-1][1] + item[1], item[2])
            else:
                items.append(item)

        if self.posting:
            # drop leading and trailing whitespace, and whitespace
            # after list tags
            # the text item that only has closing tags after it, if
            # there is one
            last = None
            for i in range(len(items) - 1, -1, -1):
                if items[i][0] == 'text':
                    last = i
                    break
                if not items[i][2].startswith('/'):
                    break
            prev_tag = None
            for i, item in enumerate(items):
                if item[0] == 'text':
                    text = item[1]
                    if prev_tag is None or prev_tag in _STRIP_SPACE_AFTER:
                        text = text.lstrip()
                    if i == last:
                        text = text.rstrip()
                    items[i] = ('text', text, item[2])
                else:
                    prev_tag = item[2]

        out = []
        for item in items:
            if item[0] == 'html':
                out.append(item[1])
            elif self.posting and not item[2]:
                out.append(self._format_wiki(item[1]))
            else:
                out.append(self._format_plain(item[1]))
        return ''.join(out)


def clean_html(fragment, nofollow=False):
    """Returns the comment HTML ``fragment`` as safe HTML.

    ``fragment`` is HTML stored by this plugin.  See
    ``_CommentCleaner``.
    """
    if not fragment:
        return ''
    cleaner = _CommentCleaner(posting=False, nofollow=nofollow)
    cleaner.feed(fragment)
    return cleaner.result()


def sanitize(body, nofollow=False):
    """Turns the body of a comment, as typed by the commenter, into
    safe HTML.  See the module documentation for the markup that
    commenters can use.
    """
    if not body:
        return ''
    body = body.replace('\r\n', '\n').replace('\r', '\n')
    cleaner = _CommentCleaner(posting=True, nofollow=nofollow)
    # character references are shown as typed
    cleaner.feed(body.replace('&', '&amp;'))
    return cleaner.result()


def _is_nofollow(config):
    return config.get('comment_nofollow') in (1, True)


def template_vars(comment, config):
    """Returns the template variables (``cmt_*``) for a comment.

    ``comment`` maps field names to the values as they are stored in
    a comment file (or would be).  Every returned value is safe to put
    into HTML text and into quoted attribute values; ``cmt_link`` and
    ``cmt_openid_url`` are safe absolute URLs, escaped.
    """
    nofollow = _is_nofollow(config)
    c = {}
    for name, value in comment.items():
        if not is_valid_field_name(name):
            continue
        if not isinstance(value, str):
            value = str(value)
        if name == 'description':
            c['cmt_description'] = clean_html(value, nofollow)
        elif name in ('title', 'author'):
            # stored as HTML by this plugin
            c['cmt_' + name] = escape_attr(
                _collapse_space(html_to_text(value)))
        elif name in ('link', 'openid_url'):
            c['cmt_' + name] = escape_attr(safe_url(value))
        elif name in ('pubDate', 'time', 'w3cdate', 'date',
                      'optionally_linked_author', 'item', 'items'):
            continue
        else:
            # everything else is stored as plain text
            c['cmt_' + name] = escape_attr(value)

    for name in ('title', 'author', 'description', 'link', 'source'):
        c.setdefault('cmt_' + name, '')

    cmt_time = float(comment['pubDate'])
    c['cmt_time'] = cmt_time
    c['cmt_pubDate'] = time.ctime(cmt_time)
    c['cmt_w3cdate'] = time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                     time.gmtime(cmt_time))
    c['cmt_date'] = time.strftime('%a %d %b %Y', time.gmtime(cmt_time))

    link = safe_url(comment.get('link', ''))
    if link:
        c['cmt_optionally_linked_author'] = _anchor(link, c['cmt_author'],
                                                    nofollow)
    else:
        c['cmt_optionally_linked_author'] = c['cmt_author']
    return c


def _form_value(form, name, encoding='utf-8'):
    """Returns the value of the first form field ``name`` as a string,
    or None if there's no such field.
    """
    if name not in form:
        return None
    value = form.getfirst(name, '') if hasattr(form, 'getfirst') \
        else form[name].value
    if isinstance(value, bytes):
        value = value.decode(encoding, 'replace')
    if not isinstance(value, str):
        value = str(value)
    return value


def comment_from_form(form, config, encoding='utf-8'):
    """Builds a comment from the form fields in ``FORM_FIELDS``, as it
    is stored in a comment file: title and author as escaped text, the
    body as safe HTML, URLs checked with ``massage_link()`` and e-mail
    as text.

    Raises ``KeyError`` if title, author or body is missing.
    """
    values = {}
    for field in FORM_FIELDS:
        values[field] = _form_value(form, field, encoding)
    for field in ('title', 'author', 'body'):
        if values[field] is None:
            raise KeyError(field)
    values = dict((k, v or '') for k, v in values.items())

    cdict = {'title': html.escape(_collapse_space(values['title']),
                                  quote=False),
             'author': html.escape(_collapse_space(values['author']),
                                   quote=False),
             'link': massage_link(values['url']),
             'description': sanitize(values['body'], _is_nofollow(config))}
    if values['email']:
        cdict['email'] = _collapse_space(values['email'])
    if values['openid_url']:
        cdict['openid_url'] = massage_link(values['openid_url'])
    return cdict


def cb_start(args):
    request = args["request"]
    config = request.get_configuration()

    if not 'comment_dir' in config:
        config['comment_dir'] = os.path.join(config['datadir'],'comments')
    if not 'comment_ext' in config:
        config['comment_ext'] = 'cmt'
    if not 'comment_draft_ext' in config:
        config['comment_draft_ext'] = config['comment_ext']
    if not 'comment_nofollow' in config:
        config['comment_nofollow'] = 0


def verify_installation(request):
    config = request.get_configuration()

    retval = True

    if 'comment_dir' in config and not os.path.isdir(config['comment_dir']):
        pwrap_error(
            'The "comment_dir" property in the config file must refer '
            'to a directory')
        retval = False

    smtp_keys_defined = []
    smtp_keys=[
        'comment_smtp_server',
        'comment_smtp_from',
        'comment_smtp_to']
    for k in smtp_keys:
        if k in config:
            smtp_keys_defined.append(k)

    if smtp_keys_defined:
        for i in smtp_keys:
            if i not in smtp_keys_defined:
                pwrap_error("Missing comment SMTP property: '%s'" % i)
                retval = False

    optional_keys = [
        'comment_dir',
        'comment_ext',
        'comment_draft_ext',
        'comment_nofollow',
        'comment_disable_after_x_days']
    for i in optional_keys:
        if not i in config:
            pwrap("missing optional property: '%s'" % i)

    if 'comment_disable_after_x_days' in config:
        if ((not isinstance(config['comment_disable_after_x_days'], int) or
             config['comment_disable_after_x_days'] <= 0)):
            pwrap("comment_disable_after_x_days has a non-positive "
                  "integer value.")

    return retval


def createhtmlmail(html, headers):
    """
    Create a mime-message that will render HTML in popular
    MUAs, text in better ones

    Based on: http://aspn.activestate.com/ASPN/Cookbook/Python/Recipe/67083
    """
    import MimeWriter
    import mimetools
    import io

    out = io.StringIO() # output buffer for our message
    htmlin = io.StringIO(html)

    text = re.sub('<.*?>', '', html)
    txtin = io.StringIO(text)

    # FIXME MimeWriter is deprecated as of Python 2.6
    writer = MimeWriter.MimeWriter(out)
    for header,value in headers:
        writer.addheader(header, value)
    writer.addheader("MIME-Version", "1.0")
    writer.startmultipartbody("alternative")
    writer.flushheaders()

    subpart = writer.nextpart()
    subpart.addheader("Content-Transfer-Encoding", "quoted-printable")
    pout = subpart.startbody("text/plain", [("charset", 'us-ascii')])
    mimetools.encode(txtin, pout, 'quoted-printable')
    txtin.close()

    subpart = writer.nextpart()
    subpart.addheader("Content-Transfer-Encoding", "quoted-printable")
    pout = subpart.startbody("text/html", [("charset", 'us-ascii')])
    mimetools.encode(htmlin, pout, 'quoted-printable')
    htmlin.close()

    writer.lastpart()
    msg = out.getvalue()
    out.close()

    return msg


def read_comments(entry, config):
    """
    @param: a file entry
    @type: dict

    @returns: a list of comment dicts
    """
    filelist = glob.glob(cmt_expr(entry, config))
    comments = []
    for f in filelist:
        comments += read_file(f, config)
    comments.sort(key=lambda cmt: cmt['cmt_time'])
    return comments


def cmt_expr(entry, config):
    """
    Return a string containing the regular expression for comment entries

    @param: a file entry
    @type: dict
    @returns: a string with the directory path for the comment

    @param: configuratioin dictionary
    @type: dict

    @returns: a string containing the regular expression for comment entries
    """
    cmt_dir = os.path.join(config['comment_dir'], entry['absolute_path'])
    cmt_expr = os.path.join(cmt_dir, entry['fn'] + '-*.' + config['comment_ext'])
    return cmt_expr


def read_file(filename, config):
    """
    Read comment(s) from filename

    @param filename: filename containing comment(s)
    @type filename: string

    @param config: the pyblosxom configuration settings
    @type config: dictionary

    @returns: a list of comment dicts
    """
    from xml.sax import make_parser
    from xml.sax.handler import feature_namespaces, ContentHandler

    class cmt_handler(ContentHandler):
        """Collects the fields of each <item>: the text of its child
        elements.  Elements nested deeper only add their text.
        """
        def __init__(self, cmts):
            self.cmts = cmts
            self.cur_cmt = None
            self.field = None
            self.depth = 0
            self._data = []

        def startElement(self, name, atts):
            if self.cur_cmt is None:
                if name == 'item':
                    self.cur_cmt = {}
                    self.depth = 0
                return
            self.depth += 1
            if self.depth == 1:
                self.field = name
                self._data = []

        def endElement(self, name):
            if self.cur_cmt is None:
                return
            if self.depth == 0:
                self.cmts.append(self.cur_cmt)
                self.cur_cmt = None
                return
            if self.depth == 1:
                self.cur_cmt[self.field] = ''.join(self._data)
                self.field = None
            self.depth -= 1

        def characters(self, content):
            if self.field is not None:
                self._data.append(content)

    stored = []

    try:
        parser = make_parser()
        parser.setFeature(feature_namespaces, 0)
        handler = cmt_handler(stored)
        parser.setContentHandler(handler)
        parser.parse(filename)

    # FIXME - bare except here--bad!
    except:
        logger = tools.get_logger()
        logger.error("bad comment file: %s\nerror was: %s" %
                     (filename, traceback.format_exception(*sys.exc_info())))
        return []

    cmts = []
    for fields in stored:
        try:
            cmts.append(template_vars(fields, config))
        except (KeyError, ValueError, OverflowError, OSError):
            tools.get_logger().error(
                "bad comment in %s: no valid pubDate" % filename)

    return cmts


def write_comment(request, config, data, comment, encoding):
    """
    Write a comment

    @param config: dict containing pyblosxom config info
    @type  config: dict

    @param data: dict containing entry info
    @type  data: dict

    @param comment: dict containing comment info
    @type  comment: dict

    @return: The success or failure of creating the comment.
    @rtype: string
    """
    entry_list = data.get("entry_list", [])
    if not entry_list:
        return "No such entry exists."

    entry = data['entry_list'][0]
    logger = tools.get_logger()

    # the timestamp is part of the file name: only accept a plain number
    pub_date = comment.get('pubDate')
    if not isinstance(pub_date, str) or not _PUBDATE_RE.match(pub_date):
        logger.error("not storing comment with invalid pubDate %r"
                     % (pub_date,))
        return "Internal error: Your comment could not be saved."

    comment_dir = config['comment_dir']
    cdir = os.path.normpath(os.path.join(comment_dir, entry['absolute_path']))
    cfn = os.path.join(cdir, "%s-%s.%s" % (entry['fn'], pub_date,
                                           config['comment_draft_ext']))
    if not _is_inside(comment_dir, cfn):
        logger.error("not storing comment outside of comment_dir: %r"
                     % (cfn,))
        return "Internal error: Your comment could not be saved."

    if not os.path.isdir(cdir):
        os.makedirs(cdir)

    def make_xml_field(name, value):
        if value is None:
            value = ""
        elif not isinstance(value, str):
            value = str(value)
        value = _XML_INVALID_RE.sub("", value)
        return "<%s>%s</%s>\n" % (name, html.escape(value), name)

    filedata = '<?xml version="1.0" encoding="%s"?>\n' % encoding
    filedata += "<item>\n"
    for key in comment:
        if not is_valid_field_name(key):
            tools.get_logger().error(
                "not storing comment field with invalid name %r" % (key,))
            continue
        filedata += make_xml_field(key, comment[key])
    filedata += "</item>\n"

    try:
        # characters the encoding can't represent are written as
        # character references, which the XML parser reads back
        with open(cfn, "w", encoding=encoding,
                  errors="xmlcharrefreplace") as cfile:
            cfile.write(filedata)
    except (OSError, LookupError):
        logger = tools.get_logger()
        logger.error("couldn't write comment file '%s'" % cfn)
        return "Internal error: Your comment could not be saved."

    # write latest pickle
    latest = None
    latest_filename = os.path.join(config['comment_dir'], LATEST_PICKLE_FILE)
    try:
        latest = open(latest_filename, "wb")
    except IOError:
        logger = tools.get_logger()
        logger.error("couldn't open latest comment pickle for writing")
        return "Couldn't open latest comment pickle for writing."
    else:
        mod_time = float(comment['pubDate'])

    try:
        pickle.dump(mod_time, latest)
        latest.close()
    except IOError:
        if latest:
            latest.close()

        logger = tools.get_logger()
        logger.error("comment may not have been saved to pickle file.")
        return "Internal error: Your comment may not have been saved."

    if ((('comment_mta_cmd' in config
          or 'comment_smtp_server' in config)
         and 'comment_smtp_to' in config)):
        # FIXME - removed grabbing send_email's return error message
        # so there's no way to know if email is getting sent or not.
        send_email(config, entry, comment, cdir, cfn)

    # figure out if the comment was submitted as a draft
    if config["comment_ext"] != config["comment_draft_ext"]:
        return "Comment was submitted for approval.  Thanks!"

    return "Comment submitted.  Thanks!"


def send_email(config, entry, comment, comment_dir, comment_filename):
    """Send an email to the blog owner on a new comment

    @param config: configuration as parsed by Pyblosxom
    @type config: dictionary

    @param entry: a file entry
    @type config: dictionary

    @param comment: comment as generated by read_comments
    @type comment: dictionary

    @param comment_dir: the comment directory
    @type comment_dir: string

    @param comment_filename: file name of current comment
    @type comment_filename: string
    """
    import smtplib
    # import the formatdate function which is in a different
    # place in Python 2.3 and up.
    try:
        from email.utils import formatdate
    except ImportError:
        from rfc822 import formatdate
    from socket import gethostbyaddr

    # the author is stored as escaped text
    author = escape_smtp_commands(clean_author(
        html_to_text(comment.get('author', ''))))
    description = escape_smtp_commands(comment.get('description', ''))
    ipaddress = escape_smtp_commands(comment.get('ipaddress', '?'))

    if 'comment_smtp_from' in config:
        email = config['comment_smtp_from']
    else:
        email = escape_smtp_commands(clean_author(comment.get('email', '')))

    try:
        curl = "%s/%s" % (config['base_url'],
                          tools.urlencode_text(entry['file_path']))
        comment_dir = os.path.join(config['comment_dir'], entry['absolute_path'])

        # create the message
        message = []
        message.append("Name: %s" % author)
        if 'email' in comment:
            message.append("Email: %s" % comment['email'])
        if 'link' in comment:
            message.append("URL: %s" % comment['link'])
        try:
            host_name = gethostbyaddr(ipaddress)[0]
            message.append("Hostname: %s (%s)" % (host_name, ipaddress))
        # FIXME - bare except here--bad!
        except:
            message.append("IP: %s" % ipaddress)
        message.append("Entry URL: %s" % curl)
        message.append("Comment location: %s" % comment_filename)
        message.append("\n\n%s" % description)

        if 'comment_mta_cmd' in config:
            # set the message headers
            message.insert(0, "")
            message.insert(0, "Subject: comment on %s" % curl)
            message.insert(0, "Date: %s" % formatdate(float(comment['pubDate'])))
            message.insert(0, "To: %s" % config["comment_smtp_to"])
            message.insert(0, "From: %s" % email)

            body = '\n'.join(message).encode('utf-8')

            argv = [config['comment_mta_cmd'],
                    '-s',
                    '"comment on %s"' % curl,
                    config['comment_smtp_to']]

            process = subprocess.Popen(
                argv, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            process.stdin.write(body)
            process.stdin.close()
            process.wait()
            stdout = process.stdout.read()
            stderr = process.stderr.read()
            tools.get_logger().debug('Ran MTA command: ' + ' '.join(argv))
            tools.get_logger().debug('Received stdout: ' + stdout)
            tools.get_logger().debug('Received stderr: ' + stderr)
            # the except clause below will catch this
            assert stderr == '', stderr

        else:
            assert 'comment_smtp_server' in config
            server = smtplib.SMTP(config['comment_smtp_server'])
            mimemsg = MIMEText("\n".join(message).encode("utf-8"), 'plain', 'utf-8')

            # set the message headers
            mimemsg["From"] = email
            mimemsg["To"] = config["comment_smtp_to"]
            mimemsg["Date"] = formatdate(float(comment["pubDate"]))
            mimemsg["Subject"] = ("comment on %s" % curl)

            # send the message via smtp
            server.sendmail(from_addr=email,
                            to_addrs=config['comment_smtp_to'],
                            msg=mimemsg.as_string())
            server.quit()

    except Exception as e:
        tools.get_logger().error("error sending email: %s" %
                                traceback.format_exception(*sys.exc_info()))


def check_comments_disabled(config, entry):
    disabled_after_x_days = config.get("comment_disable_after_x_days", 0)
    if not isinstance(disabled_after_x_days, int):
        # FIXME - log an error?
        return False

    if disabled_after_x_days <= 0:
        # FIXME - log an error?
        return False

    if 'mtime' not in entry:
        return False

    entry_age = (time.time() - entry['mtime']) / (60 * 60 * 24)
    if entry_age > disabled_after_x_days:
        return True
    return False


def clean_author(s):
    """
    Guard against blasterattacko style attacks that embedd SMTP commands in
    author field.

    If author field is more than one line, reduce to one line

    @param the string to be checked
    @type string

    @returns the sanitized string
    """
    lines = s.splitlines()
    return lines[0] if lines else ''


def escape_smtp_commands(s):
    """
    Guard against blasterattacko style attacks that embed SMTP commands by
    using an HTML span to make the command syntactically invalid to SMTP but
    renderable by HTML

    @param the string to be checked
    @type string

    @returns the sanitized string
    """
    def repl_fn(mo):
        return '<span>'+mo.group(0)+'</span>'
    s = re.sub('([Tt]o:.*)',repl_fn,s)
    s = re.sub('([Ff]rom:.*)',repl_fn,s)
    s = re.sub('([Ss]ubject:.*)',repl_fn,s)
    return s


def dont_follow(mo):
    return '<a rel="nofollow" ' + mo.group(1) + '>'


def add_dont_follow(s, config):
    url_pat_str = '<a ([^>]+)>'
    url_pat = re.compile(url_pat_str)
    if config['comment_nofollow'] == 1:
        return url_pat.sub(dont_follow, s)
    else:
        return s


def cb_prepare(args):
    """
    Handle comment related HTTP POST's.

    @param request: pyblosxom request object
    @type request: a Pyblosxom request object
    """
    request = args["request"]
    form = request.get_http()['form']
    config = request.get_configuration()
    data = request.get_data()
    py_http = request.get_http()

    # first we check to see if we're going to print out comments
    # the default is not to show comments
    data['display_comment_default'] = False

    # check to see if they have "showcomments=yes" in the querystring
    qstr = py_http.get('QUERY_STRING', None)
    if qstr != None:
        parsed_qs = urllib.parse.parse_qs(qstr)
        if 'showcomments' in parsed_qs:
            if parsed_qs['showcomments'][0] == 'yes':
                data['display_comment_default'] = True

    # check to see if the bl_type is "file"
    if "bl_type" in data and data["bl_type"] == "file":
        data["bl_type_file"] = "yes"
        data['display_comment_default'] = True

    # second, we check to see if they're posting a comment and we
    # need to write the comment to disk.
    posting = (('ajax' in form and form['ajax'].value == 'post') or
               not "preview" in form)
    if (("title" in form and "author" in form
         and "body" in form and posting)):

        entry = data.get("entry_list", [])
        if len(entry) == 0:
            data["rejected"] = True
            data["comment_message"] = "No such entry exists."
            return
        entry = entry[0]

        if check_comments_disabled(config, entry):
            data["rejected"] = True
            data["comment_message"] = "Comments for that entry are disabled."
            return

        encoding = config.get('blog_encoding', 'utf-8')
        decode_form(form, encoding)

        cdict = comment_from_form(form, config, encoding)

        cmt_time = time.time()
        cdict.update({
            'pubDate': str(cmt_time),
            'w3cdate': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                     time.gmtime(cmt_time)),
            'date': time.strftime('%a %d %b %Y', time.gmtime(cmt_time)),
            'source': '',
            'ipaddress': py_http.get('REMOTE_ADDR', '')})

        # Other form fields are passed to the comment_reject callbacks
        # (check_nonhuman looks for one), but never under a name this
        # plugin uses.  They are only stored if they are listed in
        # comment_extra_fields.
        extra_fields = []
        for name in form.keys():
            if ((name in RESERVED_NAMES or name in cdict
                 or not _EXTRA_FIELD_NAME_RE.match(name)
                 or name.lower().startswith('xml'))):
                continue
            cdict[name] = _form_value(form, name, encoding)
            extra_fields.append(name)

        # record the comment's timestamp, so we can extract it and send it
        # back alone, without the rest of the page, if the request was ajax.
        data['cmt_time'] = cmt_time

        argdict = {"request": request, "comment": cdict}
        reject = tools.run_callback("comment_reject",
                                    argdict,
                                    donefunc=lambda x:x != 0)
        if (((isinstance(reject, tuple) or isinstance(reject, list))
             and len(reject) == 2)):
            reject_code, reject_message = reject
        else:
            reject_code, reject_message = reject, "Comment rejected."
        if reject_code == 1:
            data["comment_message"] = reject_message
            data["rejected"] = True
        else:
            stored_extras = config.get('comment_extra_fields', [])
            for name in extra_fields:
                if name not in stored_extras:
                    cdict.pop(name, None)
            data["comment_message"] = write_comment(request, config, data,
                                                    cdict, encoding)


class AjaxRenderer(blosxom.Renderer):
    """ The renderer used when responding to AJAX requests to preview
    and post comments. Renders *only* the comment and comment-preview
    divs.
    """
    def __init__(self, request, data):
        out = request.get_configuration().get('stdoutput', sys.stdout)
        blosxom.Renderer.__init__(self, request, out)
        self._ajax_type = request.get_http()['form']['ajax'].value
        self._config = request.get_configuration()
        self._data = data

    def _should_output(self, entry, template_name):
        """ Return whether we should output this template, depending on the
        type of ajax request we're responding to.
        """

        if (self._ajax_type == 'preview' and template_name == 'comment-preview') \
                or (self._ajax_type == 'post' and template_name == 'comment'):
            return True
        else:
            return False

    def render_template(self, entry, template_name, override=0):
        if self._should_output(entry, template_name):
            return blosxom.Renderer.render_template(
                self, entry, template_name, override)
        else: return ""

    def _output_flavour(self, entry, template_name):
        if self._should_output(entry, template_name):
            blosxom.Renderer._output_flavour(self, entry, template_name)


def cb_renderer(args):
    request = args['request']
    config = request.get_configuration()
    http = request.get_http()
    form = http['form']

    # intercept ajax requests with our renderer
    if 'ajax' in form and http.get('REQUEST_METHOD', '') == 'POST':
        data = '&'.join(['%s=%s' % (arg.name, arg.value) for arg in form.list])
        tools.get_logger().info('AJAX request: %s' % data)
        return AjaxRenderer(request, request.get_data())


def cb_handle(args):
    request = args['request']
    config = request.get_configuration()

    # serve /comments.js for ajax comments
    if request.get_http()['PATH_INFO'] == '/comments.js':
        response = request.get_response()
        response.add_header('Content-Type', 'text/javascript')

        # look for it in each of the plugin_dirs
        for dir in config['plugin_dirs']:
            comments_js = os.path.join(dir, 'comments.js')
            if os.path.isfile(comments_js):
                f = open(comments_js, 'r')
                response.write(f.read())
                f.close()
                return True


def decode_form(d, blog_encoding):
    """Attempt to decode the POST data with a few likely character encodings.

    If the Content-type header in the HTTP request includes a charset, try
    that first. Then, try the encoding specified in the pybloscom config file.
    if Those fail, try iso-8859-1, utf-8, and ascii.
    """
    encodings = [blog_encoding, 'iso-8859-1', 'utf-8', 'ascii']
    charset = get_content_type_charset()
    if charset:
        encodings = [charset] + encodings

    for key in list(d.keys()):
        for e in encodings:
            try:
                d[key].value = d[key].value.decode(e)
                break
            # FIXME - bare except--bad!
            except:
                continue


def get_content_type_charset():
    """Extract and return the charset part of the HTTP Content-Type
    header.

    Returns None if the Content-Type header doesn't specify a charset.
    """
    content_type = os.environ.get('CONTENT_TYPE', '')
    match = re.match('.+; charset=([^;]+)', content_type)
    if match:
        return match.group(1)
    else:
        return None


def cb_head(args):
    renderer = args['renderer']
    template = args['template']

    if 'comment-head' in renderer.flavour and len(renderer.getContent()) == 1:
        args['template'] = renderer.flavour['comment-head']

        # expand all of entry vars for expansion
        entry = args['entry']
        single_entry = entry['entry_list'][0]
        single_entry['title'] # force lazy evaluation
        entry.update(single_entry)
        args['entry'] = entry
    return template


def cb_story(args):
    """For single entry requests, when commenting is enabled and the
    flavour has a comment-story template, append its contents to the
    story template's.
    """
    renderer = args['renderer']
    entry = args['entry']
    template = args['template']
    request = args["request"]
    data = request.get_data()
    config = request.get_configuration()
    # FIXME - entry is currently broken and doesn't support "in"
    if 'absolute_path' in entry and 'nocomments' not in entry:
        entry['comments'] = read_comments(entry, config)
        entry['num_comments'] = len(entry['comments'])
        if ((len(renderer.get_content()) == 1
             and 'comment-story' in renderer.flavour
             and data['display_comment_default'])):
            template = renderer.flavour.get('comment-story', '')
            args['template'] = args['template'] + template

    return template


def build_preview_comment(form, entry, config):
    """Build a prevew comment by brute force

    @param form: cgi form object (or compatible)
    @type form: Dictionary of objects with a .value propery

    @param entry: pyblosxom entry object
    @type entry: pyblosxom entry object

    @param config: the pyblosxom configuration settings
    @type config: dictionary

    @return: the comment's template variables, a dict

    The comment goes through the same code as comments that are
    stored and read back, so the variables are just as safe.
    """
    encoding = config.get('blog_encoding', 'utf-8')
    try:
        comment = comment_from_form(form, config, encoding)
        comment['pubDate'] = str(time.time())
        c = template_vars(comment, config)
        # kept for templates written for older versions
        c['cmt_item'] = c['cmt_description']
    except KeyError as e:
        c = {'cmt_error': escape_attr('Missing value: %s' % e)}

    entry.update(c)
    return c


def cb_story_end(args):
    renderer = args['renderer']
    entry = args['entry']
    template = args['template']
    request = args["request"]
    data = request.get_data()
    form = request.get_http()['form']
    config = request.get_configuration()
    # FIXME - entry is currently broken and doesn't support "in"
    if (('absolute_path' in entry
         and len(renderer.get_content()) == 1
         and 'comment-story' in renderer.flavour
         and 'nocomments' not in entry
         and data['display_comment_default'])):
        output = []
        if entry.get('comments', []):
            comment_entry_base = dict(entry)
            del comment_entry_base['comments']
            for comment in entry['comments']:
                comment_entry = dict(comment_entry_base)
                comment_entry.update(comment)
                output.append(renderer.render_template(comment_entry, 'comment'))
        if (('preview' in form
             and 'comment-preview' in renderer.flavour)):
            com = build_preview_comment(form, entry, config)
            output.append(renderer.render_template(com, 'comment-preview'))
        elif 'rejected' in data:
            rejected = build_preview_comment(form, entry, config)
            msg = '<span class="error">%s</span>' % data["comment_message"]
            rejected['cmt_description'] = msg
            rejected['cmt_description_escaped'] = escape(msg)
            output.append(renderer.render_template(rejected, 'comment'))
        # For AJAX we need to return the comment as well
        elif 'ajax' in form and request.get_http().get('REQUEST_METHOD','') == 'POST':
            com = build_preview_comment(form, entry, config)
            output.append(renderer.render_template(com, 'comment'))
        if not check_comments_disabled(config, entry):
            output.append(renderer.render_template(entry, 'comment-form'))
        args['template'] = template + "".join(output)

    return template
