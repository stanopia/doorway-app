# Build on Doorway

Doorway multiplies two numbers: how good a customer a business would be, and how much it needs
what you sell. This guide shows how to change either one. You need a working install first
([set it up](../README.md#set-it-up)).

- [Where to change what](#where-to-change-what)
- [Example 1: add your own clue](#example-1-add-your-own-clue)
- [Example 2: use the scoring in your own script](#example-2-use-the-scoring-in-your-own-script)
- [Example 3: sell something other than websites](#example-3-sell-something-other-than-websites)
- [Example 4: change the order of the street](#example-4-change-the-order-of-the-street)
- [Example 5: ask a different AI](#example-5-ask-a-different-ai)
- [Before you trust a new score](#before-you-trust-a-new-score)

## Where to change what

| You want to | Change |
| --- | --- |
| Add, remove or reweigh a clue | `find_established()` or `find_outdated()` in `doorway/checks.py` |
| Read another language | The word patterns in `doorway/checks.py`. They know English and some Spanish |
| Change the order of the street | `doorway/ranking.py` |
| Accept other spreadsheet columns | `_NAMES` in `doorway/lists.py` |
| Ask the AI a different question | `PROMPT` in `doorway/ai_look.py` |
| Put new goods in the shop windows | `GOODS` in `doorway/static/street.js` |
| Change the words on the page | `doorway/templates/index.html` and `doorway/static/app.js` |
| Store something new about a business | `doorway/schema.sql`, then `describe()` and `api_edit()` in `doorway/app.py` |

Restart Doorway after a change, then press **Check again** on a business.

A new column in `schema.sql` only appears in a new database. If you already have one, back it up
and add the column there with `ALTER TABLE` too.

The live demo has its own copies of the ranking rules (`demo/api.js`) and the scoring rules
(`demo/checks.js`), because it does that work in the visitor's browser. If you change the rules and
use the demo, change both.

## Example 1: add your own clue

Say you sell online menus. In `doorway/checks.py`, add this to `find_outdated()`, just above its
`return found`:

```python
    menu = next((h for h in page.links if re.search(r"menu[^/]*\.pdf\b", h, re.I)), "")
    if menu:
        add("pdf_menu", 1, "The menu is a PDF", f"Links to {menu[:80]}")
```

The four parts are a short code name, the points, the title people see, and the evidence. The app
shows the new clue with no other change. Then add a test to `tests/test_checks.py`:

```python
def test_a_pdf_menu_is_a_clue():
    assert "pdf_menu" in codes(MODERN % (FILL + '<a href="/files/Menu-2019.pdf">Menu</a>'))
    assert "pdf_menu" not in codes(MODERN % (FILL + '<a href="/menu">Menu</a>'))
```

`page` gives you what most clues need:

| Name | What it holds |
| --- | --- |
| `page.text` | The words a visitor can read, plus picture descriptions |
| `page.links` | The address of every link |
| `page.title` and `page.meta("viewport")` | The page title, and any meta tag by name |
| `page.data` | Business details the page publishes for search engines |
| `page.tree.css("img")` | Any part of the page, by CSS selector |

A clue worth less than 1 point counts only when there's another clue beside it, because plenty of
good sites have one small flaw.

## Example 2: use the scoring in your own script

`checks.py` never touches the network or the database, so you can use it anywhere:

```python
from doorway.checks import check

html = """<html><body><center><font>Family owned since 1985</font></center>
<p>Fresh bread, cakes and pastries, baked on Main Street every single morning.</p>
<p>&copy; 2011 Calloway Bakery</p></body></html>"""

result = check("http://callowaybakery.example", html, reviews=612)
print(result.established, "x", result.outdated, "=", result.score)
for finding in result.findings:
    print(f"{finding.points:>4}  {finding.title}: {finding.seen}")
```

To read a real page politely, use the reader. It obeys robots.txt, waits between requests and
refuses private addresses:

```python
from doorway import checks, reader

page = reader.read("https://example.com")
print(checks.check(page.url, page.html).score)
```

## Example 3: sell something other than websites

Say you translate websites into Spanish. Leave `find_established()` alone, because a good customer
is still a good customer. Replace the other half. Add this to `doorway/checks.py`, above
`_quote()`:

```python
def find_need(page: Page) -> list[Finding]:
    """How much a business needs a Spanish site."""
    found = []

    def add(code, points, title, seen):
        found.append(Finding("outdated", code, points, title, seen))

    spanish = page.tree.css_first('[hreflang^="es"], [lang^="es"], a[href*="/es/"]')
    button = any(a.text().strip().lower() in ("español", "es") for a in page.tree.css("a"))
    if not spanish and not button:
        add("one_language", 3, "No Spanish version", "No link to one and no Spanish page setting")
        m = re.search(r"\b(?:se habla|hablamos)\b|\bbilingual\b", page.text, re.I)
        if m:
            add("speaks_spanish", 2, "They already serve people in Spanish", _quote(page.text, m))
    return found
```

Then, in `check()`, change

```python
        outdated = weigh(find_outdated(url, page, now, last_modified))
```

to

```python
        outdated = weigh(find_need(page))
```

That's a different product on the same street. To finish it:

- Keep `"outdated"` as the name inside the code. The database and the street use it.
- Change what people read: "Outdated site", "It looks dated" and "It looks fine" in
  `doorway/static/app.js`, and the headline and key in `doorway/templates/index.html`.
- `no_website()`, `gone()` and the parked page rule give 5 points. Lower them if a business with
  no website isn't your customer.
- Leave the AI look off, or rewrite `PROMPT` to ask about your clue. Otherwise it keeps scoring how
  dated the design looks.
- The tests for old websites will fail now, as they should. Replace them with tests for your clue.

## Example 4: change the order of the street

`order()` in `doorway/ranking.py` returns what the doors are sorted by, most important first. A
minus sign puts big numbers first. To put businesses with many reviews ahead of everything but
your own answer, change it to:

```python
def order(business: dict) -> tuple:
    return (business["group"], -business["reviews"], -business["score"], business["name"].lower())
```

The browser sorts too, so change `byRank` near the top of `doorway/static/app.js` to match:

```js
const byRank = (a, b) => a.group - b.group || b.reviews - a.reviews || b.score - a.score || a.name.localeCompare(b.name);
```

## Example 5: ask a different AI

Everything about the AI sits in `doorway/ai_look.py`. To use another service, change two functions:

- `enabled()` says whether the person has set it up. Read their key with
  `settings.get("YOUR_KEY_NAME")`, so it stays in their own `.env` file.
- `look(image, mime_type)` gets a photo of the homepage and returns
  `Look(score, reasons, model)`, with a score from 0 to 5 and up to three short reasons.

If anything goes wrong, raise `LookUnavailable` with a message that's safe to show. The app then
carries on without the AI. Never put the key in that message.

## Before you trust a new score

A clue that sounds right often fires on good sites too. Pick about 50 real sites and label each one
yourself *before* you look at its score. Tune your clues on half of them, then test on the other
half. That's how the numbers in the [README](../README.md#how-good-is-it) were made.

## Send a change back

Found a bug, or a clue that works well? Open an issue or a pull request. Run the tests first, add
one for your change, and don't put real businesses' names or pages in it.
