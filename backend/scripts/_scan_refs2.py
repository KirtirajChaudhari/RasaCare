"""
Extract text from PDF references that failed in the first scan,
plus additional pages from base paper and flow diagrams.
"""

import os
import sys

# Use PyPDF2
from PyPDF2 import PdfReader

REF_DIR = r"D:\Engineering Masala\Sem 7\RasaCare\Ref"
FLOW_DIR = os.path.join(REF_DIR, "for research paper")
OUT_FILE = os.path.join(r"D:\Engineering Masala\Sem 7\RasaCare\Dev\backend", "ref_scan2.txt")


def extract_pages(pdf_path, pages, max_chars=2500):
    """Extract text from specific pages of a PDF. pages is a list of 0-based indices."""
    text_parts = []
    try:
        reader = PdfReader(pdf_path)
        total = len(reader.pages)
        for p in pages:
            if p < 0:
                p = total + p  # handle negative index (last page)
            if 0 <= p < total:
                page_text = reader.pages[p].extract_text() or ""
                text_parts.append(f"  --- Page {p+1}/{total} ---\n{page_text}")
        combined = "\n".join(text_parts)
        if len(combined) > max_chars:
            combined = combined[:max_chars] + f"\n  ... [truncated at {max_chars} chars, total {len(''.join(text_parts))} chars]"
        return combined, total
    except Exception as e:
        return f"  ERROR: {e}", 0


def main():
    lines = []
    lines.append("=" * 80)
    lines.append("REF SCAN 2 — Additional PDF Extractions")
    lines.append("=" * 80)

    # -------------------------------------------------------------------
    # 1. Previously failed PDFs — first 4 pages + last page, 2500 chars
    # -------------------------------------------------------------------
    failed_pdfs = [
        "Report_Ayurveda_based_recipe_recommendation_system_240627_021246.pdf",
        "Ayurjnanam_Exploring Ayurveda using Knowledge Graphs.pdf",
        "1-s2.0-S2352340923005000-main.pdf",
        "MED 117_A dataset of medicinal plants mostly.pdf",
    ]

    for fname in failed_pdfs:
        fpath = os.path.join(REF_DIR, fname)
        lines.append("")
        lines.append("-" * 70)
        lines.append(f"FILE: {fname}")
        lines.append("-" * 70)
        if not os.path.exists(fpath):
            lines.append("  FILE NOT FOUND")
            continue
        # first 4 pages (0,1,2,3) + last page (-1)
        pages = [0, 1, 2, 3, -1]
        text, total = extract_pages(fpath, pages, max_chars=2500)
        lines.append(f"  Total pages: {total}")
        lines.append(text)

    # -------------------------------------------------------------------
    # 2. Base paper — pages 3-7 (0-indexed: 2,3,4,5,6)
    # -------------------------------------------------------------------
    lines.append("")
    lines.append("-" * 70)
    lines.append("FILE: base paper.pdf  (pages 3-7 for methodology & results)")
    lines.append("-" * 70)
    bp_path = os.path.join(REF_DIR, "base paper.pdf")
    if os.path.exists(bp_path):
        text, total = extract_pages(bp_path, [2, 3, 4, 5, 6], max_chars=4000)
        lines.append(f"  Total pages: {total}")
        lines.append(text)
    else:
        lines.append("  FILE NOT FOUND")

    # -------------------------------------------------------------------
    # 3. Flow diagrams in "for research paper" folder
    # -------------------------------------------------------------------
    lines.append("")
    lines.append("-" * 70)
    lines.append(f"FLOW DIAGRAMS DIR: {FLOW_DIR}")
    lines.append("-" * 70)
    if os.path.isdir(FLOW_DIR):
        files = sorted(os.listdir(FLOW_DIR))
        lines.append(f"  Files: {files}")
        for f in files:
            fp = os.path.join(FLOW_DIR, f)
            if f.lower().endswith(".pdf"):
                lines.append(f"\n  >> {f}")
                text, total = extract_pages(fp, list(range(20)), max_chars=2000)
                lines.append(f"     Pages: {total}")
                lines.append(text)
            elif f.lower().endswith((".png", ".jpg", ".jpeg")):
                sz = os.path.getsize(fp)
                lines.append(f"  >> {f}  (image, {sz} bytes)")
    else:
        lines.append("  DIRECTORY NOT FOUND")

    # Write output
    with open(OUT_FILE, "w", encoding="utf-8", errors="replace") as fout:
        fout.write("\n".join(lines))
    print(f"Done. Output written to {OUT_FILE} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
