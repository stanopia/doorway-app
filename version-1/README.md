# Doorway
#### Video Demo:  https://youtu.be/qOv-OxVggN0
#### Description:

Doorway is a web app that helps you decide which local businesses are worth visiting in person. It is by Stanislas Dubernard, from Miami, Florida.

The idea is for people who sell websites or software to local businesses. If you just walk into random places, you waste a lot of time. Some businesses are too small to pay for anything, and others already have a good website. The best ones to visit have been around for a while but have an old website. You type in a business and its website, Doorway checks the homepage, and your list is sorted with the best ones at the top.

## What you can do

* Make an account and log in
* Add a business and check its website
* See your businesses ranked by score
* Click on a business to see what was found
* Save your visits, with what happened and any notes
* Delete a business

## Running it

```
pip install -r requirements.txt
sqlite3 doorway.db < schema.sql
flask run
```

## Scoring

There are ten checks, and each one is worth a point.

Five of them look for an old website:

* no HTTPS
* not set up for phones
* no phone link you can tap
* no form, and no way to order or book online
* made with an old program like iWeb, or the copyright year is at least two years old

The other five look for an established business:

* open for at least 10 years
* open for at least 20 years
* 100 or more reviews
* three or more locations
* takes wholesale or catering orders

The two totals are multiplied, so the highest score is 25.

## Files

**app.py** has all the routes: register, login, logout, the main list, adding a business, the page for one business, saving a visit and deleting.

**checks.py** has the ten checks. `get_text` takes the tags out of a page and leaves the words. `number_before` finds numbers, like the 250 in "250 reviews". `years_open` looks for things like "since 2001", `copyright_year` finds the copyright year, and `old_builder` looks for the program that made the page. `find_outdated` and `find_established` use those to make the two lists of findings.

**helpers.py** has `login_required` from Finance, a function that shows an error page, and `get_page`, which downloads a website. Some front pages only send you to another page, so `find_forward` finds where they go.

**schema.sql** makes four tables: users, businesses, findings and visits.

**templates/** has the HTML pages. They all extend `layout.html`.

**static/styles.css** has a few styles on top of Bootstrap.

**requirements.txt** lists the libraries.

## Design choices

The scores are multiplied instead of added. With adding, a brand new business with a terrible website could still end up near the top, even though it probably can't pay for a new one. With multiplying, a business needs points on both sides, and a zero on either side makes the whole score zero.

Findings have their own table because every business has a different number of them. Putting them in the businesses table would have meant a lot of empty columns.

The scores are saved in the database, so the list doesn't have to download every website each time you open it. The downside is that they can get old. To check a website again, you have to delete the business and add it again.

The checks only use loops and string methods. A library for reading HTML would be more accurate, but this way the code stays short and uses what the course covered.

One website that caused trouble was a real bakery in Miami. Its page says it has been open since 2001, but Doorway gave it zero for being established. It turned out the text on the page was actually an image, and the words were only in the image's `alt` attribute. Now `get_text` reads those too. The bakery's page is also partly in Spanish, so some checks look for Spanish words like "desde 2001".

Reviews were another problem, since most small businesses only have them on Google. That is why there is a box where you can type the number in yourself.

## Things it can't do

Doorway only looks at one page, so it misses anything on the rest of the site. It also can't see things that are added with JavaScript. Sometimes a business words things in a way the checks don't expect. The score is a hint about who to visit first, not a fact about the business.

## Sources

* CS50 lectures 6 to 9 (Python, SQL, HTML and Flask)
* CS50's Finance problem, for `login_required` and the account pages
* The Python, `requests` and Bootstrap documentation
* Other tools are cited in the comments at the top of `app.py`
