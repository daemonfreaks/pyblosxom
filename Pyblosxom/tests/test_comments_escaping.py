#######################################################################
# This file is part of Pyblosxom.
#
# Copyright (C) 2026 by the Pyblosxom team.  See AUTHORS.
#
# Pyblosxom is distributed under the MIT license.  See the file
# LICENSE for distribution details.
#######################################################################

"""
Tests that the comments plugin only puts safe HTML into the comment
template variables, for comments that are posted, previewed, rejected
or returned to AJAX requests, and for comments already on disk.
"""

import os
from html.parser import HTMLParser

from Pyblosxom.tests import PluginTest
from Pyblosxom.plugins import comments


# Copies of the documented templates in docs/_static/plugins/comments/,
# reduced to the parts that use comment variables, plus the variables
# that the documented templates leave out.
COMMENT = ('<div class="blosxomComment">\n'
           '<a name="$(cmt_time)"></a>\n'
           'Posted by $(cmt_optionally_linked_author) at $(cmt_pubDate)<br />\n'
           '$(cmt_description)<br />\n'
           '</div>\n')
COMMENT_PREVIEW = '<p><b>PREVIEW</b></p>\n' + COMMENT
COMMENT_FORM = (
    '<p id="comment-anchor"><b>$(comment_message)</b></p>\n'
    '<form method="post" action="$(base_url)/$(file_path)">\n'
    '<input name="author" type="text" value="$(cmt_author)" />\n'
    '<input name="email" type="text" value="$(cmt_email)" />\n'
    '<input name="url" type="text" value="$(cmt_link)" />\n'
    '<textarea name="body">$(cmt_description)</textarea>\n'
    '</form>\n')
EXTRA = ('<span title="$(cmt_title)">$(cmt_title)</span>\n'
         '<span title="$(cmt_author)">$(cmt_author)</span>\n'
         '<a href="$(cmt_link)">$(cmt_link)</a>\n'
         '<a href="mailto:$(cmt_email)">$(cmt_email)</a>\n'
         '<span title="$(cmt_source)">$(cmt_source)</span>\n'
         '<span title="$(cmt_openid_url)">$(cmt_openid_url)</span>\n')

DANGEROUS_TAGS = {'script', 'style', 'iframe', 'object', 'embed', 'svg',
                  'math', 'img', 'image', 'video', 'audio', 'source',
                  'link', 'meta', 'base', 'frame', 'frameset', 'applet',
                  'body', 'html', 'input', 'button', 'select', 'form',
                  'details', 'marquee', 'template', 'noscript', 'xmp',
                  'plaintext', 'title'}
URL_ATTRIBUTES = {'href', 'src', 'action', 'formaction', 'xlink:href',
                  'background', 'poster', 'data'}


class _SafetyChecker(HTMLParser):
    """Collects everything in an HTML document that could run script.

    This is deliberately independent of the plugin's own code.
    """
    def __init__(self, allowed_tags):
        super().__init__(convert_charrefs=True)
        self.allowed_tags = allowed_tags
        self.problems = []

    def handle_starttag(self, tag, attrs):
        if tag in DANGEROUS_TAGS and tag not in self.allowed_tags:
            self.problems.append('tag <%s>' % tag)
        for name, value in attrs:
            if name.startswith('on'):
                self.problems.append('attribute %s on <%s>' % (name, tag))
            if name in ('style', 'srcdoc'):
                self.problems.append('attribute %s on <%s>' % (name, tag))
            if name in URL_ATTRIBUTES and value is not None:
                squashed = ''.join(c for c in value if c > ' ').lower()
                scheme = squashed.split(':', 1)[0]
                if ':' in squashed and scheme in ('javascript', 'vbscript',
                                                  'data', 'livescript'):
                    self.problems.append('%s=%r on <%s>' % (name, value, tag))

    handle_startendtag = handle_starttag


def html_problems(text, allowed_tags=('form', 'input', 'textarea')):
    checker = _SafetyChecker(set(allowed_tags))
    checker.feed(text)
    checker.close()
    return checker.problems


class CommentEscapingTest(PluginTest):
    def setUp(self):
        PluginTest.setUp(self, comments)
        self.renderer.flavour.update({'comment-story': '',
                                      'comment': COMMENT + EXTRA,
                                      'comment-preview':
                                          COMMENT_PREVIEW + EXTRA,
                                      'comment-form': COMMENT_FORM})
        comments.time = self.frozen_time
        comments.cb_start(self.args)
        self.data['display_comment_default'] = True

    def assertSafe(self, output):
        problems = html_problems(output)
        self.assertEqual([], problems, output)
        # the textarea of the documented comment-form must stay closed
        self.assertEqual(output.count('</textarea'),
                         output.count('<textarea'), output)

    def post(self, fields):
        self.set_form_data(fields)
        comments.cb_prepare(self.args)

    def render(self):
        """Renders the comment section of the entry and returns it."""
        self.args['template'] = ''
        comments.cb_story(self.args)
        self.args['template'] = ''
        comments.cb_story_end(self.args)
        return self.args['template']

    def post_and_render(self, **fields):
        base = {'title': 'title', 'author': 'author', 'body': 'body'}
        base.update(fields)
        self.post(base)
        return self.render()

    def stored_comments(self):
        entry = {'absolute_path': '.', 'fn': self.entry_name}
        return comments.read_comments(entry, self.config)

    def write_old_comment(self, xml_body, name=None):
        """Writes a comment file the way an older version could have."""
        comment_dir = self.config['comment_dir']
        if not os.path.isdir(comment_dir):
            os.makedirs(comment_dir)
        if name is None:
            name = '%s-%0.1f.cmt' % (self.entry_name, self.timestamp)
        with open(os.path.join(comment_dir, name), 'w',
                  encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<item>\n')
            f.write(xml_body)
            f.write('</item>\n')


class TestUrlField(CommentEscapingTest):
    """a) the url field becomes the link around the author's name."""

    def test_script_schemes_are_not_linked(self):
        for url in ('javascript:alert(1)',
                    'JaVaScRiPt:alert(1)',
                    ' \tjavascript:alert(1)',
                    'java\nscript:alert(1)',
                    'java\tscript:alert(1)',
                    '\x01javascript:alert(1)',
                    '&#106;avascript:alert(1)',
                    'javascript&colon;alert(1)',
                    'vbscript:msgbox(1)',
                    'data:text/html,<script>alert(1)</script>'):
            output = self.post_and_render(author='me', url=url)
            self.assertSafe(output)
            author = output.split('Posted by ')[1].split(' at ')[0]
            # either no link, or one that got http:// prepended because
            # the value has no valid scheme
            self.assertTrue(author == 'me'
                            or author.startswith('<a href="http://'),
                            '%r: %s' % (url, author))
            self.delete_datadir()

    def test_safe_schemes_are_linked(self):
        for url, expected in (('http://example.com/', 'http://example.com/'),
                              ('HTTPS://example.com/a?b=1&c=2',
                               'HTTPS://example.com/a?b=1&amp;c=2'),
                              ('mailto:me@example.com',
                               'mailto:me@example.com'),
                              ('example.com', 'http://example.com'),
                              ('//example.com/x', 'http://example.com/x'),
                              ('example.com:8080/x',
                               'http://example.com:8080/x')):
            output = self.post_and_render(author='me', url=url)
            self.assertSafe(output)
            self.assertIn('Posted by <a href="%s">me</a>' % expected, output)
            self.delete_datadir()


class TestMarkup(CommentEscapingTest):
    """b) the markup commenters may use in author, title and body."""

    def check_field(self, field, value):
        output = self.post_and_render(**{field: value})
        self.assertSafe(output)
        self.delete_datadir()
        # previews take the same path
        output = self.post_and_render(preview='yes', **{field: value})
        self.assertSafe(output)
        self.delete_datadir()
        return output

    def test_anchor_with_script_scheme(self):
        for field in ('body', 'author', 'title'):
            for value in ('<a href="javascript:alert(1)">x</a>',
                          "<a href='javascript:alert(1)'>x</a>",
                          '<a href=" javascript:alert(1)">x</a>',
                          '<a href="&#106;avascript:alert(1)">x</a>',
                          '<a href="jav&#x09;ascript:alert(1)">x</a>',
                          '<a href="JAVASCRIPT:alert(1)">x</a>',
                          '<a href="http://x/" onclick="alert(1)">x</a>',
                          '<a href="http://x/" onmouseover=alert(1)>x</a>'):
                self.check_field(field, value)

    def test_bracket_link_with_script_scheme(self):
        for field in ('body', 'author', 'title'):
            for value in ('[javascript:alert(1) click]',
                          '[JavaScript:alert(1) click]',
                          '[data:text/html,x click]'):
                self.check_field(field, value)

    def test_bracket_image_alt_text(self):
        for field in ('body', 'author', 'title'):
            for value in ('[http://x/a.png x" onerror="alert(1)]',
                          '[http://x/a.gif x" onerror="alert(1)]',
                          '[http://x/a.jpg x" onerror="alert(1)]',
                          '[javascript:alert(1)//a.png x]'):
                self.check_field(field, value)

    def test_other_tags_and_attributes(self):
        for value in ('<script>alert(1)</script>',
                      '<b onclick="alert(1)">x</b>',
                      '<img src=x onerror=alert(1)>',
                      '<svg onload=alert(1)>',
                      '<em><script>alert(1)</script></em>',
                      '<code>&lt;script&gt;</code>',
                      '</textarea><script>alert(1)</script>',
                      '<a href="http://x/"><b>x</a></b><script>y</script>',
                      'x <!-- <script>alert(1)</script> --> y',
                      '<![CDATA[<script>alert(1)</script>]]>'):
            self.check_field('body', value)

    def test_allowed_markup_still_works(self):
        output = self.post_and_render(
            body='<b>bold</b> <em>em</em> <code>a &lt; b</code> '
                 '<a href="https://example.com/">site</a> '
                 '[http://example.com/x linked] '
                 'see http://example.com/y. *strong* _under_ 1 < 2')
        self.assertSafe(output)
        self.assertIn('<b>bold</b> <em>em</em> '
                      '<code>a &amp;lt; b</code> '
                      '<a href="https://example.com/">site</a> '
                      '<a href="http://example.com/x">linked</a> '
                      'see <a href="http://example.com/y">'
                      'http://example.com/y</a>. <b>strong</b> '
                      '<em>under</em> 1 &lt; 2', output)


class TestExtraFormFields(CommentEscapingTest):
    """c) form fields other than the documented ones."""

    def test_link_field_does_not_override_url(self):
        output = self.post_and_render(
            author='me', url='http://ok.example/',
            link='"><script>alert(1)</script>')
        self.assertSafe(output)
        self.assertIn('Posted by <a href="http://ok.example/">me</a>',
                      output)

    def test_link_field_with_script_scheme(self):
        output = self.post_and_render(author='me',
                                      link='javascript:alert(1)')
        self.assertSafe(output)
        self.assertIn('Posted by me at', output)

    def test_reserved_fields_cannot_be_set(self):
        output = self.post_and_render(
            source='<script>alert(1)</script>',
            description='<script>alert(2)</script>',
            optionally_linked_author='<script>alert(3)</script>',
            ipaddress='<script>alert(4)</script>',
            pubDate='not a time',
            item='x')
        self.assertSafe(output)
        self.assertNotIn('alert', output)
        stored = self.stored_comments()
        self.assertEqual(1, len(stored))
        self.assertEqual(self.timestamp, stored[0]['cmt_time'])

    def test_unknown_fields_are_not_stored(self):
        self.post_and_render(color='<script>alert(1)</script>')
        stored = self.stored_comments()
        self.assertEqual(1, len(stored))
        self.assertNotIn('cmt_color', stored[0])


    def test_pubdate_field_cannot_be_set(self):
        self.post_and_render(pubDate='1.5')
        stored = self.stored_comments()
        self.assertEqual(1, len(stored))
        self.assertEqual(self.timestamp, stored[0]['cmt_time'])

    def test_extra_fields_reach_reject_callbacks(self):
        # plugins like check_nonhuman look for extra form fields in the
        # comment, but they can't replace the plugin's own fields
        seen = {}
        orig = comments.tools.run_callback

        def capture(name, args, **kwargs):
            if name == 'comment_reject':
                seen.update(args['comment'])
            return orig(name, args, **kwargs)
        comments.tools.run_callback = capture
        try:
            self.post_and_render(iamhuman='yes', link='x', pubDate='1')
        finally:
            comments.tools.run_callback = orig
        self.assertEqual('yes', seen['iamhuman'])
        self.assertEqual('', seen['link'])
        self.assertEqual(str(self.timestamp), seen['pubDate'])
        self.assertNotIn('cmt_iamhuman', self.stored_comments()[0])

    def test_configured_extra_fields_are_stored_as_text(self):
        self.config['comment_extra_fields'] = ['color', 'link']
        output = self.post_and_render(color='<b>red</b>', link='x')
        stored = self.stored_comments()
        self.assertEqual('&lt;b&gt;red&lt;/b&gt;', stored[0]['cmt_color'])
        self.assertEqual('', stored[0]['cmt_link'])
        self.assertSafe(output)


class TestCommentFileLocation(CommentEscapingTest):
    """The comment file name is built from the timestamp."""

    def make_trap(self):
        # a directory whose name starts like a comment file of the entry
        comment_dir = self.config['comment_dir']
        os.makedirs(os.path.join(comment_dir, self.entry_name + '-x'))
        return comment_dir

    def files_outside(self, comment_dir):
        prefix = os.path.realpath(comment_dir) + os.sep
        found = []
        for root, _dirs, files in os.walk(self.datadir):
            for name in files:
                path = os.path.realpath(os.path.join(root, name))
                if not path.startswith(prefix):
                    found.append(path)
        return found

    def test_pubdate_form_field_cannot_change_the_path(self):
        comment_dir = self.make_trap()
        try:
            self.post_and_render(pubDate='x/../../planted')
        finally:
            self.assertEqual([], self.files_outside(comment_dir))
        self.assertEqual(1, len(self.stored_comments()))

    def test_write_comment_rejects_bad_pubdate(self):
        comment_dir = self.make_trap()
        for pub_date in ('x/../../planted', '../planted', '1/../../x',
                         '', '1e5', 'nan', '-1', '1.5\n'):
            comment = {'title': 't', 'author': 'a', 'description': 'd',
                       'link': '', 'source': '', 'pubDate': pub_date}
            message = comments.write_comment(self.request, self.config,
                                             self.data, comment, 'utf-8')
            self.assertIn('could not be saved', message, repr(pub_date))
        self.assertEqual([], self.files_outside(comment_dir))
        self.assertEqual([], self.stored_comments())

    def test_write_comment_stays_inside_comment_dir(self):
        comment_dir = self.config['comment_dir']
        self.entry['absolute_path'] = '../outside'
        comment = {'title': 't', 'author': 'a', 'description': 'd',
                   'link': '', 'source': '', 'pubDate': '1.0'}
        message = comments.write_comment(self.request, self.config,
                                         self.data, comment, 'utf-8')
        self.assertIn('could not be saved', message)
        self.assertFalse(os.path.exists(os.path.join(self.datadir,
                                                     'outside')))
        self.assertEqual([], self.files_outside(comment_dir))

    def test_is_inside(self):
        self.assertTrue(comments._is_inside('/a/b', '/a/b/c'))
        self.assertTrue(comments._is_inside('/a/b/', '/a/b/c/d'))
        self.assertFalse(comments._is_inside('/a/b', '/a/b2/c'))
        self.assertFalse(comments._is_inside('/a/b', '/a/b/../c'))
        self.assertFalse(comments._is_inside('/a/b', '/a'))


class TestPreviewRejectedAjax(CommentEscapingTest):
    """d) comments that are rendered from the form, not from disk."""

    fields = {'title': '<script>alert(1)</script>',
              'author': '<script>alert(2)</script>',
              'email': '"><script>alert(3)</script>',
              'url': 'javascript:alert(4)',
              'openid_url': 'javascript:alert(5)',
              'body': '<script>alert(6)</script>'}

    def test_preview(self):
        fields = dict(self.fields, preview='yes')
        output = self.post_and_render(**fields)
        self.assertIn('PREVIEW', output)
        self.assertSafe(output)
        self.assertNotIn('<script', output)

    def test_rejected(self):
        self.inject_callback('comment_reject', lambda: (True, 'no'))
        output = self.post_and_render(**self.fields)
        self.assertIn('<span class="error">no</span>', output)
        self.assertSafe(output)
        self.assertNotIn('<script', output)

    def test_ajax_post(self):
        fields = dict(self.fields, ajax='post')
        output = self.post_and_render(**fields)
        self.assertSafe(output)
        self.assertNotIn('<script', output)

    def test_ajax_preview(self):
        fields = dict(self.fields, ajax='preview', preview='yes')
        output = self.post_and_render(**fields)
        self.assertSafe(output)
        self.assertNotIn('<script', output)

    def test_preview_matches_stored_comment(self):
        fields = {'title': 'a & b', 'author': 'Tom & "Jerry"',
                  'email': 'me@example.com', 'url': 'example.com',
                  'body': 'x <b>y</b> [javascript:z w]\n\nnext'}
        self.renderer.flavour['comment-preview'] = COMMENT + EXTRA
        self.renderer.flavour['comment-form'] = ''
        preview = self.post_and_render(preview='yes', **fields)
        stored = self.post_and_render(**fields)
        self.assertEqual(preview, stored)


class TestFieldNames(CommentEscapingTest):
    """Field names that are not XML names."""

    def test_markup_in_field_name(self):
        output = self.post_and_render(
            author='me', url='http://ok.example/',
            **{'p><link>javascript:alert(1)</link><r/': 'x'})
        self.assertSafe(output)
        self.assertIn('Posted by <a href="http://ok.example/">me</a>',
                      output)

    def test_invalid_field_name_does_not_lose_the_comment(self):
        self.post_and_render(**{'a"b': 'x', '1x': 'y', 'a b': 'z'})
        self.assertEqual(1, len(self.stored_comments()))

    def test_write_comment_skips_invalid_names(self):
        comment = {'title': 'title', 'author': 'author',
                   'pubDate': str(self.timestamp), 'link': '',
                   'description': 'body', 'source': '',
                   'a<b': 'x', 'item': 'y', 'xmlfoo': 'z'}
        comments.write_comment(self.request, self.config, self.data,
                               comment, 'utf-8')
        stored = self.stored_comments()
        self.assertEqual(1, len(stored))
        self.assertEqual('title', stored[0]['cmt_title'])

    def test_control_characters_do_not_lose_the_comment(self):
        self.post_and_render(body='a\x01b\x0bc', author='x\x1fy')
        self.assertEqual(1, len(self.stored_comments()))


class TestStoredComments(CommentEscapingTest):
    """Comments that an older version stored on disk."""

    def test_unsafe_values_on_disk(self):
        self.write_old_comment(
            '<title>&lt;script&gt;alert(1)&lt;/script&gt;</title>\n'
            '<author>&lt;a href="javascript:alert(2)"&gt;me&lt;/a&gt;'
            '</author>\n'
            '<link>javascript:alert(3)</link>\n'
            '<email>"&gt;&lt;script&gt;alert(4)&lt;/script&gt;</email>\n'
            '<source>&lt;script&gt;alert(5)&lt;/script&gt;</source>\n'
            '<description>&lt;img src="http://x/a.png" alt="x" '
            'onerror="alert(6)" /&gt;&lt;script&gt;alert(7)&lt;/script&gt;'
            '&lt;a href="javascript:alert(8)"&gt;y&lt;/a&gt;</description>\n'
            '<openid_url>javascript:alert(9)</openid_url>\n'
            '<pubDate>%0.1f</pubDate>\n' % self.timestamp)
        output = self.render()
        self.assertSafe(output)
        self.assertNotIn('<script', output)
        self.assertIn('Posted by me at', output)

    def test_old_comment_keeps_its_formatting(self):
        # what older versions stored for a comment by "Tom & Jerry"
        # with the body
        #   'a <b>b</b> <a href="http://x/">x</a> [http://y/a.png alt]\n'
        #   '\n'
        #   'c  d &amp;'
        self.write_old_comment(
            '<description>a &lt;b&gt;b&lt;/b&gt; '
            '&lt;a href="http://x/"&gt;x&lt;/a&gt; '
            '&lt;img src="http://y/a.png" alt="alt" /&gt;&lt;br /&gt;\n'
            '&lt;br /&gt;\n'
            'c&amp;nbsp; d &amp;amp;amp;</description>\n'
            '<pubDate>%0.1f</pubDate>\n'
            '<author>Tom &amp;amp; Jerry</author>\n'
            '<title>title</title>\n'
            '<source></source>\n'
            '<link>http://home/?a=1&amp;b=2</link>\n'
            '<w3cdate>x</w3cdate>\n'
            '<date>x</date>\n'
            '<ipaddress>1.2.3.4</ipaddress>\n'
            '<email>me@example.com</email>\n'
            '<preview>yes</preview>\n' % self.timestamp)
        output = self.render()
        self.assertSafe(output)
        self.assertIn('Posted by <a href="http://home/?a=1&amp;b=2">'
                      'Tom &amp; Jerry</a> at', output)
        self.assertIn('a <b>b</b> <a href="http://x/">x</a> '
                      '<a href="http://y/a.png">alt</a><br />\n'
                      '<br />\n'
                      'c\xa0 d &amp;amp;<br />', output)

    def test_bad_pubdate_does_not_break_the_page(self):
        self.write_old_comment('<pubDate>soon</pubDate>\n'
                               '<author>a</author>\n')
        self.write_old_comment(
            '<pubDate>%0.1f</pubDate>\n<author>b</author>\n'
            '<description>ok</description>\n' % self.timestamp,
            name='%s-2.cmt' % self.entry_name)
        output = self.render()
        self.assertIn('Posted by b at', output)

    def test_compacted_file(self):
        comment_dir = self.config['comment_dir']
        os.makedirs(comment_dir)
        with open(os.path.join(comment_dir, self.entry_name + '-all.cmt'),
                  'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n<items>\n')
            for i, author in enumerate(('one', 'two')):
                f.write('<item>\n<author>%s</author>\n'
                        '<description>d</description>\n'
                        '<pubDate>%0.1f</pubDate>\n</item>\n'
                        % (author, self.timestamp + i))
            f.write('</items>\n')
        stored = self.stored_comments()
        self.assertEqual(['one', 'two'], [c['cmt_author'] for c in stored])
        self.assertNotIn('cmt_items', stored[-1])


class TestNofollow(CommentEscapingTest):
    def test_nofollow_is_added_when_rendering(self):
        self.config['comment_nofollow'] = 1
        self.write_old_comment(
            '<description>&lt;a href="http://x/"&gt;x&lt;/a&gt;'
            '</description>\n<author>me</author>\n'
            '<link>http://home/</link>\n'
            '<pubDate>%0.1f</pubDate>\n' % self.timestamp)
        output = self.render()
        self.assertIn('<a rel="nofollow" href="http://home/">me</a>', output)
        self.assertIn('<a rel="nofollow" href="http://x/">x</a>', output)


class TestCleanerDetails(CommentEscapingTest):
    def test_characters_xml_cannot_hold_are_removed(self):
        text = 'a\x00b\x0bc\ud800d\udfffe￾f￿g'
        self.assertEqual('abcdefg', comments._XML_INVALID_RE.sub('', text))
        # ordinary text, including characters outside the BMP, stays
        text = 'tab\t line\n 日本語 \U0001f600'
        self.assertEqual(text, comments._XML_INVALID_RE.sub('', text))

    def test_whitespace_at_the_ends(self):
        for body, expected in (
                ('  a <b> b </b> ', 'a <b> b </b>'),
                ('<ul> <li> x </li> </ul>  ', '<ul><li> x </li></ul>'),
                (' x <i> y </i>', 'x <i> y</i>'),
                ('<b> x </b>', '<b> x</b>')):
            self.assertEqual(expected, comments.sanitize(body), body)

    def test_many_tags(self):
        # this took time quadratic in the number of tags
        body = 'a <b>b</b> ' * 20000
        self.assertEqual(body.rstrip(), comments.sanitize(body))
