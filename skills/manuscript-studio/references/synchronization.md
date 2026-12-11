# Word and Markdown synchronization

## Decide which version controls the change

Identify the Word file currently being edited and the Markdown files in document order. Capture the source hash and make a project-local backup. Compare section headings and paragraphs, including text inside hyperlinks. Preserve citation fields, equations, tables, comments and tracked changes. A plain-text comparison does not establish that these objects are equivalent.

Use the read-only `research_studio.manuscript.docx_audit` helper when the repository package is available. The helper lists Zotero fields, malformed citation JSON, possible numeric superscripts and selected placeholders. It can compare ordered Markdown files through Pandoc. Review any reported difference against the original Word. It does not modify the document or query Zotero.

The comparison omits Zotero citation display text so renumbering does not appear as prose changes. It compares hyperlink labels, not destinations. Tables, drawings, Word equations, footnotes, comments, revisions and unsupported Markdown blocks need a separate structural and visual review. A numeric superscript is a candidate for inspection, not proof of a citation. Front matter author and affiliation numbers are excluded from this warning.

## Update dynamic references

Match the actual cited item to the intended Zotero library entry. Check DOI, title, publication version and duplicates. Keep personal library URIs in the project workspace. Preserve existing citation fields and the bibliography field, including field codes split across runs and bibliographies spanning paragraphs.

Work on a copy. If citations are added or changed, wait for the Zotero operation itself to finish before saving or closing Word. A Word automation command returning, a populated bibliography, or a few updated fields is not sufficient evidence. Verify the full set of changed fields and item links, completion of the bibliography, and that Word and Zotero report no error. If an error or timeout occurs, retain the original, record the failure and investigate before promoting the copy.

Before replacing an edited file, compare its current hash with the captured hash. If it changed during processing, preserve the new edits and reconcile them. Generate rebuilt documents at a distinct path unless the user specifically requests an in-place update.

## Validate and report

Compare source text and changed passages, citation groups, linked items and bibliography. Inspect every rendered page when delivering a Word document. When the environment supports Word and Zotero, exercise a real Refresh on a test copy and verify numbering and bibliography updates. Clearly distinguish a structural field check from a real Refresh. Report unverified mappings, missing items, incomplete metadata and features the comparison did not inspect.
