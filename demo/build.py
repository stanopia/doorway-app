"""Build the live demo into demo/dist: plain files that any static host can serve.

    python demo/build.py            # use the photos already in demo/photos
    python demo/build.py --photos   # take them again (needs the "photos" extra)
    python demo/build.py --address=https://example.com/   # where it will live, for link previews
"""

import hashlib
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import sites
from jinja2 import Environment, FileSystemLoader

from doorway import checks

DIST = HERE / "dist"
REPO = "https://github.com/stanopia/doorway-app"
TODAY = date(2026, 12, 31)  # fixed, so the demo's scores never drift
VISITS = {
    "Peppertree Vet": [{"id": 1, "ago": 2, "outcome": "interested", "spoke_to": "the office manager", "notes": "Wants prices by email."}],
    "Northside Glass": [{"id": 2, "ago": 5, "outcome": "closed", "spoke_to": "", "notes": "Opens at 10."}],
}
BANNER = ('<div style="position:sticky;top:0;z-index:9;padding:10px 16px;background:#14213d;color:#fff;font:15px system-ui;text-align:center">'
          'An invented homepage for the Doorway demo. <a style="color:#ffd66b" href="../index.html">Back to the street</a></div>')


def build(photos: bool = False, live_at: str = "") -> None:
    shutil.rmtree(DIST, ignore_errors=True)
    (DIST / "sites").mkdir(parents=True)
    shutil.copytree(ROOT / "doorway" / "static", DIST / "static", ignore=shutil.ignore_patterns("account.js"))
    pages = {}
    groups = []
    for start, group in ((0, sites.BUSINESSES), (len(sites.BUSINESSES), sites.SPARES)):
        out = []
        for number, business in enumerate(group, start):
            address, html = sites.page(business, number)
            slug = sites.slug(business[0])
            shown = business[2] in ("plain", "sharp")  # these pages state their own review count
            reviews = 0 if shown else business[5]
            result = checks.check(address, html, reviews, today=TODAY)
            assert not result.problem, business[0]
            pages[slug] = re.sub(r"<script src=.*?</script>", "", html)  # nothing real to load
            out.append({
                "name": business[0], "trade": business[1], "website": address, "preview": f"sites/{slug}.html",
                "photo": f"photos/{slug}.jpg", "reviews": reviews, "years": 0, "state": "checked", "problem": "",
                "code_outdated": result.outdated, "checked_on": "", "ai_score": None, "ai_reasons": [], "ai_note": "",
                "findings": [vars(f) for f in sorted(result.findings, key=lambda f: -f.points)
                             if not (f.code == "reviews" and reviews)],
                "visits": VISITS.get(business[0], []),
            })
            print(f"{result.score:>2}  {result.established} x {result.outdated}  {business[0]}")
        groups.append(out)
    for slug, html in pages.items():
        where = html.index(">", html.index("<body")) + 1
        (DIST / "sites" / f"{slug}.html").write_text(html[:where] + BANNER + html[where:], encoding="utf-8")
    if photos:
        take_photos(pages)
    shutil.copytree(HERE / "photos", DIST / "photos")

    data = [json.dumps(g, ensure_ascii=False) for g in groups]
    version = hashlib.sha256("".join(data).encode()).hexdigest()[:8]
    (DIST / "static" / "data.js").write_text(
        f"export const version = '{version}';\nexport const businesses = {data[0]};\nexport const spares = {data[1]};\n", encoding="utf-8")
    for script in ("api.js", "checks.js"):
        shutil.copy(HERE / script, DIST / "static" / script)
    env = Environment(loader=FileSystemLoader(ROOT / "doorway" / "templates"), autoescape=True)
    sample = "\n".join(f"{b['name']}, {b['website'].split('://')[1]}" for b in groups[1])
    (DIST / "index.html").write_text(env.get_template("index.html").render(
        demo=True, repo=REPO, sample_list=sample, address=live_at), encoding="utf-8")


def make_ready_for_the_web() -> None:
    shutil.copy(ROOT / "docs" / "share.png", DIST / "static" / "share.png")
    # Cloudflare reads this file. The invented shops shouldn't turn up in searches.
    (DIST / "_headers").write_text(
        "/*\n  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'\n  X-Content-Type-Options: nosniff\n"
        "/sites/*\n  ! Content-Security-Policy\n  X-Robots-Tag: noindex\n", encoding="utf-8")


def take_photos(pages: dict[str, str]) -> None:
    from playwright.sync_api import sync_playwright
    (HERE / "photos").mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=0.5)
        for slug, html in pages.items():
            page.set_content(html)
            page.screenshot(path=HERE / "photos" / f"{slug}.jpg", type="jpeg", quality=80)
        browser.close()


if __name__ == "__main__":
    live_at = next((a.split("=", 1)[1].rstrip("/") + "/" for a in sys.argv if a.startswith("--address=")), "")
    build("--photos" in sys.argv, live_at)
    if live_at:
        make_ready_for_the_web()
