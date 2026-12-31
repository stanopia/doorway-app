"""Read one homepage and score the business behind it, with no AI.

Two scores: how established the business is (1 to 5) and how outdated its
website is (0 to 5). Established starts at 1 because a missing clue means
"we don't know", not "this is a bad business". Every point comes with a finding
that says what was seen, so a person can check it. Pure functions: nothing here
touches the network.
"""

import json
import re
from dataclasses import dataclass, field, replace
from datetime import date
from urllib.parse import urljoin, urlparse

from selectolax.lexbor import LexborHTMLParser as HTMLParser

MAX_SCORE = 5
ENOUGH = 1  # one small clue proves nothing: plenty of good sites have one


@dataclass(frozen=True)
class Finding:
    side: str      # "established" or "outdated"
    code: str      # stable name, for tests and tuning
    points: float
    title: str
    seen: str      # the evidence, in words a visitor could check


@dataclass
class Result:
    established: int
    outdated: int
    findings: list[Finding] = field(default_factory=list)
    problem: str = ""  # set when the page can't be scored fairly

    @property
    def score(self) -> int:
        """0 to 25. High means a solid business behind a tired website."""
        return self.established * self.outdated

    @property
    def sure(self) -> str:
        """How much the scores rest on, so a thin guess never looks like a fact."""
        if self.problem:
            return "none"
        sides = {f.side for f in self.findings}
        return "good" if len(sides) == 2 and len(self.findings) >= 4 else "some" if self.findings else "none"


def check(url: str, html: str, reviews: int = 0, years: int = 0,
          last_modified: int | None = None, today: date | None = None, about: str = "") -> Result:
    """`reviews` and `years` come from the person (a Google listing, say).
    `last_modified` is the year the server says the page file last changed.
    `about` is the HTML of the About page, if someone fetched it."""
    now = (today or date.today()).year
    page = Page(html)
    established = find_established(page, now, reviews, years)
    if about and not any(f.code == "years" for f in established):
        established += [replace(f, seen=f"About page: {f.seen}")
                        for f in find_established(Page(about), now) if f.code == "years"]
    problem = find_problem(page)
    if problem:
        outdated = []
    elif parked := _PARKED.search(f"{page.title} {page.text[:600]}") if len(page.text) < 4000 else None:
        outdated = [Finding("outdated", "parked", MAX_SCORE, "Parked page, not a website", parked[0])]
    else:
        outdated = weigh(find_outdated(url, page, now, last_modified))
    return Result(_total(established, start=1), _total(outdated), established + outdated, problem)


def no_website(reviews: int = 0, years: int = 0) -> Result:
    """Nothing to read, and nothing is more outdated than no website at all."""
    established = find_established(Page(""), 0, reviews, years)
    missing = Finding("outdated", "no_website", MAX_SCORE, "No website", "You left the website blank")
    return Result(_total(established, start=1), MAX_SCORE, established + [missing])


def gone(reviews: int = 0, years: int = 0) -> Result:
    established = find_established(Page(""), 0, reviews, years)
    return Result(_total(established, start=1), MAX_SCORE, established + [
        Finding("outdated", "gone", MAX_SCORE, "The website is gone", "The address answers with page not found")])


def unread(problem: str, reviews: int = 0, years: int = 0) -> Result:
    """The site couldn't be read, so only the numbers the user typed in count."""
    established = find_established(Page(""), 0, reviews, years)
    return Result(_total(established, start=1), 0, established, problem)


def weigh(findings: list[Finding]) -> list[Finding]:
    """A small clue counts only next to another clue, so a lone one scores 0."""
    if sum(f.points for f in findings) >= ENOUGH:
        return findings
    return [replace(f, points=0) for f in findings]


_ABOUT = re.compile(r"\b(?:about|our[-_ ]?(?:story|history|company)|who[-_ ]we[-_ ]are|history|nosotros|"
                    r"qui[eé]nes[-_ ]somos|historia|acerca)", re.IGNORECASE)


def about_link(url: str, html: str) -> str:
    """The About page, when the homepage doesn't say how long they've been open."""
    page = Page(html)
    if years_open(page, date.today().year)[0]:
        return ""
    for node in page.tree.css("a[href]"):
        link = urljoin(url, (node.attributes.get("href") or "").strip()).split("#")[0]
        there, here = urlparse(link), urlparse(url)
        same_site = there.netloc.removeprefix("www.") == here.netloc.removeprefix("www.")
        if (there.scheme in ("http", "https") and same_site and there.path.strip("/") != here.path.strip("/")
                and (_ABOUT.search(there.path) or _ABOUT.match(node.text().strip()))):
            return link
    return ""


def _total(findings: list[Finding], start: int = 0) -> int:
    return min(MAX_SCORE, int(start + sum(f.points for f in findings) + 0.5))


class Page:
    """The page parsed once. `text` holds only words a visitor could read."""

    def __init__(self, html: str):
        self.html = html
        # Commented-out code doesn't run, except the old notes to Internet Explorer.
        self.low = _without_comments(html).lower()
        self.tree = HTMLParser(html)
        self.data = _json_ld(self.tree)
        readable = HTMLParser(html)
        for node in readable.css("script, style, noscript, template"):
            node.decompose()
        words = readable.body.text(separator=" ") if readable.body else ""
        # Some old sites show their words as pictures; the words are in alt="".
        alts = [n.attributes.get("alt") or "" for n in readable.css("img[alt], area[alt]")]
        title = readable.css_first("title")
        self.title = " ".join(title.text().split()) if title else ""
        self.text = " ".join(" ".join([words, *alts]).split())
        self.links = [(n.attributes.get("href") or "").strip() for n in self.tree.css("a[href]")]

    def meta(self, name: str) -> str:
        for node in self.tree.css("meta"):
            if (node.attributes.get("name") or "").lower() == name:
                return node.attributes.get("content") or ""
        return ""


def _without_comments(html: str) -> str:
    """One pass with no regex, because a page of nothing but "<!--" can stall one for hours."""
    kept, at = [], 0
    while (start := html.find("<!--", at)) >= 0:
        end = html.find("-->", start + 4)
        if end < 0:
            break
        kept.append(html[at:end + 3] if html.startswith("[if", start + 4) else html[at:start])
        at = end + 3
    return "".join(kept) + html[at:]


def _json_ld(tree) -> list[dict]:
    """The business facts many sites publish for search engines."""
    found, todo = [], []
    for node in tree.css('script[type="application/ld+json"]'):
        try:
            todo.append(json.loads(node.text() or ""))
        except ValueError:
            continue
    while todo:
        item = todo.pop()
        if isinstance(item, dict):
            found.append(item)
            todo.extend(item.values())
        elif isinstance(item, list):
            todo.extend(item)
    return found


# -- can the page be judged at all? ------------------------------------------

_PARKED = re.compile(
    r"domain (?:is|may be|name is) (?:registered|for sale|parked)|buy this domain|"
    r"this domain is registered|parked (?:free|domain)|website coming soon", re.IGNORECASE)
_BOT_WALL = re.compile(
    r"checking your browser|verify (?:that )?you are (?:a )?human|just a moment\.\.\.|"
    r"enable javascript and cookies to continue|attention required", re.IGNORECASE)


_GAMBLING = re.compile(r"\b(?:slot gacor|situs (?:slot|judi)|judi online|togel|casino online|online casino|"
                       r"toto slot|bandar (?:slot|bola))\b", re.IGNORECASE)


NO_TEXT = "The page has almost no readable text, so look at it yourself."


def find_problem(page: Page) -> str:
    head = f"{page.title} {page.text[:600]}"
    if len(_GAMBLING.findall(f"{page.title} {page.text}")) >= 3:
        return "The page is full of gambling words. The site may have been hacked, so open it with care."
    if _BOT_WALL.search(head) and len(page.text) < 1500:
        return "The site blocked the check, so look at it yourself."
    if len(page.text) < 80:
        return NO_TEXT
    return ""


# -- established -------------------------------------------------------------

_YEAR = r"((?:18|19|20)\d\d)"
_SINCE = re.compile(
    r"\b(?:since|est(?:\.|ablished)?(?: in)?:?|founded(?: in)?|in business since|opened in|"
    r"serving [\w ,.'-]{2,40} since|desde(?: el)?|fundad[oa] en)\s+" + _YEAR + r"\b", re.IGNORECASE)
# "since 2001" in these is about something other than the business.
_NOT_THE_BUSINESS = re.compile(
    r"copyscape|dmca|member|accredited|licensed|certified|customer|client|reviewer|homeowner", re.IGNORECASE)
_YEARS = re.compile(
    r"\b(\d{1,3})\s*\+?\s*(?:years?|yrs?\.?|años)\s*"
    r"(?:(?:(?:of|de|in)\s+)?(?:(?!combined|old\b)[\w&-]+\s+){0,3}?"
    r"(experien\w+|business|service|serving|tradition|excellence|trusted|combined|en el negocio))?", re.IGNORECASE)
_OVER_YEARS = re.compile(
    r"\b(?:over|more than|for|nearly|almost|past|last|más de|por)\s+(?:the\s+)?(?:past\s+|last\s+)?"
    r"(\d{1,3})\s*\+?\s*(?:years|años)\b(?!\s+old|\s+(?:limited\s+)?warranty|\s+guarantee)", re.IGNORECASE)


def years_open(page: Page, now: int) -> tuple[int, str]:
    """(years, the words that say so), or (0, "")."""
    best, seen = 0, ""
    for item in page.data:
        m = re.match(_YEAR, str(item.get("foundingDate") or ""))
        if m and 0 < now - int(m[1]) <= 200:
            best, seen = now - int(m[1]), f"Founded in {m[1]}, in the page's business details"
    for m in _SINCE.finditer(page.text):
        years = now - int(m[1])
        around = page.text[max(0, m.start() - 40):m.end() + 40]
        if best < years <= 200 and not _NOT_THE_BUSINESS.search(around):
            best, seen = years, _quote(page.text, m)
    if best:
        return best, seen
    for pattern in (_OVER_YEARS, _YEARS):
        for m in pattern.finditer(page.text):
            years = int(m[1])
            if pattern is _YEARS and (not m[2] or m[2].lower() == "combined"):
                continue
            after = page.text[m.end():m.end() + 25].lower()
            if best < years <= 150 and "combined" not in after:
                best, seen = years, _quote(page.text, m)
    return best, seen


_REVIEWS = re.compile(
    r"\b(\d{1,3}(?:,\d{3})+|\d{2,5})\s*\+?\s*(?:verified\s+|google\s+|five[- ]star\s+|5[- ]star\s+|"
    r"customer\s+|happy\s+)*(?:reviews|reseñas|opiniones)\b", re.IGNORECASE)
_LOCATIONS = re.compile(r"\b(\d{1,2})\s+(?:convenient\s+|local\s+|area\s+)?(?:locations|sucursales)\b", re.IGNORECASE)


def review_count(page: Page) -> int:
    counts = [int(m[1].replace(",", "")) for m in _REVIEWS.finditer(page.text)]
    for item in page.data:
        rating = item.get("aggregateRating")
        if isinstance(rating, dict):
            for key in ("reviewCount", "ratingCount"):
                digits = re.sub(r"\D", "", str(rating.get(key) or ""))
                counts.append(int(digits[:7]) if digits else 0)
    return max(counts, default=0)


def find_established(page: Page, now: int, reviews: int = 0, years: int = 0) -> list[Finding]:
    found = []

    def add(code, points, title, seen):
        found.append(Finding("established", code, points, title, seen))

    site_years, seen = years_open(page, now)
    if years > site_years:
        site_years, seen = years, f"You entered {years} years"
    if site_years >= 10:
        add("years", 2 if site_years >= 20 else 1, f"Open about {site_years} years", seen)

    on_site = review_count(page)
    count = max(on_site, reviews)
    if count >= 100:
        add("reviews", 2 if count >= 300 else 1, f"{count:,} reviews",
            "Shown on the site" if on_site >= reviews else "You entered this number")

    places = max((int(m[1]) for m in _LOCATIONS.finditer(page.text)), default=0)
    if places >= 3:
        add("locations", 1, f"{places} locations", "The page says so")

    ads = [name for name, marks in {
        "Meta": ("connect.facebook.net", "facebook.com/tr"),
        "Google Ads": ("googleadservices.com", "google_conversion_id", "gtag/js?id=aw-"),
    }.items() if any(mark in page.low for mark in marks)]
    if ads:
        add("ads", 1, "Set up to pay for ads", f"{' and '.join(ads)} ad tracking on the page")

    m = re.search(r"\b(wholesale|al por mayor|catering(?! to\b)|commercial (?:and|&) residential|"
                  r"residential (?:and|&) commercial)\b", page.text, re.IGNORECASE)
    if m:
        add("big_jobs", 0.5, "Takes bigger orders or jobs", _quote(page.text, m))
    return found


# -- outdated ----------------------------------------------------------------

_OLD_TOOLS = ("frontpage", "golive", "iweb", "netscape", "microsoft word", "dreamweaver", "publisher",
              "web page maker", "coffeecup", "homestead", "muse", "yahoo! sitebuilder", "netobjects")
_COPYRIGHT = re.compile(r"(?:©|\(c\)|\bcopyright\b)[^.|]{0,60}", re.IGNORECASE)


_TRACKING = re.compile(
    r"gtag/js|googletagmanager|gtm-[a-z0-9]{5}|google-analytics|connect\.facebook\.net|clarity\.ms|hotjar|"
    r"plausible\.io|matomo|hs-scripts|analytics\.tiktok|stats\.wp\.com|callrail|\bg-[a-z0-9]{10}\b")


def copyright_year(text: str, now: int) -> int:
    """The newest year in any copyright line, so "2009-2026" counts as 2026."""
    years = [int(y) for line in _COPYRIGHT.findall(text) for y in re.findall(r"\b(?:19|20)\d\d\b", line)]
    return max((y for y in years if y <= now + 1), default=0)


def find_outdated(url: str, page: Page, now: int, last_modified: int | None = None) -> list[Finding]:
    found = []

    def add(code, points, title, seen):
        found.append(Finding("outdated", code, points, title, seen))

    viewport = page.meta("viewport").replace(" ", "").lower()
    if not viewport:
        add("phones", 2, "Not built for phones", "No phone layout setting on the page")
    elif re.search(r"width=\d", viewport):
        add("phones", 1.5, "Not built for phones", f"Fixed to a set width ({viewport[:40]})")

    if urlparse(url).scheme != "https":
        add("https", 1, "Not secure", "The address starts with http, so browsers warn visitors")

    generator = page.meta("generator")
    tool = next((t for t in _OLD_TOOLS if t in generator.lower()), "")
    if tool:
        add("old_tool", 2, "Made with a discontinued or very old tool", f"The page names {generator[:50].strip()}")

    old_tags = [t for t in ("font", "center", "marquee", "frameset", "blink", "applet") if page.tree.css_first(t)]
    nested = len(page.tree.css("table table"))
    if old_tags or nested >= 2 or re.search(r"\.swf\b", page.low):
        what = ", ".join(f"<{t}>" for t in old_tags) or ("tables inside tables" if nested >= 2 else "Flash")
        # One leftover <center> also shows up on newer sites, so alone it counts for little.
        add("old_code", 2 if nested >= 2 or len(old_tags) >= 2 else 0.5, "Built the way sites were before 2010",
            f"Uses {what}")

    year = copyright_year(page.text, now)
    if year and now - year >= 2:
        add("copyright", 2 if now - year >= 5 else 1, "Old copyright date", f"The page still says {year}")
    elif last_modified and now - last_modified >= 5:
        add("untouched", 1.5, "Not updated in years", f"The page file last changed in {last_modified}")

    m = re.search(r"jquery[/.\-@]*(?:min\.js\?ver=)?(1\.\d+)(?:\.\d+)?", page.low)
    if m:
        add("old_scripts", 1, "Runs on very old code", f"Loads jQuery {m[1]}, from 2016 or earlier")
    elif "html5shiv" in page.low or "<!--[if lt ie" in page.low:
        add("old_scripts", 0.5, "Built for browsers nobody uses", "Has special code for old Internet Explorer")

    if re.search(r"['\"]ua-\d{4,10}-\d{1,3}['\"]", page.low) and not re.search(r"\bg-[a-z0-9]{8,12}\b|gtm-", page.low):
        add("dead_analytics", 1, "Visitor counter stopped working", "Its Google Analytics tag was shut off in 2023")

    if re.search(r"plus\.google\.com", page.low):
        add("google_plus", 0.5, "Links to a dead network", "Links to Google+, which closed in 2019")

    m = re.search(r"lorem ipsum|under construction|just another wordpress site|(?:fatal error|warning|notice|deprecated): .{5,200}? on line \d+|"
                  r"add your (?:text|content) here|this is a paragraph\. click", page.text, re.IGNORECASE)
    if m:
        add("unfinished", 1.5, "Unfinished or broken text on the page", _quote(page.text, m))

    if not any(h.lower().startswith("tel:") for h in page.links) and "tel:" not in page.low:
        add("no_tap_to_call", 0.5, "No tap-to-call phone number", "Phone visitors can't call with one tap")

    if len(page.links) and len(set(page.links)) <= 20 and len(page.text.split()) < 700:
        add("thin", 1, "Very small site", f"The homepage has {len(page.text.split())} words and "
            f"{len(set(page.links))} different links")

    if not _TRACKING.search(page.low):
        add("no_tracking", 0.5, "Nobody seems to be measuring visits", "No common visitor counter or ad tag on the page")

    contact = page.tree.css_first("form") or any(h.lower().startswith("mailto:") for h in page.links)
    if not contact and not re.search(r"\b(?:book|order|schedule|contact|quote|appointment)", page.text, re.IGNORECASE):
        add("no_contact", 0.5, "No way to write or book online", "No form, email link or booking button found")
    return found


def _quote(text: str, match: re.Match) -> str:
    """A short quote around a match, cut at word edges."""
    start, end = max(0, match.start() - 25), min(len(text), match.end() + 25)
    piece = text[start:end]
    if start:
        piece = piece.split(" ", 1)[-1]
    if end < len(text):
        piece = piece.rsplit(" ", 1)[0]
    return f"\u201c{piece.strip()}\u201d"
