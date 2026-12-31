"""Turn a pasted list or a spreadsheet's CSV into businesses."""

import csv
import io
import re

MAX_ROWS = 200
_NAMES = {
    "name": ("name", "business", "business name", "company"),
    "website": ("website", "url", "site", "web", "web address", "link"),
    "trade": ("trade", "type", "category", "industry"),
    "reviews": ("reviews", "review count", "google reviews"),
    "years": ("years", "years open", "years in business"),
}
_NO_SITE = re.compile(r"^(?:none|no|n/?a|no website|-+)$", re.IGNORECASE)
_ADDRESS = re.compile(r"^(?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?::\d+)?(?:[/?#]\S*)?$", re.IGNORECASE)


def number(text: str) -> int:
    """"1,204 reviews" becomes 1204."""
    m = re.search(r"\d[\d,]*", str(text or ""))
    return min(int(m[0][:15].replace(",", "")), 1_000_000) if m else 0


def parse(text: str) -> list[dict]:
    """One business per line: a name, a website, or both, split by a comma or tab.
    A first line of column names is used when there is one."""
    text = text.lstrip("\ufeff").strip()
    if not text:
        return []
    rows = _cells(text)
    header = _header(rows[0]) if rows else {}
    if not header:  # typed by hand, so each line may be split its own way
        rows = [row for line in text.splitlines() for row in _cells(line)]
    found = []
    for row in rows[1:] if header else rows:
        item = _by_header(row, header) if header else _by_shape(row)
        if not item["name"] and item["website"]:
            item["name"] = name_from(item["website"])
        if item["name"]:
            found.append(item)
    return found


def _cells(text: str) -> list[list[str]]:
    rows = csv.reader(io.StringIO(text), delimiter="\t" if "\t" in text.splitlines()[0] else ",") if text.strip() else []
    return [[cell.strip() for cell in row] for row in rows if any(cell.strip() for cell in row)]


def name_from(website: str) -> str:
    host = re.sub(r"^(?:https?://)?(?:www\.)?", "", website, flags=re.IGNORECASE).split("/")[0].split(":")[0]
    return host.rsplit(".", 1)[0].replace("-", " ").title()


def _blank() -> dict:
    return {"name": "", "website": "", "trade": "", "reviews": 0, "years": 0}


def _header(row: list[str]) -> dict[int, str]:
    found = {}
    for i, cell in enumerate(row):
        for field, names in _NAMES.items():
            if cell.lower() in names and field not in found.values():
                found[i] = field
    return found if "name" in found.values() or "website" in found.values() else {}


def _by_header(row: list[str], header: dict[int, str]) -> dict:
    item = _blank()
    for i, field in header.items():
        if i < len(row):
            item[field] = number(row[i]) if field in ("reviews", "years") else row[i][:200]
    if _NO_SITE.match(item["website"]):
        item["website"] = ""
    return item


def _by_shape(row: list[str]) -> dict:
    item = _blank()
    for cell in row:
        if not item["website"] and _ADDRESS.match(cell):
            item["website"] = cell[:200]
        elif not item["name"]:
            item["name"] = cell[:200]
        elif not item["trade"] and not re.search(r"\d", cell):
            item["trade"] = cell[:200]
    return item
