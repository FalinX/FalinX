"""Turn the Markdown drafts in an application folder into Word files.

Supports the small Markdown subset the drafts use: #/##/### headings,
- bullets, **bold**, *italic*, and plain paragraphs.
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

FONT = "Tahoma"  # renders both Thai and English well in Word


def _runs(par, text: str) -> None:
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)


def md_to_docx(md: str, out: Path, center_title: bool = False) -> None:
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cs", FONT)
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Pt(50)
        s.left_margin = s.right_margin = Pt(56)
    first = True
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip() == "---":
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            level = len(m.group(1))
            h = doc.add_heading(level=level)
            _runs(h, m.group(2))
            for r in h.runs:
                r.font.name = FONT
            if first and center_title:
                h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            first = False
            continue
        m = re.match(r"^\s*[-*]\s+(.*)", line)
        if m:
            _runs(doc.add_paragraph(style="List Bullet"), m.group(1))
            continue
        p = doc.add_paragraph()
        _runs(p, line.rstrip("\\").rstrip())
        p.paragraph_format.space_after = Pt(4)
        if first and center_title:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        first = False
    doc.save(out)


def render_folder(d: Path) -> list[Path]:
    out = []
    for name, center in [("resume", True), ("cover_letter", False)]:
        src = d / f"{name}.md"
        if src.exists():
            dst = d / f"{name}.docx"
            md_to_docx(src.read_text(encoding="utf-8"), dst, center_title=center)
            out.append(dst)
    return out
