import time
from datetime import date

import pytest

from doorway.checks import (
    Page,
    about_link,
    check,
    copyright_year,
    gone,
    no_website,
    unread,
    years_open,
)

TODAY = date(2026, 12, 31)
FILL = "<p>We fix roofs for homes across the county. Call us for a free visit any weekday morning.</p>"
MODERN = ('<html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body>'
          '%s<a href="tel:3055550100">Call</a><form></form><footer>&copy; 2009-2026 Example Roofs</footer></body></html>')


def codes(html, url="https://example.com", **kw):
    return {f.code for f in check(url, html, today=TODAY, **kw).findings}


@pytest.mark.parametrize("text,years", [
    ("Serving families for over 30 years", 30), ("Est. 1978", 48), ("Established: 1985", 41),
    ("Serving Example County since 2001", 25), ("Desde el 2001", 25), ("25 years of experience", 25),
    ("40 years of tradition", 40), ("23 years of wholesale and retail experience", 23), ("Abiertos por más de 15 años", 15),
    ("Protected since 2001 by Copyscape", 0), ("50 year warranty", 0), ("over 25 years warranty", 0),
    ("100 years combined experience", 0), ("90 years of combined experience", 0), ("12 years old. Great service", 0), ("I'm 45 years old", 0), ("Maria, customer since 1999", 0)])
def test_years_open(text, years):
    assert years_open(Page(f"<body><p>{text}</p></body>"), 2026)[0] == years


def test_words_inside_scripts_do_not_count():
    page = MODERN % (FILL + '<script>var x = "since 1950, 900 reviews, 12 locations"</script>')
    assert check("https://example.com", page, today=TODAY).established == 1


@pytest.mark.parametrize("text,year", [
    ("© 2009-2026 A", 2026), ("Copyright 2014 A", 2014), ("(c) 2012 A", 2012), ("Since 1990", 0),
    ("Copyright © A. All rights reserved 2016", 0), ("© A Company 2017", 2017)])
def test_copyright_year(text, year):
    assert copyright_year(text, 2026) == year


def test_a_modern_site_scores_zero():
    tag = '<script src="https://www.googletagmanager.com/gtag/js?id=G-ABCDEF1234"></script>'
    links = "".join(f'<a href="/service-{n}">Service {n}</a>' for n in range(25))
    result = check("https://example.com", MODERN % (FILL + tag + links), today=TODAY)
    assert (result.outdated, result.problem) == (0, "")


def test_an_old_site_scores_high_and_says_why():
    html = ('<html><head><meta content="Microsoft FrontPage 4.0" name="GENERATOR"></head><body>'
            f'<table><tr><td><table><tr><td><table><tr><td><font>Hi</font>{FILL}</td></tr></table></td></tr>'
            '</table></td></tr></table>&#169; 2011</body></html>')
    result = check("http://example.com", html, today=TODAY)
    assert result.outdated == 5
    assert {"phones", "https", "old_tool", "old_code", "copyright"} <= {f.code for f in result.findings}
    assert all(f.title and f.seen for f in result.findings)


def test_listing_numbers_count_and_are_credited():
    result = check("https://example.com", MODERN % FILL, reviews=450, years=12, today=TODAY)
    assert result.established == 4
    assert "You entered this number" in [f.seen for f in result.findings]


@pytest.mark.parametrize("html", [
    "<body></body>", "<title>Just a moment...</title><body>Checking your browser before you continue to the site, please wait a few seconds</body>"])
def test_pages_that_cannot_be_judged_get_no_outdated_score(html):
    result = check("https://example.com", html, today=TODAY)
    assert result.problem and result.outdated == 0


def test_dead_analytics_only_without_a_working_tag():
    old = MODERN % (FILL + "<script>ga('create','UA-1234567-1')</script>")
    assert "dead_analytics" in codes(old)
    assert "dead_analytics" not in codes(old.replace("</script>", ";gtag('config','G-ABCDEF1234')</script>"))


def test_php_error_on_the_page():
    assert "unfinished" in codes(MODERN % (FILL + "<p>Warning: Undefined variable $x in /home/a/index.php on line 12</p>"))


def test_missing_clues_never_zero_a_business():
    html = "<body><center><font>Hi</font></center>" + FILL + "&copy; 2010</body>"
    result = check("http://example.com", html, today=TODAY)
    assert result.established == 1 and result.score == result.outdated > 0


def test_catering_to_is_not_catering():
    assert "big_jobs" not in codes(MODERN % (FILL + "<p>Catering to all makes and models</p>"))
    assert "big_jobs" in codes(MODERN % (FILL + "<p>Ask about our catering menu</p>"))


def test_a_scale_only_phone_setting_is_fine_but_a_fixed_width_is_not():
    page = MODERN % FILL
    assert "phones" not in codes(page.replace("width=device-width, initial-scale=1", "initial-scale=1"))
    assert "phones" in codes(page.replace("width=device-width, initial-scale=1", "width=1024"))


def test_a_hacked_page_is_flagged_not_scored():
    result = check("https://example.com", MODERN % (FILL + "<p>slot gacor, judi online, togel, casino online</p>"), today=TODAY)
    assert "hacked" in result.problem and result.outdated == 0


def test_tiny_untracked_site_gets_small_points():
    assert {"thin", "no_tracking"} <= codes(MODERN % (FILL + '<a href="/about">About</a>'))
    assert "no_tracking" not in codes(MODERN % (FILL + "<script src='https://www.googletagmanager.com/gtm.js'></script>"))


def test_a_parked_or_missing_site_counts_as_fully_outdated():
    parked = "<body>This domain is registered, but may still be available. Search for your next domain name with us today.</body>"
    assert check("https://example.com", parked, today=TODAY).outdated == 5
    assert no_website(reviews=400).score == 15 and gone().outdated == 5


def test_an_unread_site_keeps_only_what_the_user_typed():
    result = unread("Too slow", reviews=150)
    assert (result.established, result.outdated, result.problem) == (2, 0, "Too slow")


def test_one_small_clue_does_not_count_alone():
    busy = "".join(f'<a href="/{n}">Page {n}</a>' for n in range(25))
    modern = (MODERN % (FILL + busy)).replace('<a href="tel:3055550100">Call</a>', "")
    tracked = modern.replace("<body>", "<body><script src='https://www.googletagmanager.com/gtm.js'></script>")
    result = check("https://example.com", tracked, today=TODAY)
    assert result.outdated == 0 and "no_tap_to_call" in {f.code for f in result.findings}
    assert check("https://example.com", modern.replace("2026", "2020"), today=TODAY).outdated == 3
    assert check("https://example.com", modern, today=TODAY).outdated == 1


@pytest.mark.parametrize("html,link", [
    ('<a href="/services">Services</a><a href="/about-us">Who we are</a>', "https://example.com/about-us"),
    ('<a href="p2.html">Our story</a>', "https://example.com/p2.html"),
    ('<a href="#about">About</a>', ""), ('<a href="https://other.example/about">About</a>', ""),
    ('<p>Since 1980</p><a href="/about">About</a>', "")])
def test_about_link(html, link):
    assert about_link("https://example.com/", f"<body>{html}</body>") == link


def test_a_hostile_page_cannot_stall_a_check():
    started = time.monotonic()
    check("https://example.com", "<!--" * 250_000)
    assert time.monotonic() - started < 10


def test_comments_are_skipped_but_notes_to_old_browsers_are_not():
    assert Page("<p>A<!-- jquery-1.4 --><!--[if lt IE 9]>x<![endif]-->B<!-- open").low == (
        "<p>a<!--[if lt ie 9]>x<![endif]-->b<!-- open")
