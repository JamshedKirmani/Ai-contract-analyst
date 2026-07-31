"""
TXT loader — extracts text from plain .txt files, split into paragraphs.

Plain text has no stored structure at all (no pages like PDF, no paragraph
objects like DOCX). The most natural split is blank-line-separated blocks,
since that's how people naturally write paragraphs in plain text files.
This mirrors DOCX's paragraph-level granularity.

page_number is always None here, same reasoning as DOCX — no native page
concept exists, so citation falls back to source_name (filename) only.
"""

from typing import List
import os

from .base import DocumentUnit, make_unit, filter_empty_units


def load_txt(file_path: str, encoding: str = "utf-8") -> List[DocumentUnit]:
    """
    Load a .txt file and return one DocumentUnit per blank-line-separated
    paragraph block.
    """
    source_name = os.path.basename(file_path)

    with open(file_path, "r", encoding=encoding) as f:
        raw_text = f.read()

    # Split on one-or-more blank lines (handles \n\n, \n\n\n, etc.)
    raw_blocks = raw_text.split("\n\n")

    units: List[DocumentUnit] = []
    for block in raw_blocks:
        # Collapse internal single newlines within a paragraph into spaces,
        # so a paragraph that was hard-wrapped across lines reads as one
        # continuous piece of text rather than staying broken mid-sentence.
        cleaned = " ".join(line.strip() for line in block.splitlines())
        units.append(
            make_unit(
                text=cleaned,
                source_name=source_name,
                source_type="txt",
                page_number=None,
            )
        )

    return filter_empty_units(units)
