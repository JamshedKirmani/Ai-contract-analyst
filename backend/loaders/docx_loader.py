"""
DOCX loader — extracts text paragraph-by-paragraph using python-docx.

Unlike PDF, .docx has no native page boundaries (pagination is a rendering-
time concept, not stored in the file). So page_number is always None here;
citation for DOCX sources falls back to source_name (filename) only.

Granularity is paragraph-level, mirroring PDF's page-level granularity —
this preserves the document's natural structural boundaries and lets the
downstream chunking module do further splitting/merging as needed.
"""

from typing import List
from docx import Document
import os

from .base import DocumentUnit, make_unit, filter_empty_units


def load_docx(file_path: str) -> List[DocumentUnit]:
    """
    Load a .docx file and return one DocumentUnit per paragraph.

    Tables are not yet handled (future addition) — only body paragraphs
    are extracted in this first version.
    """
    units: List[DocumentUnit] = []
    source_name = os.path.basename(file_path)

    doc = Document(file_path)

    for paragraph in doc.paragraphs:
        units.append(
            make_unit(
                text=paragraph.text,
                source_name=source_name,
                source_type="docx",
                page_number=None,
            )
        )

    return filter_empty_units(units)
