"""Read-only DOCX inspection and optional comparison with Markdown sources."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
P = {"w": W[1:-1]}


def norm(text):
    text = re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", text)


def read_docx(path):
    """Extract visible prose, headings, fields, and findings without mutating the ZIP."""
    source_bytes = Path(path).read_bytes()
    digest = hashlib.sha256(source_bytes).hexdigest()
    with zipfile.ZipFile(io.BytesIO(source_bytes)) as package:
        document = ET.fromstring(package.read("word/document.xml"))
        style_data = package.read("word/styles.xml") if "word/styles.xml" in package.namelist() else b""
        styles = ET.fromstring(style_data) if style_data else None
        heading_ids = {}
        if styles is not None:
            for style in styles.findall(W + "style"):
                name = style.find(W + "name")
                if name is not None:
                    match = re.fullmatch(r"heading\s+([1-9])", name.get(W + "val", ""), re.I)
                    if match:
                        heading_ids[style.get(W + "styleId")] = int(match.group(1))
        custom = package.read("docProps/custom.xml") if "docProps/custom.xml" in package.namelist() else b""

    body = document.find(W + "body")
    paragraphs, fields, stack, warnings = [], [], [], []
    comment_count = len(document.findall(".//" + W + "commentRangeStart"))
    math_count = sum(1 for e in document.iter() if e.tag == M + "oMath")
    tracked_count = sum(1 for e in document.iter() if e.tag in {W + "ins", W + "del"})
    table_count = len(document.findall(".//" + W + "tbl"))
    for field in document.iter(W + "fldSimple"):
        if "ZOTERO_" in field.get(W + "instr", ""):
            warnings.append({"code": "unsupported_simple_zotero_field"})
    seen_body_heading = False
    for element in body:
        if element.tag != W + "p":
            continue
        index = len(paragraphs) + 1
        parts = []
        pstyle = element.find("./w:pPr/w:pStyle", P)
        style_id = pstyle.get(W + "val") if pstyle is not None else ""
        if heading_ids.get(style_id) == 1:
            seen_body_heading = True
        for node in element.iter():
            if node.tag == W + "fldChar":
                typ = node.get(W + "fldCharType")
                if typ == "begin":
                    stack.append({"code": "", "phase": "code", "start": index})
                elif typ == "separate" and stack:
                    stack[-1]["phase"] = "result"
                elif typ == "end" and stack:
                    field = stack.pop()
                    field["end"] = index
                    fields.append(field)
            elif node.tag == W + "instrText" and stack:
                stack[-1]["code"] += node.text or ""
            elif node.tag == W + "r" and seen_body_heading and not stack:
                align = node.find("./w:rPr/w:vertAlign", P)
                text_run = "".join(t.text or "" for t in node.iter(W + "t"))
                if (align is not None and align.get(W + "val") == "superscript"
                        and re.fullmatch(r"\d+(?:\s*[,–-]\s*\d+)*", text_run)):
                    warnings.append({"code": "numeric_superscript_review", "paragraph": index,
                                     "text": text_run})
            elif node.tag in {W + "t", W + "tab", W + "br"}:
                if any("ZOTERO_" in f["code"] for f in stack):
                    continue
                parts.append((node.text or "") if node.tag == W + "t" else " ")
        text = norm("".join(parts))
        paragraphs.append({"index": index, "heading": heading_ids.get(style_id), "text": text})
        if re.search(r"\[@[A-Za-z0-9_-]+|\\(?:cite|textcite)\b", text):
            warnings.append({"code": "literal_citation", "paragraph": index, "text": text[:160]})
        if re.search(r"\[(?:TO FILL|TBD|APPROVAL NUMBER|ACCESSION NUMBER)", text, re.I):
            warnings.append({"code": "placeholder", "paragraph": index, "text": text[:160]})
    if stack:
        warnings.append({"code": "unclosed_fields", "count": len(stack)})
    citations = [f for f in fields if "ZOTERO_ITEM CSL_CITATION" in f["code"]]
    bibliography = [f for f in fields if "ZOTERO_BIBL" in f["code"]]
    bad_fields, unlinked, citation_ids = [], [], set()
    for field in citations:
        try:
            payload = field["code"].split("CSL_CITATION", 1)[1].strip()
            obj = json.loads(payload)
            if not obj.get("citationItems"):
                raise ValueError("empty citationItems")
            citation_id = obj.get("citationID")
            if citation_id in citation_ids:
                warnings.append({"code": "duplicate_citation_id", "paragraph": field["start"]})
            if citation_id:
                citation_ids.add(citation_id)
            for item in obj["citationItems"]:
                if not item.get("uris") and not item.get("uri"):
                    unlinked.append({"paragraph": field["start"]})
        except (ValueError, IndexError, TypeError) as exc:
            bad_fields.append({"paragraph": field["start"], "error": str(exc)})
    if custom and b"ZOTERO_PREF_" in custom and not citations:
        warnings.append({"code": "preferences_without_citation_fields"})
    if citations and not bibliography:
        warnings.append({"code": "missing_bibliography_field"})
    return {
        "source": str(path), "sha256": digest, "paragraphs": paragraphs,
        "zotero": {"citations": len(citations), "bibliographies": len(bibliography),
                   "malformed": bad_fields, "items_without_uri": unlinked, "refresh_tested": False},
        "content": {"equations": math_count, "tables": table_count,
                    "comments": comment_count, "tracked_changes": tracked_count},
        "warnings": warnings,
    }


def markdown_blocks(paths):
    """Use Pandoc to parse Markdown; keep link labels and omit citation display."""
    command = ["pandoc", "--from=markdown-smart", "--to=json", *map(str, paths)]
    data = json.loads(subprocess.run(command, check=True, capture_output=True).stdout)

    def inline(items):
        result = []
        for item in items:
            kind, value = item.get("t"), item.get("c")
            if kind == "Str":
                result.append(value)
            elif kind in {"Space", "SoftBreak", "LineBreak"}:
                result.append(" ")
            elif kind == "Cite":
                while result and result[-1] == " ":
                    result.pop()
                continue
            elif kind in {"Emph", "Strong", "SmallCaps", "Superscript", "Subscript", "Strikeout"}:
                result.append(inline(value))
            elif kind in {"Link", "Image"}:
                result.append(inline(value[1]))
            elif kind == "Code":
                result.append(value[1])
            elif kind == "Math":
                result.append("[MATH]")
            elif kind == "Quoted":
                result.append(inline(value[1]))
            elif kind == "Span":
                result.append(inline(value[1]))
        return norm("".join(result))

    out = []
    for block in data["blocks"]:
        t, c = block["t"], block.get("c")
        if t == "Header":
            out.append({"heading": c[0], "text": inline(c[2])})
        elif t in {"Para", "Plain"}:
            out.append({"heading": None, "text": inline(c)})
        elif t in {"Table", "BulletList", "OrderedList", "Div", "BlockQuote", "RawBlock"}:
            out.append({"heading": None, "text": "[UNSUPPORTED BLOCK: " + t + "]"})
    return out


def sections(blocks):
    """Align by heading hierarchy; exclude bibliography text, not later sections."""
    result, current, path, skip = {}, None, [], False
    for item in blocks:
        level, text = item.get("heading"), item["text"]
        if level:
            path = path[:level - 1] + [text]
            current = " / ".join(path)
            skip = level == 1 and text.casefold() in {"references", "bibliography"}
            if not skip:
                result.setdefault(current, [])
        elif current and not skip and text:
            result[current].append(text)
    return result


def compare(word, markdown):
    import difflib
    a, b = sections(word), sections(markdown)
    issues = []
    for name in a.keys() - b.keys():
        issues.append({"kind": "word_only_section", "section": name})
    for name in b.keys() - a.keys():
        issues.append({"kind": "markdown_only_section", "section": name})
    common_a = [name for name in a if name in b]
    common_b = [name for name in b if name in a]
    if common_a != common_b:
        issues.append({"kind": "section_order_difference", "section": "",
                       "word_order": common_a, "markdown_order": common_b})
    for name in a.keys() & b.keys():
        for op, i, j, k, n in difflib.SequenceMatcher(None, a[name], b[name], autojunk=False).get_opcodes():
            if op != "equal":
                issues.append({"kind": "paragraph_difference", "section": name,
                               "word_paragraphs": [i + 1, j], "markdown_paragraphs": [k + 1, n],
                               "word_excerpt": " ".join(a[name][i:j])[:180],
                               "markdown_excerpt": " ".join(b[name][k:n])[:180]})
    return sorted(issues, key=lambda x: (x["section"], x["kind"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("--markdown", type=Path, nargs="+", help="ordered Markdown files")
    args = parser.parse_args(argv)
    try:
        report = read_docx(args.docx)
        if args.markdown:
            report["comparison"] = compare(report["paragraphs"], markdown_blocks(args.markdown))
            report["comparison_limitations"] = [
                "Citation display text is omitted; cited items are not compared.",
                "Hyperlink labels are compared, but targets are not.",
                "Tables, equations, images, footnotes, comments and tracked changes require separate review.",
                "Repeated headings with the same hierarchy are grouped together.",
            ]
        report.pop("paragraphs")
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, zipfile.BadZipFile, ET.ParseError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
