"""Optional: photograph a homepage, for you and for the AI look. Needs an extra:

    pip install -e ".[photos]" && playwright install chromium
"""

from dataclasses import dataclass
from urllib.parse import urlsplit

from doorway import reader

SIZE = {"width": 1280, "height": 900}


class NoPhoto(Exception):
    """No photo this time. The message is written for the user."""


@dataclass(frozen=True)
class Photo:
    image: bytes
    html: str  # the page after its scripts ran


def available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return True


def take(url: str) -> Photo:
    if not available():
        raise NoPhoto("Photos need one more install. The README shows how.")
    from playwright.sync_api import Error, sync_playwright

    known: dict[str, bool] = {}

    def guard(route):
        """A page can ask the browser to load anything, so keep it off the local network."""
        parts = urlsplit(route.request.url)
        if parts.scheme in ("data", "blob"):
            return route.continue_()
        host = parts.hostname or ""
        if host not in known:
            try:
                known[host] = parts.scheme in ("http", "https") and bool(reader.public_address(host))
            except reader.CannotRead:
                known[host] = False
        return route.continue_() if known[host] else route.abort()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page(viewport=SIZE, service_workers="block")
                page.route("**/*", guard)
                answers = []
                page.on("response", answers.append)
                page.goto(url, wait_until="load", timeout=30_000)
                page.wait_for_timeout(2500)  # let sliders and fade-ins settle
                # The browser looks names up itself, so check where it really went.
                for answer in answers:
                    where = answer.server_addr()
                    if where and not reader.is_public_ip(where["ipAddress"].strip("[]")):
                        raise NoPhoto("The site led to a private address, so its photo was thrown away.")
                return Photo(page.screenshot(type="jpeg", quality=75), page.content())
            finally:
                browser.close()
    except Error:
        raise NoPhoto("Couldn't take a photo of the site.") from None
