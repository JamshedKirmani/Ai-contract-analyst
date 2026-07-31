"""
PDF loader — extracts text page-by-page using PyMuPDF (fitz), preserving
page_number for source+page-level citation.
"""

from typing import List
import fitz  # PyMuPDF
import os 
from .base import DocumentUnit, make_unit, filter_empty_units


def load_pdf(file_path: str) -> List[DocumentUnit]:
    """
    Load a PDF file and return one DocumentUnit per page.

    Page numbers are 1-indexed to match how humans reference pages
    (and how citations will be displayed in the UI).
    """
    units: List[DocumentUnit] = []
    source_name = os.path.basename(file_path)

    doc = fitz.open(file_path)
    try:
        for page_index in range(len(doc)):
            page = doc[page_index]
            text = page.get_text()
            units.append(
                make_unit(
                    text=text,
                    source_name=source_name,
                    source_type="pdf",
                    page_number=page_index + 1,
                )
            )
    finally:
        doc.close()

    return filter_empty_units(units)
