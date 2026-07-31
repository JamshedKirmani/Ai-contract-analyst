"""
URL scraper loader — fetches a webpage and extracts readable text,
paragraph-by-paragraph, using requests + BeautifulSoup.

Like DOCX and TXT, a URL has no native page concept, so page_number is
always None. Citation for URL sources is the URL itself (source_name),
which is actually a *stronger* reference than a page number — the user
can click straight through to the exact page.

Noise removal: <script>, <style>, <nav>, <header>, <footer> tags are
stripped before extraction, since their text is not real page content
(menus, boilerplate, tracking code) and would pollute retrieval.
"""

from typing import List
import requests
from bs4 import BeautifulSoup

from .base import DocumentUnit, make_unit, filter_empty_units

# Tags whose text content is noise, not article content.
NOISE_TAGS = ["script", "style", "nav", "header", "footer", "noscript", "form"]


def load_url(url: str, timeout: int = 10) -> List[DocumentUnit]:
    """
    Fetch a URL and return one DocumentUnit per paragraph-like text block
    (<p>, <li>, <h1>-<h6> tags, in document order).
    """
    response = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "Mozilla/5.0 (RAG-FAQ-Bot/1.0)"},
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(NOISE_TAGS):
        tag.decompose()

    # Pull text from block-level elements that typically carry real content.
    content_tags = soup.find_all(["p", "li", "h1", "h2", "h3", "h4", "h5", "h6"])

    units: List[DocumentUnit] = []
    for tag in content_tags:
        text = tag.get_text(separator=" ", strip=True)
        units.append(
            make_unit(
                text=text,
                source_name=url,
                source_type="url",
                page_number=None,
            )
        )

    return filter_empty_units(units)
