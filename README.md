# Doorway

Which door do you knock on first?

If you sell websites to local businesses in person, the best visit is a solid
business with a tired website. Doorway takes a list of businesses, reads each
homepage, and lines them up on a street in the order worth visiting. Taller
buildings are more established. Worn, faded shops have more outdated websites.

![A street of illustrated shops above a ranked list](docs/street.png)

## What it does

- **Scores each business twice**, for how established it is (1 to 5) and how
  outdated its website is (0 to 5), and multiplies the two.
- **Shows its evidence.** Every point comes with what was seen on the page, such
  as "Since 1985" or "The page still says 2011".
- **Lets you overrule it.** Code can't tell whether a site looks tired, so you
  answer "dated" or "fine" yourself, and your answer beats the score.
- **Keeps a visit log** of who you spoke to and how it went.
- **Takes one business or a whole list**, pasted or from a spreadsheet.
- **Can ask an AI to look too**, if you add your own free Gemini key. Everything
  else works without one.

## Run it

You need Python 3.11 or newer.

```bash
git clone https://github.com/stanopia/doorway-app.git
cd doorway-app
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
doorway
```

Open http://127.0.0.1:5050 and make an account. Your data stays on your computer,
in `~/.doorway`.

### Turn on photos and the AI look (optional)

```bash
pip install -e ".[photos]"
playwright install chromium
```

Now each check also takes a photo of the homepage. For the AI look, make a free
key at [Google AI Studio](https://aistudio.google.com/apikey), copy `.env.example`
to `.env`, and paste the key after `GEMINI_API_KEY=`. Git ignores `.env`. On the
free tier, Google may use the photos to improve its products.

## How the scoring works

| Established (starts at 1) | Points | Outdated (starts at 0) | Points |
| --- | --- | --- | --- |
| Open 10 or 20 years | 1 or 2 | No website, a parked page or a dead one | 5 |
| 100 or 300 reviews | 1 or 2 | Not built for phones | 1.5 to 2 |
| 3 or more locations | 1 | Made with a discontinued tool | 2 |
| Pays for ads | 1 | Table layouts, `<font>` tags, Flash | 0.5 to 2 |
| Wholesale, catering, commercial | 0.5 | Copyright 2 or 5 years old | 1 or 2 |
| | | Unfinished or broken text | 1.5 |
| | | No https, old scripts, a very small site | up to 1 each |
| | | No tap-to-call link, no visitor counter | 0.5 each |

Established starts at 1 because a missing clue means "not known", not "bad". A site
that can't be read shows a question mark instead of a zero. One small clue doesn't
count alone, because plenty of good sites have one.

If the homepage doesn't say how long the business has been open, Doorway reads its
About page too. With photos turned on, it can also read pages that only appear after
their scripts run.

### How good is it?

I tested the outdated score on saved homepages of 101 real local businesses, each
labeled dated or not by looking at a screenshot. I tuned the rules on 46 of them and
kept 55 aside.

| On the 55 kept aside, 16 of them dated | Version 1 | Version 2 |
| --- | --- | --- |
| Dated sites it caught (2 points or more) | 5 | 9 |
| Good sites it flagged by mistake | 3 | 4 |
| Chance it ranks a dated site above a good one | 75% | 83% |

It's better, but it still misses 7 of 16, because many tired sites run on clean, modern
code. The optional AI look helps a little: averaged with the code score, it catches 10
of the 16, still with 4 mistakes, and the ranking chance rises to 86%. That's why your
own look beats both. Reading About pages also raised the established score for 14 of the
131 sites tested. The sample is small and most labels
were made by an AI looking at screenshots, so treat these as rough numbers.

## How it's built

| File | Job |
| --- | --- |
| `doorway/checks.py` | Reads a page and scores it. Pure functions, no network |
| `doorway/reader.py` | Fetches a homepage: obeys robots.txt, waits between requests, refuses private addresses |
| `doorway/ranking.py` | Puts the doors in order |
| `doorway/ai_look.py`, `photo.py` | The two optional extras |
| `doorway/lists.py` | Turns a pasted list or CSV into businesses |
| `doorway/app.py`, `schema.sql` | Flask routes and the SQLite tables |
| `doorway/static/street.js` | Draws every shop as an SVG from its name and scores |
| `demo/` | Builds the live demo by running the real checks on invented homepages |

There is no JavaScript framework and no build step.

```bash
pip install -e ".[dev]"
pytest                # the tests never touch the network
python demo/build.py  # the live demo, in demo/dist
```

## Good to know

- It's made to run on your own computer. `doorway` listens only there. Before
  putting it on the internet, use a production server with https.
- It reads one or two pages per business, only when you ask. Check that the way you use it
  fits the rules where you live.
- It never contacts anyone.

## Where it came from

Version 1 was my final project for [CS50x](https://cs50.harvard.edu/x/) 2026.
Version 2 is a rewrite with new checks and a new interface. I built it with help from
Claude Code.

MIT license. The fonts, Gabarito and Instrument Sans, use the SIL Open Font License.
