"""Synthetic, self-contained checks. No manuscript or Zotero library is used."""
import hashlib
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from research_studio.manuscript.docx_audit import compare, markdown_blocks, read_docx, sections

NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
STYLES = f'<w:styles xmlns:w="{NS}"><w:style w:styleId="h1"><w:name w:val="heading 1"/></w:style></w:styles>'
PREFS = b'<Properties><property name="ZOTERO_PREF_1"/></Properties>'
CSL = '{"citationID":"s1","citationItems":[{"id":1}],"properties":{}}'


def para(content, heading=False):
    style = '<w:pPr><w:pStyle w:val="h1"/></w:pPr>' if heading else ''
    return '<w:p>' + style + content + '</w:p>'


def run(text, sup=False):
    prop = '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>' if sup else ''
    return '<w:r>' + prop + '<w:t>' + text + '</w:t></w:r>'


def field_char(kind):
    return f'<w:r><w:fldChar w:fldCharType="{kind}"/></w:r>'


def fixture(path, citations=True, bibliography=True):
    blocks = [para(run('Author') + run('1', True)), para(run('Introduction'), True)]
    cite = (field_char('begin') + '<w:r><w:instrText> ADDIN ZOTERO_ITEM </w:instrText></w:r>'
            + '<w:r><w:instrText>CSL_CITATION ' + CSL.replace('"', '&quot;') + '</w:instrText></w:r>'
            + field_char('separate') + run('1', True) + field_char('end')) if citations else ''
    blocks.append(para(run('Study found') + cite + run('. ') + '<w:hyperlink>' + run('Dataset') + '</w:hyperlink>' + run(' available.')))
    blocks.append(para(run('Unresolved') + run('2', True)))
    blocks.append(para(run('References'), True))
    if bibliography:
        blocks += [para(field_char('begin') + '<w:r><w:instrText> ADDIN ZOTERO_BIBL </w:instrText></w:r>' + field_char('separate') + run('Entry one')),
                   para(run('Entry two') + field_char('end'))]
    blocks += [para(run('Figure Legends'), True), para(run('Figure legend survives.'))]
    xml = f'<w:document xmlns:w="{NS}"><w:body>' + ''.join(blocks) + '</w:body></w:document>'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('word/document.xml', xml)
        z.writestr('word/styles.xml', STYLES)
        z.writestr('docProps/custom.xml', PREFS)


class DocxAuditTests(unittest.TestCase):
    def test_fields_hyperlinks_and_readonly(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'test.docx'
            fixture(f)
            before = hashlib.sha256(f.read_bytes()).hexdigest()
            data = read_docx(f)
            self.assertEqual(before, data['sha256'])
            self.assertEqual(before, hashlib.sha256(f.read_bytes()).hexdigest())
            self.assertEqual(data['zotero']['citations'], 1)
            self.assertEqual(data['zotero']['bibliographies'], 1)
            self.assertFalse(data['zotero']['malformed'])
            self.assertFalse(data['zotero']['refresh_tested'])
            self.assertEqual(data['paragraphs'][2]['text'], 'Study found. Dataset available.')
            self.assertEqual([x['paragraph'] for x in data['warnings'] if x['code'] == 'numeric_superscript_review'], [4])
            self.assertIn('Figure Legends', sections(data['paragraphs']))
            self.assertNotIn('References', sections(data['paragraphs']))

    def test_preferences_alone_are_not_a_dynamic_citation(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'test.docx'
            fixture(f, citations=False, bibliography=False)
            data = read_docx(f)
            self.assertIn('preferences_without_citation_fields', [x['code'] for x in data['warnings']])

    def test_citation_without_bibliography_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'test.docx'
            fixture(f, bibliography=False)
            data = read_docx(f)
            self.assertIn('missing_bibliography_field', [x['code'] for x in data['warnings']])
            self.assertEqual(len(data['zotero']['items_without_uri']), 1)

    def test_formula_tables_comments_and_revisions_are_counted(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'objects.docx'
            xml = (f'<w:document xmlns:w="{NS}" '
                   'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                   '<w:body><w:p><w:commentRangeStart w:id="1"/><m:oMath/>'
                   '<w:ins><w:r><w:t>new</w:t></w:r></w:ins></w:p><w:tbl/></w:body></w:document>')
            with zipfile.ZipFile(f, 'w') as z:
                z.writestr('word/document.xml', xml)
            content = read_docx(f)['content']
            self.assertEqual(content, {'equations': 1, 'tables': 1, 'comments': 1, 'tracked_changes': 1})

    def test_missing_section_and_changed_paragraph(self):
        a = [{'heading': 1, 'text': 'Introduction'}, {'heading': None, 'text': 'original'},
             {'heading': 1, 'text': 'Discussion'}, {'heading': None, 'text': 'only word'}]
        b = [{'heading': 1, 'text': 'Introduction'}, {'heading': None, 'text': 'revised'}]
        issues = compare(a, b)
        self.assertEqual({x['kind'] for x in issues}, {'paragraph_difference', 'word_only_section'})

    def test_section_order_is_checked(self):
        a = [{'heading': 1, 'text': 'Results'}, {'heading': 1, 'text': 'Methods'}]
        b = [{'heading': 1, 'text': 'Methods'}, {'heading': 1, 'text': 'Results'}]
        self.assertEqual(compare(a, b)[0]['kind'], 'section_order_difference')

    def test_pandoc_citations_and_link_labels(self):
        if subprocess.run(['pandoc', '--version'], capture_output=True).returncode:
            self.skipTest('Pandoc unavailable')
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'draft.md'
            f.write_text('# Introduction\n\nStudy found [@test]. [Dataset](https://example.org) available.\n', encoding='utf8')
            blocks = markdown_blocks([f])
            self.assertEqual(blocks[1]['text'], 'Study found. Dataset available.')


if __name__ == '__main__':
    unittest.main()
