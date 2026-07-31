"""
Base loader interface for all document loaders (PDF, DOCX, TXT, URL scraper).

Every loader — regardless of source type — must normalize its output to a
list of DocumentUnit objects. This keeps chunking/embedding source-agnostic:
those modules never need to know if a chunk came from a PDF page, a DOCX
paragraph block, or a scraped webpage.
"""

from dataclasses import dataclass
from typing import Optional, List


@dataclass
class DocumentUnit:
    """
    A single normalized unit of extracted text from any source.

    text: the raw extracted text for this unit (e.g. one PDF page)
    source_name: filename or URL the text came from
    page_number: 1-indexed page number if applicable, else None
                 (e.g. DOCX/TXT/URL may not have a natural page concept —
                 loaders can leave this None or synthesize a logical
                 "chunk index" depending on what makes sense for citation)
    source_type: one of "pdf", "docx", "txt", "url"
    """
    text: str
    source_name: str
    page_number: Optional[int]
    source_type: str


def make_unit(
    text: str,
    source_name: str,
    source_type: str,
    page_number: Optional[int] = None,
) -> DocumentUnit:
    """
    Convenience constructor. Strips leading/trailing whitespace from text
    (leading whitespace has previously caused issues, e.g. blocking
    datetime parsing in DataSage — same defensive habit applied here).
    """
    return DocumentUnit(
        text=text.strip(),
        source_name=source_name,
        page_number=page_number,
        source_type=source_type,
    )


def filter_empty_units(units: List[DocumentUnit]) -> List[DocumentUnit]:
    """
    Drop units with no meaningful text content (empty pages, blank
    paragraphs, whitespace-only extraction artifacts from PyMuPDF/python-docx).
    """
    return [u for u in units if u.text and u.text.strip()]
