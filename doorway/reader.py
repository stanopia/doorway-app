"""Fetch one homepage politely and safely.

Politely: obeys robots.txt, says who it is, and waits a second between requests
to the same site. Safely: a web address comes from whoever is typing, so every
hop is checked to make sure it leads to the public internet and not to this
computer or the network it sits on.
"""

import ipaddress
import re
import socket
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

AGENT = "DoorwayBot/2.0"
MAX_BYTES = 3 * 1024 * 1024
MAX_HOPS = 5
MAX_SECONDS = 40  # for one page, so a site that drips out bytes can't hold a check open
WAIT = 1.0

_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_last_request: dict[str, float] = {}


class CannotRead(Exception):
    """The page couldn't be read. The message is written for the user."""


class NoAnswer(CannotRead):
    """Nothing is listening there."""


class SiteGone(CannotRead):
    """The address answers, but the homepage doesn't exist any more."""


@dataclass(frozen=True)
class Homepage:
    url: str  # where the visitor ends up
    html: str
    last_modified: int | None


def clean_url(text: str) -> str:
    """"example.com" becomes "https://example.com". Raises CannotRead if it isn't a web address."""
    text = text.strip()
    if text and "://" not in text:
        text = "https://" + text
    try:
        parts = urlsplit(text)
        host, _ = parts.hostname or "", parts.port
    except ValueError:
        host = ""
        parts = None
    if not parts or parts.scheme not in ("http", "https") or "." not in host or re.search(r"\s", text) or parts.username:
        raise CannotRead("That doesn't look like a web address.")
    return text


def public_address(host: str) -> str:
    """An address for this name, or "" unless every address it has is on the public internet."""
    try:
        found = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise CannotRead("There's no website at that address.") from None
    addresses = [info[4][0] for info in found]
    if not addresses or not all(is_public_ip(a) for a in addresses):
        return ""
    return min(addresses, key=lambda a: ":" in a)  # not every network has IPv6


def is_public_ip(text: str) -> bool:
    address = ipaddress.ip_address(text.split("%")[0])
    address = getattr(address, "ipv4_mapped", None) or address
    if address in _NAT64:  # some networks turn these back into IPv4 addresses
        address = ipaddress.ip_address(int(address) & 0xFFFFFFFF)
    return address.is_global and not address.is_multicast


def read(url: str, client: httpx.Client | None = None) -> Homepage:
    url = clean_url(url)
    http = client or _client()
    try:
        try:
            page, where = _get(http, url, obey=True)
        except NoAnswer:
            if not url.startswith("https://"):
                raise
            page, where = _get(http, "http://" + url[8:], obey=True)  # some old sites have no https at all
        if page.status_code in (401, 403, 429, 503):
            raise CannotRead("The site refused to be read by a tool, so look at it yourself.")
        if page.status_code in (404, 410):
            raise SiteGone("The website is gone (page not found).")
        if page.status_code != 200:
            raise CannotRead(f"The site answered with an error ({page.status_code}).")
        if "html" not in page.headers.get("content-type", "text/html"):
            raise CannotRead("That address isn't a web page.")
        year = re.search(r"\b(20\d\d)\b", page.headers.get("last-modified", ""))
        return Homepage(where, page.text, int(year[1]) if year else None)
    finally:
        if client is None:
            http.close()


def read_extra(url: str, client: httpx.Client | None = None) -> str:
    """One more page of a site, or "" if anything is in the way."""
    http = client or _client()
    try:
        page, _ = _get(http, url, obey=True)
        return page.text if page.status_code == 200 and "html" in page.headers.get("content-type", "") else ""
    except CannotRead:
        return ""
    finally:
        if client is None:
            http.close()


def _client() -> httpx.Client:
    return httpx.Client(timeout=15, trust_env=False,
                        headers={"User-Agent": AGENT, "Accept-Language": "en,es;q=0.8"})


def _get(http: httpx.Client, url: str, obey: bool = False) -> tuple[httpx.Response, str]:
    """Follow redirects by hand, checking each stop before going there. `obey` also
    reads each stop's robots.txt."""
    end = time.monotonic() + MAX_SECONDS
    for _ in range(MAX_HOPS):
        parts = urlsplit(url)
        address = public_address(parts.hostname) if parts.scheme in ("http", "https") and parts.hostname else ""
        if not address:
            raise CannotRead("That address isn't on the public internet.")
        if obey and not _allowed(http, url):
            raise CannotRead("The site's robots.txt asks tools like this to stay out, so look at it yourself.")
        pause = WAIT - (time.monotonic() - _last_request.get(parts.hostname, -WAIT))
        if pause > 0:
            time.sleep(pause)
        try:
            # Connect to the address that was just checked. Looking the name up a second
            # time would let it point somewhere private by then.
            target = httpx.URL(url)
            with http.stream("GET", target.copy_with(host=address), follow_redirects=False,
                             headers={"Host": target.netloc.decode()},
                             extensions={"sni_hostname": target.raw_host.decode()}) as answer:
                body = bytearray()
                if not answer.is_redirect:
                    for chunk in answer.iter_bytes():
                        body += chunk
                        if len(body) > MAX_BYTES:
                            break
                        if time.monotonic() > end:
                            raise CannotRead("The site took too long to answer.")
                headers = {k: v for k, v in answer.headers.items()
                           if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")}
                page = httpx.Response(answer.status_code, headers=headers, content=bytes(body[:MAX_BYTES]))
        except httpx.TimeoutException:
            raise CannotRead("The site took too long to answer.") from None
        except (httpx.HTTPError, httpx.InvalidURL, ValueError):
            raise NoAnswer("Couldn't connect to the site.") from None
        finally:
            _last_request[parts.hostname] = time.monotonic()
        if not (page.is_redirect and page.headers.get("location")):
            return page, url
        url = urljoin(url, page.headers["location"])
    raise CannotRead("The site keeps redirecting in a loop.")


def _allowed(http: httpx.Client, url: str) -> bool:
    parts = urlsplit(url)
    try:
        page, _ = _get(http, f"{parts.scheme}://{parts.netloc}/robots.txt")
    except CannotRead:
        return True  # no rules to read; the page request will say what's wrong
    if page.status_code != 200 or "html" in page.headers.get("content-type", ""):
        return True
    rules = RobotFileParser()
    rules.parse(page.text.splitlines())
    return rules.can_fetch(AGENT, url)
