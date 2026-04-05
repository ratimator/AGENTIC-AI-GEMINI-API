from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from pathlib import Path
from typing import List, Dict, Optional
import io
import os

from .pdf_agent import extract_pdf_text
from .toc_agent import heuristic_toc

from PyPDF2 import PdfReader, PdfWriter



def _split_toc_lines(toc: str) -> List[str]:
    lines = [l.strip() for l in toc.splitlines() if l.strip()]
    # remove numbering if present
    out = []
    for l in lines:
        # strip leading numbers like '1. ' or '1.1 '
        parts = l.split()
        if parts and parts[0].rstrip('.').replace('.', '').isdigit():
            out.append(' '.join(parts[1:]).strip())
        else:
            out.append(l)
    return out


def _assign_section_texts(toc_lines: List[str], pdf_text: str) -> Dict[str, str]:
    # Simple heuristic: split pdf_text into paragraphs and try to match keywords
    paras = [p.strip() for p in pdf_text.split('\n') if p.strip()]
    sections = {title: [] for title in toc_lines}
    used = [False] * len(paras)
    for i, title in enumerate(toc_lines):
        keywords = [w.lower() for w in title.split() if len(w) > 3]
        for j, p in enumerate(paras):
            if used[j]:
                continue
            pl = p.lower()
            if any(k in pl for k in keywords):
                sections[title].append(p)
                used[j] = True
                if len(sections[title]) >= 3:
                    break
    # Fill remaining paragraphs round-robin
    idx = 0
    for j, p in enumerate(paras):
        if used[j]:
            continue
        title = toc_lines[idx % len(toc_lines)]
        sections[title].append(p)
        idx += 1
    # join paragraphs per section
    return {t: "\n\n".join(sections[t]) for t in toc_lines}


def _write_content_pdf(section_texts: Dict[str, str], out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=letter)
    width, height = letter
    margin = inch
    text_height = height - 2 * margin
    for title, body in section_texts.items():
        # start new page for each section
        c.showPage()
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margin, height - margin, title)
        c.setFont("Helvetica", 11)
        y = height - margin - 24
        for paragraph in body.split('\n\n'):
            lines = []
            # simple wrap
            words = paragraph.split()
            line = ''
            for w in words:
                if len(line + ' ' + w) > 90:
                    lines.append(line)
                    line = w
                else:
                    line = (line + ' ' + w).strip()
            if line:
                lines.append(line)
            for ln in lines:
                if y < margin + 40:
                    c.showPage()
                    y = height - margin
                c.drawString(margin, y, ln)
                y -= 14
    c.save()


def _write_toc_pdf(toc_items: List[str], page_map: Dict[str, int], out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=letter)
    width, height = letter
    margin = inch
    c.setFont("Helvetica-Bold", 16)
    c.drawString(margin, height - margin, "Table of Contents")
    y = height - margin - 30
    c.setFont("Helvetica", 11)
    for i, title in enumerate(toc_items):
        pn = page_map.get(title, "?")
        line = f"{i+1}. {title} ...... {pn}"
        if y < margin + 40:
            c.showPage()
            y = height - margin
        c.drawString(margin, y, line)
        y -= 16
    c.save()


def generate_pdf_from_toc_and_pdf(toc: str, pdf_path: Optional[str], output_path: str) -> str:
    """Generate a new PDF at `output_path` using `toc` and optionally `pdf_path` for content.
    Returns the output path.
    """
    out_dir = Path(output_path).parent
    out_dir.mkdir(parents=True, exist_ok=True)
    toc_lines = _split_toc_lines(toc)
    pdf_text = ""
    if pdf_path:
        pdf_text = extract_pdf_text(pdf_path)
    if not pdf_text:
        # fallback generate minimal content
        pdf_text = '\n\n'.join([f"Content for {t}" for t in toc_lines])
    section_texts = _assign_section_texts(toc_lines, pdf_text)

    tmp_dir = Path('temp_files')
    tmp_dir.mkdir(exist_ok=True)
    content_pdf = tmp_dir / 'content_temp.pdf'
    toc_pdf = tmp_dir / 'toc_temp.pdf'

    _write_content_pdf(section_texts, content_pdf)

    # read content pdf to determine pages per section: here each section starts on a new page, so page numbers are sequential
    if PdfReader is None:
        # cannot merge; just return content_pdf path
        Path(output_path).write_bytes(content_pdf.read_bytes())
        return str(output_path)

    reader = PdfReader(str(content_pdf))
    # map section to page number (1-based)
    page_map = {}
    # content_pdf pages correspond to sections starting at page 1
    for idx, title in enumerate(toc_lines):
        page_map[title] = idx + 1

    # determine TOC pages iteratively
    max_iters = 5
    current_toc_pages = 0
    for _ in range(max_iters):
        # create tentative toc PDF with page numbers offset by current_toc_pages
        adjusted_map = {t: (p + current_toc_pages) for t, p in page_map.items()}
        _write_toc_pdf(toc_lines, adjusted_map, toc_pdf)
        # count pages in toc pdf
        toc_reader = PdfReader(str(toc_pdf))
        new_toc_pages = len(toc_reader.pages)
        if new_toc_pages == current_toc_pages:
            break
        current_toc_pages = new_toc_pages

    # final adjusted map
    final_map = {t: (p + current_toc_pages) for t, p in page_map.items()}
    _write_toc_pdf(toc_lines, final_map, toc_pdf)

    # merge toc_pdf + content_pdf
    writer = PdfWriter()
    for r in PdfReader(str(toc_pdf)).pages:
        writer.add_page(r)
    for r in PdfReader(str(content_pdf)).pages:
        writer.add_page(r)
    with open(output_path, 'wb') as f:
        writer.write(f)

    return str(output_path)
