"""PDF and TXT text extraction with page-level source provenance for Nirnay."""

from pathlib import Path

import pymupdf

from src.models import ExtractedDocument, PageText

SAMPLE_DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "sample_docs"

# Bundled fictional Community Workshop Permit sample cases.
SAMPLE_CASES: dict[str, str] = {
    "clean_permit": "Clean Approval — Solar Lantern Workshop",
    "conflict_permit": "Conflicting Info — Weekend Pottery Studio",
    "incomplete_permit": "Missing Info — Community Bike Repair Clinic",
}


def extract_txt(raw_bytes: bytes, filename: str, doc_id: str = "DOC-1") -> ExtractedDocument:
    """Extract text from UTF-8 (or fallback) plain-text bytes as Page 1."""
    text = raw_bytes.decode("utf-8", errors="replace").strip()
    pages = [PageText(page_number=1, text=text)]
    return ExtractedDocument(
        doc_id=doc_id,
        filename=filename,
        file_type="txt",
        pages=pages,
        total_chars=len(text),
    )


def extract_pdf(raw_bytes: bytes, filename: str, doc_id: str = "DOC-1") -> ExtractedDocument:
    """Extract text page-by-page from PDF bytes using PyMuPDF."""
    if not raw_bytes:
        raise ValueError(f"PDF file '{filename}' is empty.")

    try:
        with pymupdf.open(stream=raw_bytes, filetype="pdf") as pdf:
            pages = [
                PageText(page_number=idx, text=page.get_text("text").strip())
                for idx, page in enumerate(pdf, start=1)
            ]
    except Exception as exc:
        raise ValueError(f"Could not read PDF '{filename}': {exc}") from exc

    total_chars = sum(len(page.text) for page in pages)
    return ExtractedDocument(
        doc_id=doc_id,
        filename=filename,
        file_type="pdf",
        pages=pages,
        total_chars=total_chars,
    )


def extract_document(
    raw_bytes: bytes,
    filename: str,
    doc_id: str = "DOC-1",
) -> ExtractedDocument:
    """Extract text from a supported (.pdf or .txt) document with provenance."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".txt":
        return extract_txt(raw_bytes, filename, doc_id=doc_id)
    if suffix == ".pdf":
        return extract_pdf(raw_bytes, filename, doc_id=doc_id)
    raise ValueError(
        f"Unsupported file type '{suffix or 'unknown'}' for '{filename}'. "
        "Please upload a .pdf or .txt file."
    )


def load_sample_case(case_key: str) -> list[ExtractedDocument]:
    """Load all bundled sample documents for one fictional permit case."""
    if case_key not in SAMPLE_CASES:
        raise ValueError(f"Unknown sample case '{case_key}'.")

    case_dir = SAMPLE_DOCS_DIR / case_key
    if not case_dir.is_dir():
        raise FileNotFoundError(f"Sample case directory not found: {case_dir}")

    docs: list[ExtractedDocument] = []
    for idx, file_path in enumerate(sorted(case_dir.iterdir()), start=1):
        if file_path.is_file() and file_path.suffix.lower() in {".pdf", ".txt"}:
            docs.append(
                extract_document(
                    file_path.read_bytes(),
                    file_path.name,
                    doc_id=f"DOC-{idx}",
                )
            )
    return docs
