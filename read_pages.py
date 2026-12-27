"""Step 2: turn the report into a list of pages, each with its page number."""
import json
import re
import sys
from pathlib import Path
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

# SEC reports mix HTML and XML. Reading them as HTML works, so hide the warning.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

BREAK = "\f"  # a character we use to mark "a new page starts here"


def printed_page_number(text):
    """Find the page number printed at the bottom of a page, if there is one."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in reversed(lines[-3:]):
        match = re.fullmatch(r"(?:.*10-K\W*)?(\d{1,3})", line)
        if match:
            return int(match.group(1))
    return None


def split_pages(html):
    soup = BeautifulSoup(html, "lxml")

    # 1. Remove parts a reader never sees.
    for tag in soup.find_all(["script", "style", "ix:header"]):
        tag.decompose()

    # 2. Keep each table row together on one line: "Revenue | 100 | 90".
    for row in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        row.replace_with(" | ".join(c for c in cells if c) + "\n")

    # 3. Put a marker wherever the report starts a new page.
    for tag in soup.find_all(style=True):
        style = tag["style"].replace(" ", "").lower()
        if "break-before:always" in style or "break-before:page" in style:
            tag.insert_before(BREAK)
        if "break-after:always" in style or "break-after:page" in style:
            tag.insert_after(BREAK)

    # 4. Start a new line after each paragraph, then cut the text at the markers.
    for tag in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "br"]):
        tag.insert_after("\n")
    text = soup.get_text().replace("\xa0", " ")

    pages = []
    for position, page in enumerate(text.split(BREAK), start=1):
        page = re.sub(r"\n\s*\n+", "\n", page).strip()
        if len(page) < 50:  # skip blank pages
            continue
        pages.append(
            {"id": len(pages), "position": position,
             "page": printed_page_number(page), "text": page}
        )
    return pages


if __name__ == "__main__":
    company = sys.argv[1]
    html = Path("data", f"{company}.html").read_text(encoding="utf-8", errors="replace")
    pages = split_pages(html)
    Path("data", f"{company}.json").write_text(json.dumps(pages, indent=1), encoding="utf-8")
    numbered = sum(p["page"] is not None for p in pages)
    print(f"{len(pages)} pages, {numbered} with a printed page number")