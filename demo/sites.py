"""Invented businesses and their invented homepages, from a 1990s page to a sharp new one.

The scores in the demo aren't typed in: build.py runs the real checks on these pages.
"""

from html import escape

# name, trade, look, main color, open since, reviews, copyright year, headline, what they do
BUSINESSES = [
    ("Calloway Bakery", "Bakery", "tables", "#b93220", 1985, 612, 2011, "Fresh bread every morning", ["Birthday and wedding cakes", "Sourdough and rye", "Catering for 10 to 200 people"]),
    ("Ortega Roofing", "Roofing", "gloss", "#1f6f78", 1998, 188, 2015, "Roofs done right the first time", ["New roofs", "Leak repair", "Commercial and residential"]),
    ("Bluebird Dental", "Dentist", "sharp", "#2a6fa8", 2007, 340, 2026, "Gentle care for the whole family", ["Cleanings", "Clear aligners", "Same-day crowns"]),
    ("Harbor Lane Florist", "Florist", "gloss", "#9c2f5b", 1993, 154, 2018, "Flowers for every day of the year", ["Same-day bouquets", "Weddings", "Wholesale stems"]),
    ("Kestrel Auto", "Auto repair", "plain", "#d0602a", 2004, 421, 2019, "Honest repairs, fair prices", ["Brakes and tires", "Diagnostics", "Oil changes"]),
    ("Tilda's Tailoring", "Tailor", "tables", "#5a3b8c", 1989, 96, 2009, "Alterations while you wait", ["Hems and zippers", "Suits made to measure", "Bridal alterations"]),
    ("Marigold Kitchen", "Restaurant", "sharp", "#b5432a", 2012, 980, 2026, "A neighborhood table, open late", ["Dinner every night", "Weekend brunch", "Private parties"]),
    ("Grand Hardware", "Hardware", "tables", "#2f5d50", 1974, 233, 2013, "If we don't have it, you don't need it", ["Keys cut in two minutes", "Paint mixing", "Tool rental at 4 locations"]),
    ("Peppertree Vet", "Vet", "plain", "#c2433a", 2010, 512, 2024, "Kind hands for good animals", ["Checkups", "Surgery", "Night emergencies"]),
    ("Lantern Books", "Books", "builder", "#30477f", 2018, 127, 2021, "Used books and good coffee", ["Used and rare books", "Story hour", "Gift boxes"]),
    ("Juniper Yoga", "Yoga", "sharp", "#3f7a5b", 2022, 58, 2026, "Move a little every day", ["Morning flow", "Beginners' classes", "Quiet hour"]),
    ("Northside Glass", "Windows", "gloss", "#2a5f8f", 2001, 77, 2016, "Glass cut to size, same week", ["Shower doors", "Mirrors", "Storefronts"]),
    ("Fern & Fig Interiors", "Furniture", "builder", "#7a5a2f", 0, 64, 2023, "Rooms that feel like you", ["Upholstery", "Curtains", "Home visits"]),
    ("Old Mill Carpets", "Carpets", "builder", "#8a3b4a", 1996, 205, 2017, "Carpets measured, cut and laid", ["Wool carpets", "Stair runners", "Free measuring"]),
]
# Kept back so a visitor to the demo has something to add.
SPARES = [
    ("Copper Kettle Cafe", "Coffee", "gloss", "#7d4a24", 1999, 310, 2014, "Slow coffee, quick smiles", ["Breakfast all day", "House roast", "Office catering"]),
    ("Pinecrest Plumbing", "Plumbing", "tables", "#1f4f8a", 1991, 268, 2010, "One call and it's fixed", ["Drains", "Water heaters", "Night calls"]),
    ("Willow Street Optics", "Optician", "sharp", "#30477f", 2015, 149, 2026, "See your street clearly", ["Eye exams", "Frames", "Contact lenses"]),
]


def slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower().replace("'", "")).replace("---", "-")


def page(business: tuple, number: int) -> tuple[str, str]:
    """(address, html) for one business."""
    name, trade, look, color, since, reviews, copyright, headline, does = business
    phone = f"(555) 010-0{100 + number}"
    host = slug(name).replace("-", "") + ".example"
    html = LOOKS[look](escape(name), escape(trade), color, since, reviews, copyright, escape(headline),
                       [escape(d) for d in does], phone)
    return ("http" if look == "tables" else "https") + "://" + host, html


def tables(name, trade, color, since, reviews, copyright, headline, does, phone):
    """Late 1990s: tables, font tags, a visitor counter."""
    menu = "".join(f'<tr><td bgcolor="{color}" align="center"><a href="{p}.html"><font color="#ffffff" face="Verdana" size="2"><b>{p}</b></font></a></td></tr>' for p in ("Home", "Services", "Photos", "Directions", "Guestbook"))
    items = "".join(f"<li><font face='Comic Sans MS, Comic Neue, cursive' size='3'>{d}</font></li>" for d in does)
    return f"""<html><head><title>Welcome to {name}</title><meta name="GENERATOR" content="Microsoft FrontPage 4.0"></head>
<body bgcolor="#fffbe6" text="#222222" link="#0000ee" background="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24'%3E%3Cpath d='M0 0h12v12H0zM12 12h12v12H12z' fill='%23f3e9c2'/%3E%3C/svg%3E">
<center><table width="760" border="4" bordercolor="{color}" cellpadding="8" bgcolor="#ffffff"><tr><td colspan="2" align="center" bgcolor="#ffffcc">
<font face="Times New Roman" size="7" color="{color}"><b><i>{name}</i></b></font><br><font face="Arial" size="4" color="#cc0000"><b>*** {headline}! ***</b></font></td></tr>
<tr><td width="150" valign="top"><table width="100%" cellpadding="7" cellspacing="4" border="0">{menu}</table>
<table border="2" cellpadding="6" align="center"><tr><td align="center"><table><tr><td><font size="2">You are visitor<br><b>0014{since}</b></font></td></tr></table></td></tr></table></td>
<td valign="top"><center><font size="5" color="#003399"><b>Welcome to our web site!</b></font><hr width="80%"></center>
<font face="Arial" size="3">We are a family business. Since {since} we have been proud to serve our neighbors. Stop by and say hello, or give us a ring to find out more about what we can do for you.</font><ul>{items}</ul>
<center><font size="5" color="#cc0000"><b>CALL {phone}</b></font><br><br><font size="2">Best viewed at 800 x 600</font></center></td></tr>
<tr><td colspan="2" align="center" bgcolor="#eeeeee"><font size="1" face="Arial">Copyright &copy; {copyright} {name}. All rights reserved.</font></td></tr></table></center></body></html>"""


def gloss(name, trade, color, since, reviews, copyright, headline, does, phone):
    """Around 2009: a fixed width, shiny bars, rounded boxes, big shadows."""
    boxes = "".join(f"<div class=box><h3>{d}</h3><p>Ask us about {d.lower()}. We are happy to help and quotes are free.</p><a href='service{i}.html' class=btn>Read More &raquo;</a></div>" for i, d in enumerate(does))
    return f"""<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN"><html><head><meta charset="utf-8"><title>{name} | {trade}</title><meta name="viewport" content="width=980">
<!--[if lt IE 9]><script src="html5shiv.js"></script><![endif]--><script src="js/jquery-1.7.2.min.js"></script>
<style>body{{margin:0;font:13px Tahoma,Verdana,sans-serif;color:#444;background:linear-gradient(#b8c4cc,#e9edf0 500px) no-repeat #e9edf0}}#wrap{{width:940px;margin:0 auto;background:#fff;box-shadow:0 0 18px #555}}
#head{{height:96px;padding:22px 26px 0;box-sizing:border-box;background:linear-gradient(#fff,#d6dde2)}}#head b{{font:italic bold 34px Georgia;color:{color};text-shadow:1px 2px 2px #aaa}}#head span{{float:right;font-size:20px;font-weight:bold;color:#333}}
#nav{{background:linear-gradient({color},#111);padding:0 14px}}#nav a{{display:inline-block;color:#fff;font-weight:bold;padding:11px 20px;border-right:1px solid #ffffff55;text-decoration:none;text-shadow:0 1px 1px #000}}
#hero{{height:250px;background:linear-gradient(120deg,{color}cc,#f6d98acc),repeating-linear-gradient(45deg,#fff3 0 14px,#0000 14px 28px);color:#fff;padding:74px 40px;box-sizing:border-box;font:bold 34px Georgia;text-shadow:2px 3px 4px #000}}
.box{{float:left;width:260px;margin:22px 0 22px 24px;padding:14px;border:1px solid #ccc;border-radius:12px;background:linear-gradient(#fff,#e4e9ec);box-shadow:2px 3px 6px #999}}.box h3{{color:{color};margin:0;font-size:16px}}
.btn{{display:inline-block;background:linear-gradient(#ffc95c,#e07b00);border:1px solid #a55b00;border-radius:16px;color:#fff;font-weight:bold;padding:6px 16px;text-decoration:none;text-shadow:0 1px 1px #000}}#foot{{clear:both;background:#333;color:#bbb;padding:14px;text-align:center;font-size:11px}}</style></head>
<body><div id=wrap><div id=head><span>Call Us: {phone}</span><b>{name}</b></div><div id=nav><a href="/">Home</a><a href="about.html">About Us</a><a href="gallery.html">Gallery</a><a href="contact.html">Contact Us</a></div>
<div id=hero>{headline}<br><font size=4>Serving our town since {since}</font></div>{boxes}<div id=foot>&copy; {copyright} {name} | <a href="https://plus.google.com/1234" style="color:#bbb">Follow us on Google+</a></div></div></body></html>"""


def plain(name, trade, color, since, reviews, copyright, headline, does, phone):
    """Around 2016: a stock WordPress theme. It works on phones and says little."""
    cols = "".join(f"<div><i></i><h3>{d}</h3><p>Our team takes care of {d.lower()} with experience you can trust.</p></div>" for d in does)
    links = "".join(f'<a href="/{p}">{p.title()}</a>' for p in ("home", "about", "services", "gallery", "reviews", "blog", "contact"))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="generator" content="WordPress 4.9"><title>{name}</title>
<script src="/wp-includes/js/jquery/jquery.js?ver=1.12.4"></script><script src="https://www.googletagmanager.com/gtag/js?id=G-DEMO000000"></script>
<style>*{{box-sizing:border-box}}body{{margin:0;font:16px/1.6 "Open Sans",Arial,sans-serif;color:#555;text-align:center}}header{{display:flex;flex-wrap:wrap;gap:10px 22px;justify-content:space-between;align-items:center;padding:18px 6vw}}header b{{font-size:24px;color:#333}}nav{{display:flex;flex-wrap:wrap;gap:6px 20px}}nav a{{color:#555;text-decoration:none;text-transform:uppercase;font-size:13px}}
.hero{{background:linear-gradient(#0009,#0009),repeating-linear-gradient(115deg,{color} 0 60px,#8a8f96 60px 130px);color:#fff;padding:110px 6vw}}h1{{font-size:42px;font-weight:300;margin:0 0 20px}}.hero a{{border:2px solid #fff;color:#fff;padding:12px 30px;text-decoration:none;display:inline-block}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:30px;padding:60px 6vw}}i{{display:block;width:80px;height:80px;border-radius:50%;background:{color};margin:auto}}h3{{color:#333;font-weight:400}}footer{{background:#222;color:#999;padding:26px;font-size:13px}}</style></head>
<body><header><b>{name}</b><nav>{links}</nav></header><div class="hero"><h1>{headline}</h1><a href="tel:{phone}">Call {phone}</a></div><h2>Our Services</h2><div class="cols">{cols}</div>
<p>{reviews} Google reviews. In business since {since}.</p><form></form><footer>Copyright {copyright} {name}. Proudly powered by WordPress.</footer></body></html>"""


def builder(name, trade, color, since, reviews, copyright, headline, does, phone):
    """A small site-builder page nobody has touched since it was made."""
    items = "".join(f"<li>{d}</li>" for d in does)
    about = f"Since {since}, with you in mind." if since else "Add your text here. Click to edit and tell visitors about your business."
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{name}</title>
<style>body{{margin:0;font:17px/1.6 "Lato",Arial,sans-serif;color:#444;text-align:center}}.top{{background:#2b2b2b;color:#fff;padding:14px;font-size:14px;letter-spacing:.15em}}.hero{{background:linear-gradient(#fff8,#fff8),radial-gradient(circle at 30% 40%,{color},#d8c9b6 60%);padding:90px 20px}}.card{{background:#ffffffe0;display:inline-block;padding:34px 50px}}h1{{font:400 38px Georgia,serif;margin:0;color:#333}}ul{{list-style:none;padding:0}}section{{padding:46px 20px}}footer{{border-top:1px solid #ddd;padding:20px;font-size:13px}}a{{color:{color}}}</style></head>
<body><div class="top">HOME &nbsp; ABOUT &nbsp; CONTACT</div><div class="hero"><div class="card"><h1>{name}</h1><p>{headline}</p></div></div><section><h2>About Us</h2><p>{about}</p><ul>{items}</ul><p>Call {phone} or <a href="mailto:hello@example.com">email us</a>.</p><a href="/about">More</a></section><footer>Copyright © {copyright} {name}</footer></body></html>"""


def sharp(name, trade, color, since, reviews, copyright, headline, does, phone):
    """A current site: clear, quick, bookable."""
    rows = "".join(f'<a class="row" href="/services/{i}"><b>{d}</b><span>See times and prices</span></a>' for i, d in enumerate(does))
    extra = "".join(f'<a href="/{p}">{p.replace("-", " ").title()}</a>' for p in ("menu", "team", "prices", "book", "visit", "gift-cards", "journal", "careers", "press", "privacy", "terms", "accessibility", "parking", "questions", "new-here", "insurance", "events", "offers"))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{name}: {headline}</title><script src="https://www.googletagmanager.com/gtag/js?id=G-DEMO000000"></script>
<script type="application/ld+json">{{"@type":"LocalBusiness","foundingDate":"{since}","aggregateRating":{{"reviewCount":"{reviews}"}}}}</script>
<style>*{{box-sizing:border-box}}body{{margin:0;font:18px/1.55 "Avenir Next","Segoe UI",system-ui,sans-serif;color:#1c1c1a;background:#fbfaf6}}header{{display:flex;justify-content:space-between;align-items:center;padding:20px 5vw}}header b{{font-size:22px}}.book{{background:{color};color:#fff;padding:12px 22px;border-radius:99px;text-decoration:none;font-weight:600;display:inline-block}}
.hero{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:4vw;align-items:center;padding:5vw}}h1{{font-size:clamp(40px,6vw,76px);line-height:1;letter-spacing:-.03em;margin:0 0 24px}}.art{{aspect-ratio:4/3;border-radius:28px;background:radial-gradient(circle at 72% 28%,#ffe2a8 0 16%,#0000 16.4%),radial-gradient(ellipse at 20% 110%,{color} 0 52%,#0000 52.4%),radial-gradient(ellipse at 85% 115%,color-mix(in srgb,{color},#000 25%) 0 46%,#0000 46.4%),color-mix(in srgb,{color},#fff 78%)}}
.row{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 20px;padding:22px 0;margin:0 5vw;border-top:1px solid #0002;color:inherit;text-decoration:none;font-size:22px}}.row span{{color:#666;font-size:17px}}footer{{display:flex;flex-wrap:wrap;gap:8px 20px;padding:40px 5vw;font-size:15px}}footer a{{color:#555}}</style></head>
<body><header><b>{name}</b><a class="book" href="/book">Book online</a></header><div class="hero"><div><h1>{headline}</h1><p>{trade} since {since}. Rated 4.9 by {reviews} neighbors.</p><a class="book" href="tel:{phone}">Call {phone}</a></div><div class="art"></div></div>{rows}<footer>{extra}<span>© {copyright} {name}</span></footer></body></html>"""


LOOKS = {"tables": tables, "gloss": gloss, "plain": plain, "builder": builder, "sharp": sharp}
