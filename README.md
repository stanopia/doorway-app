# Doorway

[![Tests](https://github.com/stanopia/doorway-app/actions/workflows/tests.yml/badge.svg)](https://github.com/stanopia/doorway-app/actions/workflows/tests.yml)

**Which door do you knock on first?**

### [Try the live demo](https://doorway-demo.pages.dev)

There's nothing to install, and the street you start on is invented. Type in a real website and it lands on the street with its score.

**Tested on 101 real business websites.** On the 55 kept aside from tuning, it caught 9 of the 16
dated ones, up from 5 in version 1, and wrongly flagged 4 good ones, up from 3. It's a small test, and
[the full results](#how-good-is-it) say what it still misses.

If you sell websites to local businesses in person, the best visit is a solid
business with a tired website. Doorway takes a list of businesses, reads each
homepage, and lines them up on a street in the order worth visiting. Taller
buildings are more established. Worn, faded shops have more outdated websites.

![Clicking through a street of illustrated shops, reading why each one scored what it did, overruling a score, and switching to night](docs/tour.gif)

**The bakery that scored zero.** An early version gave a real Miami bakery nothing for being
established, even though its page says it has been open since 2001. The words were part of a picture,
so the code never saw them. The only readable copy was the picture's hidden description, so now
Doorway reads those too. It looks for Spanish as well, like "desde 2001". Real websites are messy,
which is why every point shows what it was based on.

[Set it up](#set-it-up) · [Your first street](#your-first-street) ·
[How the scoring works](#how-the-scoring-works) · [Make it your own](#make-it-your-own) ·
[How it's built](#how-its-built) · [If you own a business](#if-you-own-a-business)

## What it does

- **Scores each business twice**, for how established it is (1 to 5) and how
  outdated its website is (0 to 5), and multiplies the two.
- **Shows its evidence.** Every point comes with what was seen on the page, such
  as "Since 1985" or "The page still says 2011".
- **Lets you overrule it.** Code can't always tell that a site looks tired, so you can
  answer "dated" or "fine" yourself, and your answer beats the score.
- **Keeps a visit log** of who you spoke to and how it went.
- **Takes one business or a whole list**, pasted or from a spreadsheet, and gives
  the ranked list back as one.
- **Can ask an AI to look too**, if you add your own free Gemini key. Everything
  else works without one.

| Every point shows its evidence | It works on a phone screen, and at night |
| --- | --- |
| <img src="docs/evidence.png" width="520" alt="Ortega Roofing scores 25. Next to each point is what was seen, such as: the page still says 2015"> | <img src="docs/phone.png" width="230" alt="The street at night on a phone, with lit windows"> |

Every business in these pictures is invented.

## Set it up

Doorway runs on **[Mac](#mac)**, **[Windows](#windows)** and **[Linux](#linux)**. You need
Python 3.11 or newer. It takes a few minutes. Your list, scores and notes stay on your
computer. If you turn on the AI look, photos of the homepages go to Google.

### Mac

1. Open **Terminal** (press Command-Space, type Terminal, press Return) and see what you have:

   ```bash
   python3 --version
   git --version
   ```

   If Python is missing or older than 3.11, install it from
   [python.org](https://www.python.org/downloads/) and open a new Terminal window. If Git is
   missing, your Mac offers to install it. Say yes.

2. Download Doorway and install it in its own folder:

   ```bash
   git clone https://github.com/stanopia/doorway-app.git
   cd doorway-app
   python3 -m venv .venv
   .venv/bin/python -m pip install -e .
   ```

3. Start it, then open http://127.0.0.1:5050 in your browser:

   ```bash
   .venv/bin/doorway
   ```

### Windows

1. Open **PowerShell** (press the Windows key, type PowerShell, press Enter) and see what you have:

   ```powershell
   py --version
   git --version
   ```

   If Python is missing or older than 3.11, install it from
   [python.org](https://www.python.org/downloads/). If Git is missing, install
   [Git for Windows](https://git-scm.com/downloads/win). Then open a new PowerShell window.

2. Download Doorway and install it in its own folder:

   ```powershell
   git clone https://github.com/stanopia/doorway-app.git
   cd doorway-app
   py -m venv .venv
   .venv\Scripts\python -m pip install -e .
   ```

3. Start it, then open http://127.0.0.1:5050 in your browser:

   ```powershell
   .venv\Scripts\doorway
   ```

These steps leave out the usual "activate" command on purpose, because PowerShell often blocks it.

### Linux

Follow the Mac steps. On Debian or Ubuntu, run `sudo apt install python3-venv git` first.

### Day to day

| To | Do this |
| --- | --- |
| Stop it | Press Control-C in the window where it's running |
| Start it again | Go back to the `doorway-app` folder and repeat step 3 |
| Update it | Run `git pull` in that folder, then repeat the `pip install` line |
| Back up your data | Copy the `.doorway` folder in your home folder (`~/.doorway`, or `%USERPROFILE%\.doorway` on Windows) |

### Your first street

1. Make an account. It exists only on your computer.
2. Press **Add businesses**. Add one, or paste a whole list with one business per line:

   ```text
   Calloway Bakery, callowaybakery.example, Bakery
   Grand Hardware, grandhardware.example, Hardware
   ```

   A spreadsheet saved as CSV works too, with columns called `name`, `website`, `trade`,
   `reviews` and `years`. Leave the website blank if they don't have one.
3. Doorway reads each homepage and lines up the shops. Open one to see why it got its score.
4. Look at the site yourself, then press **It looks dated** or **It looks fine**.
5. After a visit, press **Log a visit**. Finished doors move to the back of the street.

Type in the Google review count when you know it. Homepages rarely show it, and it makes the
established score much better.

**Just want to look around?** Open the [live demo](https://doorway-demo.pages.dev), or build your own copy of it:

| Mac and Linux | Windows |
| --- | --- |
| `.venv/bin/python demo/build.py` | `.venv\Scripts\python demo\build.py` |
| `.venv/bin/python -m http.server 8000 -d demo/dist` | `.venv\Scripts\python -m http.server 8000 -d demo\dist` |

Then open http://localhost:8000. That copy has everything except the box for real websites, which needs
a small server function. To try that too, with [Node.js](https://nodejs.org) installed, run
`npx wrangler pages dev dist --kv LIMITS` inside the `demo` folder.

<details>
<summary>How the demo reads a real website</summary>

`demo/functions/check.js` fetches one homepage, following robots.txt, and the visitor's browser scores it.
It takes 10 sites a day from each visitor and 300 a day in all, and it refuses anything that isn't a public
website. It keeps a page for up to an hour so the same site isn't fetched twice, and counts visitors by a
scrambled code that is deleted after two days.

</details>

### Turn on photos and the AI look (optional)

With photos on, each check also takes a picture of the homepage.

| | Mac and Linux | Windows |
| --- | --- | --- |
| Install photos | `.venv/bin/python -m pip install -e ".[photos]"` | `.venv\Scripts\python -m pip install -e ".[photos]"` |
| Get the browser | `.venv/bin/playwright install chromium` | `.venv\Scripts\playwright install chromium` |

On Linux, add `--with-deps` to the second command.

The AI look needs photos on, plus your own free key from
[Google AI Studio](https://aistudio.google.com/apikey). Make a settings file and open it:

| Mac | Windows |
| --- | --- |
| `cp .env.example .env` | `copy .env.example .env` |
| `open -e .env` | `notepad .env` |

Paste the key after `GEMINI_API_KEY=`, save the file, and check a business again. Git ignores
`.env`, so the key won't end up in your code. On the free tier, Google may use the photos to
improve its products.

### If something goes wrong

| What you see | What to do |
| --- | --- |
| `py` or `python3` isn't found | Install Python from python.org, then open a new window |
| `requires a different Python` | Your Python is older than 3.11. Install a newer one, delete the `.venv` folder and repeat step 2 |
| `Address already in use`, or a message about sockets | Doorway may already be running in another window. Use that one, or stop it first |
| "Photos need one more install" or "Couldn't take a photo" | Run both photo commands above. If it's only one site, the site is the problem |
| "Gemini's free limit is used up" or "had a problem (503)" | You hit the free limit, or Google is busy. The other scores still work, so try again later |
| A question mark instead of a score | The site blocked the check or has almost no text. Look at it and answer dated or fine |
| You forgot your password | There's no reset. You can make a new account, but it starts with an empty street |

## How the scoring works

| Established (starts at 1) | Points | Outdated (starts at 0) | Points |
| --- | --- | --- | --- |
| Open 10 or 20 years | 1 or 2 | No website, a parked page or a dead one | 5 |
| 100 or 300 reviews | 1 or 2 | Not built for phones | 1.5 to 2 |
| 3 or more locations | 1 | Made with a discontinued tool | 2 |
| Pays for ads | 1 | Table layouts, `<font>` tags, Flash | 0.5 to 2 |
| Wholesale, catering, commercial | 0.5 | Copyright 2 or 5 years old | 1 or 2 |
| | | Unfinished or broken text | 1.5 |
| | | Page file unchanged for 5 years | 1.5 |
| | | No https, old scripts, a visitor counter that was shut off, a very small site | up to 1 each |
| | | No tap-to-call link, no visitor counter, no way to write or book, a Google+ link | 0.5 each |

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

The optional AI look helps a little. Averaged with the code score, it catches 10 of the 16,
still with 4 mistakes, and the last row rises to 86%.

**Don't read too much into this.** 55 sites is a small test. The likely range for that 83% is 71%
to 94%, and there's about a 1 in 5 chance that luck alone explains version 2 catching more. The
sites were picked by hand in one metro area, most labels were made by an AI looking at screenshots, and
the 55 were scored more than once while version 2 was being built, which may flatter it a little. It also misses 7 of 16, because many tired sites
run on clean, modern code. That's why your own look beats every score.

**What hasn't been tested:** the points for "established" are my best guess at what a solid
business looks like, and nobody has measured yet whether the doors at the front of the street are
the ones that buy.

You can check the numbers yourself. The scores for all 101 sites, without their names, are in
[`docs/results.csv`](docs/results.csv), and `docs/results.py` works out everything above from them.

## Make it your own

You don't have to sell websites to use this. Underneath, Doorway is one small idea:

> **How good a customer would they be?** × **How much do they need what I sell?**

Here the first number is "established" and the second is "outdated website". They're multiplied,
so a business needs both to reach the front of the street. Swap the clues and the same app can
rank something else:

| If you sell | Clues that they need it |
| --- | --- |
| Online booking or ordering | "Call to book", a menu that's a PDF, no booking link |
| Translation | A site in one language in a neighborhood that speaks two |
| Accessibility fixes | Pictures with no descriptions, form boxes with no labels |
| Photography | Few pictures on the page, or very small ones |

Whatever you build, three rules are worth keeping. Every point shows its evidence, a person can
always overrule the score, and "I couldn't tell" never looks like a zero.

**[The guide to building on Doorway](docs/make-it-your-own.md)** has worked examples you can
paste in: add your own clue, use the scoring in a script without the app, turn the whole thing
into a tool for translators, change the order of the street, and plug in a different AI.

## How it's built

```mermaid
flowchart LR
  list[Your list] --> reader[Read the homepage] --> checks[Score it and keep the evidence]
  reader -.-> photo[Photo and AI look, optional] -.-> ranking
  checks --> ranking[Put the doors in order] --> street[Draw the street]
  you[Your own look] --> ranking
```

| File | Job |
| --- | --- |
| `doorway/checks.py` | Reads a page and scores it. Pure functions, no network |
| `doorway/reader.py` | Fetches a homepage: obeys robots.txt, waits between requests, refuses private addresses |
| `doorway/ranking.py` | Puts the doors in order |
| `doorway/ai_look.py`, `photo.py` | The two optional extras |
| `doorway/lists.py` | Turns a pasted list or CSV into businesses |
| `doorway/app.py`, `schema.sql` | Flask routes and the SQLite tables |
| `doorway/static/street.js` | Draws every shop as an SVG from its name and scores |
| `version-1/` | The original CS50x project, kept as it was. It isn't maintained, so use version 2 |
| `demo/` | Builds the live demo, and reads the real websites people try in it |

There is no JavaScript framework and no build step.

| | Mac and Linux | Windows |
| --- | --- | --- |
| Install the test tools | `.venv/bin/python -m pip install -e ".[dev]"` | `.venv\Scripts\python -m pip install -e ".[dev]"` |
| Run the tests | `.venv/bin/python -m pytest` | `.venv\Scripts\python -m pytest` |

The tests never touch the network. GitHub runs them on Windows, Mac and Linux after every change.

## If you own a business

Doorway reads what any visitor to your website can see: the homepage, and sometimes the About page.
A person has to add your business first, and nothing about you is published or sent to a list. That
person can keep notes about their visits, which stay on their own computer. The
"outdated" score is about the website, not about you or your work, and the code often gets it wrong.
If that person turned on the optional AI look, a picture of your homepage also goes to Google.

It identifies itself as `DoorwayBot` when it reads a page and follows your site's `robots.txt`. To keep it out, add this:

```text
User-agent: DoorwayBot
Disallow: /
```

## Good to know

- It's made to run on your own computer. `doorway` listens only there. Before
  putting it on the internet, use a production server with https.
- It reads one or two pages per business, only when you ask. Check that the way you use it
  fits the rules where you live.
- It never contacts anyone.

## What's next

These are planned, not built yet:

1. **Start from a neighborhood.** Type in a place, and its street fills in with the businesses there instead of a list you bring yourself.
2. **Plan the day.** Pick your doors and get them in the best order on a map, within opening hours.
3. **Teach it to see.** Train a small model on pictures of homepages, to catch sites that look old but have modern code. That's the biggest thing version 2 misses.

## Where it came from

Doorway was my idea for my final project in [CS50x](https://cs50.harvard.edu/x/) 2026. I wrote
the first version myself in Python, Flask and SQLite: accounts, ten checks, two scores multiplied
together and a visit log. That code is in [`version-1/`](version-1), and
[this video](https://youtu.be/qOv-OxVggN0) shows it working.

It worked, but it missed too much and it wasn't much to look at. So I kept going, with Claude
Code as my tool for rebuilding and expanding it. Version 2 keeps the same idea and adds better
checks, proof beside every point, the street, and a way to overrule the score.

The MIT license lets you copy, change and sell your own version, as long as you keep the license
notice. The fonts, Gabarito and Instrument Sans, use the SIL Open Font License.
