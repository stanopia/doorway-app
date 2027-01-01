# Doorway: website checks
# Author: Stanislas Dubernard
# Based on CS50 Lecture 6 (loops, lists, strings) and Lecture 8 (HTML)

from datetime import date

# Programs people used to make websites long ago
OLD_BUILDERS = ["iweb", "frontpage", "golive", "netscape", "microsoft word"]

# Words that come before the year a business opened, in English and Spanish
OPENING_WORDS = [
    "since", "established", "established in",
    "desde", "desde el", "fundado en", "fundada en"
]


def get_text(html):
    """Return the words on a page, including the words that describe images"""
    text = ""
    inside_tag = False
    for c in html:
        if c == "<":
            inside_tag = True
        elif c == ">":
            inside_tag = False
            text += " "
        elif not inside_tag:
            text += c

    # Some old websites show their words as images, with the words in alt="..."
    for part in html.split('alt="')[1:]:
        text += " " + part.split('"')[0]

    # Some symbols are written as entities in HTML
    text = text.replace("&copy;", "©")
    text = text.replace("&ntilde;", "ñ")
    text = text.replace("&nbsp;", " ")

    return " ".join(text.split())


def number_before(text, phrases):
    """Find the biggest number before any phrase, like 250 in "250 reviews" """
    biggest = 0
    for phrase in phrases:
        # Cut the text at each phrase, so each piece ends just before one
        for piece in text.split(" " + phrase)[:-1]:
            # Get the last word, and turn "1,250+" into "1250"
            last_word = piece.split(" ")[-1]
            last_word = last_word.replace(",", "").strip("+(.")
            try:
                biggest = max(biggest, int(last_word))
            except ValueError:
                pass  # not a number
    return biggest


def years_open(text):
    """Work out how long a business has been open, in English or Spanish"""
    this_year = date.today().year

    # Look for a year, like "since 2001"
    for year in range(1900, this_year + 1):
        for word in OPENING_WORDS:
            if f"{word} {year}" in text:
                return this_year - year

    # Otherwise look for a number of years, like "25 years in business"
    return number_before(text, ["years in business", "years of experience", "años de experiencia"])


def copyright_year(text):
    """Find the year next to the copyright symbol, or 0 if there is none"""
    latest = 0
    if "©" in text:
        # Only look at the 30 characters after the symbol
        notice = text.split("©")[-1][:30]
        for year in range(1995, date.today().year + 1):
            if str(year) in notice:
                latest = year
    return latest


def old_builder(html):
    """Check the generator tag for an old program"""
    if 'name="generator"' in html:
        generator = html.split('name="generator"')[1][:60]
        for builder in OLD_BUILDERS:
            if builder in generator:
                return builder
    return ""


def find_outdated(url, html, text):
    """Look for signs that the website is old"""
    found = []

    if not url.startswith("https://"):
        found.append("The site is not secure (no HTTPS)")

    # Pages made for phones have width=device-width in the viewport tag
    if "width=device-width" not in html.replace(" ", ""):
        found.append("The site is not set up for phones")

    if "href=\"tel:" not in html:
        found.append("There is no tap-to-call phone link")

    if "<form" not in html and "order online" not in text and "book online" not in text:
        found.append("There is no form and no way to order or book online")

    # An old program or an old copyright year is worth one point, not two
    builder = old_builder(html)
    year = copyright_year(text)
    if builder != "":
        found.append(f"The site was made with an old program ({builder})")
    elif year != 0 and year < date.today().year - 1:
        found.append(f"The copyright notice still says {year}")

    return found


def find_established(text, reviews):
    """Look for signs that the business is doing well"""
    found = []

    # 20 years gets both points
    years = years_open(text)
    if years >= 10:
        found.append(f"Open for at least 10 years ({years} years)")
    if years >= 20:
        found.append("Open for at least 20 years")

    # Use the reviews on the website, or the number the user typed
    reviews = max(reviews, number_before(text, ["reviews", "reseñas"]))
    if reviews >= 100:
        found.append(f"Has {reviews} reviews")

    locations = number_before(text, ["locations", "sucursales"])
    if locations >= 3:
        found.append(f"Has {locations} locations")

    for word in ["wholesale", "al por mayor", "catering"]:
        if word in text:
            found.append(f"Takes large orders ({word})")
            break

    return found
