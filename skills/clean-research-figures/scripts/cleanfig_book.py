"""Read-only check of an assembled figure PDF against reviewed single-page PDFs."""
from collections import Counter
from pathlib import Path
import re


def _lines(page):
    # Compare visible strings independent of how an assembler splits font runs.
    return ["".join(line.split()) for line in page.get_text("text").splitlines() if line.strip()]


def check_book(pdf, *, pages, captions):
    """Check page order, text changes and leaked captions. Requires optional PyMuPDF.

    pages: ordered paths to reviewed single-page PDFs, before assembly.
    captions: separate Markdown file with one ## figure identifier per page.
    This text check cannot validate images or convert a report into a figure.
    """
    try:
        import pymupdf as fitz
    except ImportError as exc:
        raise ImportError("PDF verification needs PyMuPDF. Install pymupdf>=1.24.3.") from exc
    from cleanfig_text import _caption, _compact

    pdf, captions = Path(pdf), Path(captions)
    refs = [Path(path) for path in pages]
    if captions.suffix.lower() != ".md" or captions.resolve() == pdf.resolve():
        raise ValueError("Supply the separate Markdown caption file.")
    if not refs or any(path.resolve() == pdf.resolve() for path in refs):
        raise ValueError("Supply the reviewed single pages from before assembly.")
    md = captions.read_text(encoding="utf-8-sig")
    sections = re.split(r"(?m)^##[ \t]+([^\n]+)$", md)
    ids = sections[1::2]
    if (len(ids) != len(refs) or any(not s.strip() for s in ids)
            or len({_compact(s) for s in ids}) != len(ids)):
        raise ValueError("Supply one unique ## figure identifier per page.")
    bodies = [_caption(text.split("\n\n", 1)[0]) for text in (b.strip() for b in sections[2::2])]
    errors = []
    with fitz.open(pdf) as result:
        if len(result) != len(refs):
            raise ValueError(f"Expected {len(refs)} pages, found {len(result)}.")
        for i, (page, path, label, body) in enumerate(zip(result, refs, ids, bodies), 1):
            with fitz.open(path) as src:
                if len(src) != 1:
                    raise ValueError(f"Reference {path.name} must have one page.")
                expected = _lines(src[0])
            actual = _lines(page)
            if not expected or not actual:
                errors.append(f"Page {i}: no extractable text. Inspect the rendered page.")
                continue
            if Counter(expected) != Counter(actual):
                added = list((Counter(actual) - Counter(expected)).elements())[:4]
                lost = list((Counter(expected) - Counter(actual)).elements())[:4]
                errors.append(f"Page {i} ({label}): added {added}, missing {lost}")
            if _compact(body) in _compact("".join(actual)):
                errors.append(f"Page {i}: caption on canvas.")
    if errors:
        raise ValueError("Check the final PDF before delivery.\n" + "\n".join(errors))
    return ids
