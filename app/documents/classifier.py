"""
Page-type classifier for routing PDF pages before chunking.

Classifies each page as one of: "scanned", "table", "text"
using cheap heuristics from PyMuPDF — no ML model required.

Heuristics:
1. SCANNED  -> very little extractable text, but the page contains a
              large image covering most of the page area.
2. TABLE    -> extractable text exists, but a large share of the words
              are numeric/currency-like and are arranged in aligned rows.
3. TEXT     -> normal prose page (default / fallback).
"""

import fitz  # PyMuPDF
import re
from collections import defaultdict

NUMERIC_RE = re.compile(r"^[\(\-]?[\d,]+\.?\d*\)?%?$|^₹[\d,]+\.?\d*$")


def classify_page(page: fitz.Page) -> dict:
    page_rect = page.rect
    page_area = page_rect.width * page_rect.height

    text = page.get_text("text")
    text_len = len(text.strip())

    # --- Heuristic 1: SCANNED ---
    # Look at image coverage vs page area, and how little real text exists.
    image_area = 0.0
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            rects = page.get_image_rects(xref)
            for r in rects:
                image_area += r.width * r.height
        except Exception:
            continue
    image_coverage = image_area / page_area if page_area else 0

    # Words per unit area is a good proxy for "is this actually a text page"
    word_count = len(text.split())
    text_density = word_count / (page_area / 10000)  # words per 100x100pt block

    if image_coverage > 0.35 and text_density < 3:
        return {
            "type": "scanned",
            "confidence": round(min(image_coverage, 1.0), 2),
            "reason": f"image covers {image_coverage:.0%} of page, only {word_count} words extracted",
        }

    # --- Heuristic 2: TABLE ---
    # Group words into visual rows by y-coordinate, then check how many
    # rows look like aligned numeric columns.
    words = page.get_text("words")  # (x0, y0, x1, y1, word, block, line, word_no)
    rows = defaultdict(list)
    for w in words:
        y_key = round(w[1] / 3) * 3  # bucket by ~3pt vertical bands
        rows[y_key].append(w[4])

    numeric_rows = 0
    multi_token_rows = 0
    for tokens in rows.values():
        if len(tokens) >= 3:
            multi_token_rows += 1
            numeric_tokens = sum(1 for t in tokens if NUMERIC_RE.match(t.replace(",", "")))
            if numeric_tokens >= 2:
                numeric_rows += 1

    table_row_ratio = numeric_rows / multi_token_rows if multi_token_rows else 0

    if text_len > 0 and multi_token_rows >= 4 and table_row_ratio > 0.4:
        return {
            "type": "table",
            "confidence": round(table_row_ratio, 2),
            "reason": f"{numeric_rows}/{multi_token_rows} multi-token rows are numeric-aligned",
        }

    # --- Default: TEXT ---
    return {
        "type": "text",
        "confidence": round(min(text_density / 10, 1.0), 2),
        "reason": f"{word_count} words, normal prose density",
    }


def classify_pdf(path: str):
    doc = fitz.open(path)
    results = []
    for i, page in enumerate(doc):
        result = classify_page(page)
        result["page"] = i + 1
        results.append(result)
    doc.close()
    return results


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "Zippy_Mart_Due_Diligence_Report.pdf"
    for r in classify_pdf(path):
        print(f"Page {r['page']:>2}: {r['type']:<8} (confidence={r['confidence']})  — {r['reason']}")