import socket

import httpx
import pytest

from doorway import reader
from doorway.reader import CannotRead, SiteGone, clean_url, read


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(reader, "WAIT", 0)
    places = {"shop.example": "93.184.216.34", "inside.example": "10.0.0.5", "localhost.example": "127.0.0.1",
              "mapped.example": "::ffff:127.0.0.1"}

    def look_up(host, *a, **k):
        address = places.get(host, host if host.replace(".", "").isdigit() else None)
        if not address:
            raise socket.gaierror()
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", look_up)


def web(pages):
    """A pretend internet: "scheme://host/path" -> (status, headers, body)."""
    asked = []

    def answer(request):
        assert reader.is_public_ip(request.url.host), "connects to the checked address, not the name"
        url = str(request.url.copy_with(host=request.headers["host"]))
        asked.append(url)
        found = pages.get(url)
        if found is None:
            return httpx.Response(404)
        if isinstance(found, Exception):
            raise found
        return httpx.Response(found[0], headers=found[1], text=found[2])
    client = httpx.Client(transport=httpx.MockTransport(answer))
    client.asked = asked
    return client


HTML = {"content-type": "text/html"}


def test_reads_a_page_and_follows_a_redirect():
    http = web({"https://shop.example": (301, {"location": "/home"}, ""),
                "https://shop.example/home": (200, HTML | {"last-modified": "Tue, 03 Mar 2015 10:00:00 GMT"}, "hi")})
    page = read("shop.example", http)
    assert (page.url, page.html, page.last_modified) == ("https://shop.example/home", "hi", 2015)


def test_falls_back_to_http_for_sites_with_no_https():
    http = web({"https://shop.example/robots.txt": httpx.ConnectError("no"), "https://shop.example": httpx.ConnectError("no"),
                "http://shop.example": (200, HTML, "old")})
    assert read("shop.example", http).url == "http://shop.example"


@pytest.mark.parametrize("url", ["http://inside.example", "http://localhost.example", "http://mapped.example",
                                 "http://127.0.0.1", "http://169.254.169.254/latest", "http://192.168.1.1"])
def test_never_reads_the_local_network(url):
    http = web({})
    with pytest.raises(CannotRead):
        read(url, http)
    assert http.asked == []


def test_a_redirect_cannot_sneak_inside():
    http = web({"https://shop.example": (302, {"location": "http://inside.example/admin"}, "")})
    with pytest.raises(CannotRead, match="public internet"):
        read("shop.example", http)
    assert not any("inside" in a for a in http.asked)


def test_obeys_robots():
    http = web({"https://shop.example/robots.txt": (200, {"content-type": "text/plain"}, "User-agent: *\nDisallow: /"),
                "https://shop.example": (200, HTML, "hi")})
    with pytest.raises(CannotRead, match="robots"):
        read("shop.example", http)
    assert http.asked == ["https://shop.example/robots.txt"]


@pytest.mark.parametrize("status,error", [(404, SiteGone), (403, CannotRead), (500, CannotRead)])
def test_errors(status, error):
    with pytest.raises(error):
        read("shop.example", web({"https://shop.example": (status, HTML, "")}))


def test_a_loop_and_a_huge_page_end():
    with pytest.raises(CannotRead, match="loop"):
        read("shop.example", web({"https://shop.example": (302, {"location": "https://shop.example"}, "")}))
    assert len(read("shop.example", web({"https://shop.example": (200, HTML, "x" * 5_000_000)})).html) == reader.MAX_BYTES


@pytest.mark.parametrize("text", ["", "hello", "javascript:alert(1)", "file:///etc/passwd", "https://a b.com", "http://u:p@shop.example", "http://[bad"])
def test_not_a_web_address(text):
    with pytest.raises(CannotRead):
        clean_url(text)


def test_obeys_the_robots_txt_of_the_site_it_is_sent_on_to():
    http = web({"https://shop.example": (301, {"location": "https://93.184.216.34/"}, ""),
                "https://93.184.216.34/robots.txt": (200, {}, "User-agent: *\nDisallow: /"),
                "https://93.184.216.34/": (200, HTML, "hi")})
    with pytest.raises(CannotRead, match=r"robots\.txt"):
        read("shop.example", http)
    assert "https://93.184.216.34/" not in http.asked


def test_gives_up_on_a_site_that_drips(monkeypatch):
    monkeypatch.setattr(reader, "MAX_SECONDS", -1)
    with pytest.raises(CannotRead, match="too long"):
        read("shop.example", web({"https://shop.example": (200, HTML, "hi")}))


@pytest.mark.parametrize("address,public", [("8.8.8.8", True), ("64:ff9b::808:808", True), ("64:ff9b::a00:1", False),
                                            ("::ffff:10.0.0.1", False), ("100.64.0.1", False), ("fd00::1", False)])
def test_what_counts_as_public(address, public):
    assert reader.is_public_ip(address) is public
