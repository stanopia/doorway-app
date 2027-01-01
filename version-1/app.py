# Doorway: find the local businesses most worth visiting
# Author: Stanislas Dubernard
# Based on CS50 Lecture 7 (SQL), Lecture 9 (Flask) and the Finance problem
# AI tools used in this project: Claude (Anthropic), documentation and video script

from datetime import date

from cs50 import SQL
from flask import Flask, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from checks import find_established, find_outdated, get_text
from helpers import error, get_page, login_required

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///doorway.db")

OUTCOMES = ["Nobody available", "Not interested", "Meeting booked", "Job won"]


def get_business(id):
    """Get a business, but only if it belongs to this user"""
    rows = db.execute(
        "SELECT * FROM businesses WHERE id = ? AND user_id = ?", id, session["user_id"]
    )
    if len(rows) != 1:
        return None
    return rows[0]


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    username = request.form.get("username")
    password = request.form.get("password")
    if not username or not password:
        return error("Missing username or password")
    if password != request.form.get("confirmation"):
        return error("Passwords do not match")

    # The database refuses a username that is already taken
    try:
        id = db.execute(
            "INSERT INTO users (username, hash) VALUES (?, ?)",
            username, generate_password_hash(password)
        )
    except ValueError:
        return error("That username is taken")

    session["user_id"] = id
    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():
    session.clear()
    if request.method == "GET":
        return render_template("login.html")

    rows = db.execute("SELECT * FROM users WHERE username = ?", request.form.get("username"))
    if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password", "")):
        return error("Invalid username or password")

    session["user_id"] = rows[0]["id"]
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
@login_required
def index():
    """Show the user's businesses, best doors first"""
    businesses = db.execute(
        "SELECT *, established * outdated AS score FROM businesses WHERE user_id = ? ORDER BY score DESC, name",
        session["user_id"]
    )
    return render_template("index.html", businesses=businesses)


@app.route("/add", methods=["POST"])
@login_required
def add():
    """Check a website and save the business"""
    name = request.form.get("name")
    url = request.form.get("url")
    if not name or not url:
        return error("Missing name or website")
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    # The number of Google reviews is optional
    try:
        reviews = int(request.form.get("reviews") or 0)
    except ValueError:
        return error("Reviews must be a number")

    page = get_page(url)
    if page is None:
        return error("That website did not load")

    # Each thing the checks find is worth a point
    html = page.text.lower()
    text = get_text(html)
    established = find_established(text, reviews)
    outdated = find_outdated(page.url, html, text)

    id = db.execute(
        "INSERT INTO businesses (user_id, name, url, established, outdated) VALUES (?, ?, ?, ?, ?)",
        session["user_id"], name, url, len(established), len(outdated)
    )
    for detail in established + outdated:
        db.execute("INSERT INTO findings (business_id, detail) VALUES (?, ?)", id, detail)
    return redirect(f"/business?id={id}")


@app.route("/business")
@login_required
def business():
    business = get_business(request.args.get("id"))
    if business is None:
        return error("Business not found")

    findings = db.execute("SELECT * FROM findings WHERE business_id = ?", business["id"])
    visits = db.execute(
        "SELECT * FROM visits WHERE business_id = ? ORDER BY id DESC", business["id"]
    )
    return render_template(
        "business.html", business=business, findings=findings, visits=visits, outcomes=OUTCOMES
    )


@app.route("/visit", methods=["POST"])
@login_required
def visit():
    business = get_business(request.form.get("id"))
    if business is None:
        return error("Business not found")

    # Check here too, since the form can be edited in the browser
    outcome = request.form.get("outcome")
    if outcome not in OUTCOMES:
        return error("Choose an outcome")

    db.execute(
        "INSERT INTO visits (business_id, visited_on, outcome, notes) VALUES (?, ?, ?, ?)",
        business["id"], date.today().isoformat(), outcome, request.form.get("notes")
    )
    return redirect(f"/business?id={business['id']}")


@app.route("/delete", methods=["POST"])
@login_required
def delete():
    business = get_business(request.form.get("id"))
    if business is None:
        return error("Business not found")

    # Delete the findings and visits first because they point to the business
    db.execute("DELETE FROM findings WHERE business_id = ?", business["id"])
    db.execute("DELETE FROM visits WHERE business_id = ?", business["id"])
    db.execute("DELETE FROM businesses WHERE id = ?", business["id"])
    return redirect("/")
