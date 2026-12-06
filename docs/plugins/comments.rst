
.. only:: text

   This document file was automatically generated.  If you want to edit
   the documentation, DON'T do it here--do it in the docstring of the
   appropriate plugin.  Plugins are located in ``Pyblosxom/plugins/``.

==============================================
 comments - Adds comments to a blog entry.... 
==============================================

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
   comments are posted.  If you want to enable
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

This plugin has related files: the flavour templates, a javascript
file and a shell script.  They are not installed with Pyblosxom; get
them from the Pyblosxom repository on GitHub:

https://github.com/daemonfreaks/pyblosxom/tree/master/docs/_static/plugins/comments

That is the development version.  For the files of a release, choose
its tag there (for example ``v2.0.0``).  The files are also in the
source tarball of a release, under ``docs/_static/plugins/comments/``.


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

   The file is in the Pyblosxom repository on GitHub and in the
   source tarball, under docs/_static/plugins/comments/ (see
   "Related files" above).


Link to file: `comment-story <../_static/plugins/comments/comment-story>`_

.. literalinclude:: ../_static/plugins/comments/comment-story
   :language: html


comment
-------

The ``comment`` template is used to format a single entry that has
comments.

Variables available::

   $cmt_title - the title of the comment
   $cmt_description - the content of the comment, as HTML
   $cmt_link - the URL the commenter gave
   $cmt_author - the author of the comment
   $cmt_optionally_linked_author - the author, wrapped in an <a href> tag
                                   to their link if one was provided
   $cmt_email - the e-mail address the commenter gave
   $cmt_pubDate - the date and time of the comment
   $cmt_w3cdate - the same in W3C format, in UTC
   $cmt_date - the date of the comment, in UTC
   $cmt_time - the time of the comment in seconds since the epoch
   $cmt_source - the source of the comment, if one is stored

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

   The file is in the Pyblosxom repository on GitHub and in the
   source tarball, under docs/_static/plugins/comments/ (see
   "Related files" above).


Link to file: `comment <../_static/plugins/comments/comment>`_

.. literalinclude:: ../_static/plugins/comments/comment
   :language: html


comment-form
------------

The ``comment-form`` comes at the end of all the comments.  It has the
comment form used to enter new comments.

.. only:: text

   The file is in the Pyblosxom repository on GitHub and in the
   source tarball, under docs/_static/plugins/comments/ (see
   "Related files" above).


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

   compact_comments.sh is in the Pyblosxom repository on GitHub and
   in the source tarball, under docs/_static/plugins/comments/ (see
   "Related files" above).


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

   The file is in the Pyblosxom repository on GitHub and in the
   source tarball, under docs/_static/plugins/comments/ (see
   "Related files" above).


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

      comments.js is in the Pyblosxom repository on GitHub and in
      the source tarball, under docs/_static/plugins/comments/ (see
      "Related files" above).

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


License
=======

Plugin is distributed under license: MIT
