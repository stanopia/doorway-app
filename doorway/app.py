"""The web app: accounts, a street of businesses, and a visit log."""

import csv
import io
import json
import mimetypes
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    Response,
    abort,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from doorway import ai_look, checks, lists, photo, ranking, reader

HOME = Path.home() / ".doorway"
MAX_BUSINESSES = 1000
# Some Windows computers call .js files plain text, and then browsers refuse to run them.
mimetypes.add_type("text/javascript", ".js")


def create_app(database: str | Path | None = None, secret: str | None = None) -> Flask:
    app = Flask(__name__)
    if database is None:
        HOME.mkdir(mode=0o700, exist_ok=True)
        database = HOME / "doorway.db"
    app.config.update(
        DATABASE=str(database),
        SECRET_KEY=secret or _secret(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    with closing(sqlite3.connect(app.config["DATABASE"])) as db:
        db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))

    app.teardown_appcontext(_close)
    app.before_request(_protect)
    app.after_request(_headers)
    for rule, view, methods in ROUTES:
        app.add_url_rule(rule, view_func=view, methods=methods)
    app.register_error_handler(400, _json_error)
    app.register_error_handler(404, _json_error)
    app.register_error_handler(413, _json_error)
    app.register_error_handler(OverflowError, _too_big)
    return app


def _secret() -> str:
    """Made once and kept, so restarting doesn't log you out."""
    path = HOME / "secret"
    HOME.mkdir(mode=0o700, exist_ok=True)
    if not path.exists():
        path.touch(mode=0o600)
        path.write_text(secrets.token_hex(32))
    return path.read_text()


# -- plumbing ----------------------------------------------------------------

def db() -> sqlite3.Connection:
    if "db" not in g:
        from flask import current_app
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def _close(_error=None):
    if "db" in g:
        g.pop("db").close()


def _protect():
    """Another website can make a browser send a form here, but it can't add this
    header or read the page's token, so a change without one of them is refused."""
    if request.method in ("GET", "HEAD"):
        return
    if request.path.startswith("/api/"):
        if request.headers.get("X-Doorway") != "1":
            abort(400, "This request didn't come from Doorway.")
    elif not secrets.compare_digest(request.form.get("token", "").encode(), session.get("token", "-").encode()):
        abort(400, "This page is out of date. Go back, reload it and try again.")


def _headers(response: Response) -> Response:
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def _json_error(error):
    if request.path.startswith("/api/"):
        return jsonify(error=error.description), error.code
    return error.description, error.code


def _too_big(_error):
    return jsonify(error="That business isn't on your street."), 404  # no real id is that long


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify(error="Log in again."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def owned(business_id: int) -> sqlite3.Row:
    """The business, only if it belongs to the person asking."""
    row = db().execute("SELECT * FROM businesses WHERE id = ? AND user_id = ?",
                       (business_id, session["user_id"])).fetchone()
    return row or abort(404, "That business isn't on your street.")


def describe(row: sqlite3.Row) -> dict:
    """One business the way the page needs it."""
    visits = [dict(v) for v in db().execute(
        "SELECT id, day, spoke_to, outcome, notes FROM visits WHERE business_id = ? ORDER BY day DESC, id DESC",
        (row["id"],))]
    out = {k: row[k] for k in ("id", "name", "website", "trade", "reviews", "years", "state", "problem",
                               "established", "sure", "checked_on", "ai_score", "ai_note", "verdict")}
    out["outdated"] = ranking.outdated(row["outdated"], row["ai_score"], row["verdict"])
    out["code_outdated"] = row["outdated"]
    out["score"] = out["established"] * out["outdated"]
    out["visits"] = visits
    out["group"] = ranking.group(row["verdict"], visits[0]["outcome"] if visits else "")
    out["ai_reasons"] = json.loads(row["ai_reasons"])
    out["photo"] = f"/photos/{row['id']}" if row["photo"] else ""
    out["findings"] = [dict(f) for f in db().execute(
        "SELECT side, code, points, title, seen FROM findings WHERE business_id = ? ORDER BY points DESC, id",
        (row["id"],))]
    return out


def street() -> list[dict]:
    rows = db().execute("SELECT * FROM businesses WHERE user_id = ?", (session["user_id"],)).fetchall()
    return sorted((describe(r) for r in rows), key=ranking.order)


def body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else abort(400, "Something was missing. Try again.")


def text(data: dict, key: str, limit: int = 200) -> str:
    # Half of an emoji is legal in JSON but can't be stored.
    return str(data.get(key) or "").encode("utf-8", "ignore").decode().strip()[:limit]


# -- accounts ----------------------------------------------------------------

def _account_page(mode: str, problem: str = "", username: str = ""):
    session.setdefault("token", secrets.token_hex(16))
    return render_template("account.html", mode=mode, problem=problem, username=username,
                           token=session["token"]), 400 if problem else 200


def _enter(user_id: int):
    session.clear()
    session["user_id"] = user_id
    session["token"] = secrets.token_hex(16)
    return redirect(url_for("index"))


def register():
    if request.method == "GET":
        return _account_page("register")
    username, password = request.form.get("username", "").strip(), request.form.get("password", "")
    if not 1 <= len(username) <= 40:
        return _account_page("register", "Pick a username of 1 to 40 characters.", username[:40])
    if len(password) < 8:
        return _account_page("register", "Use a password of at least 8 characters.", username)
    try:
        with db():
            new = db().execute("INSERT INTO users (username, hash) VALUES (?, ?)",
                               (username, generate_password_hash(password)))
    except sqlite3.IntegrityError:
        return _account_page("register", "That username is taken.", username)
    return _enter(new.lastrowid)


MAX_WRONG, WRONG_WAIT = 5, 15 * 60
_wrong: dict[tuple, list[float]] = {}  # (username, address) -> when each wrong password was tried


def _too_many(who: tuple) -> bool:
    now = time.monotonic()
    for key in list(_wrong):  # forget old ones, so this can't grow forever
        _wrong[key] = [t for t in _wrong[key] if now - t < WRONG_WAIT]
        if not _wrong[key]:
            del _wrong[key]
    return len(_wrong.get(who, [])) >= MAX_WRONG


def login():
    if request.method == "GET":
        if not db().execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return redirect(url_for("register"))  # first run
        return _account_page("login")
    username = request.form.get("username", "").strip()
    user = db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    who = (username.lower(), request.remote_addr)
    if _too_many(who):
        return _account_page("login", "Too many wrong passwords. Wait 15 minutes, then try again.", username[:40])
    if not user or not check_password_hash(user["hash"], request.form.get("password", "")):
        _wrong.setdefault(who, []).append(time.monotonic())
        return _account_page("login", "That username and password don't match.", username[:40])
    _wrong.pop(who, None)
    return _enter(user["id"])


def logout():
    session.clear()
    return redirect(url_for("login"))


# -- pages -------------------------------------------------------------------

@login_required
def index():
    user = db().execute("SELECT username FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if not user:
        session.clear()
        return redirect(url_for("login"))
    return render_template("index.html", username=user["username"], token=session["token"])


@login_required
def photo_file(business_id: int):
    image = owned(business_id)["photo"] or abort(404, "No photo yet.")
    return Response(image, mimetype="image/jpeg", headers={"Cache-Control": "private, no-cache"})


@login_required
def export():
    """The ranked list as a spreadsheet."""
    out = io.StringIO()
    sheet = csv.writer(out)
    sheet.writerow(["Place", "Name", "Website", "Trade", "Score", "Established", "Outdated", "Your look",
                    "Last visit", "Result", "Notes"])
    for place, b in enumerate(street(), 1):
        last = b["visits"][0] if b["visits"] else {}
        sheet.writerow([_cell(v) for v in (
            place, b["name"], b["website"], b["trade"], b["score"], b["established"], b["outdated"], b["verdict"],
            last.get("day", ""), ranking.VISITED_OUTCOMES.get(last.get("outcome"), ""), last.get("notes", ""))])
    # Excel on Windows needs the mark at the start to read accents correctly.
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=doorway.csv"})


def _cell(value) -> str:
    """Spreadsheets run text that starts like a formula, so take the edge off it."""
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t") else value


# -- the API the page talks to -----------------------------------------------

@login_required
def api_street():
    return jsonify(businesses=street(), photos=photo.available(), ai=photo.available() and ai_look.enabled())


@login_required
def api_add():
    data = body()
    if "list" in data:
        rows = lists.parse(text(data, "list", 500_000))
        if not rows:
            abort(400, "No businesses found. Put one on each line, like: Calloway Bakery, callowaybakery.example")
    else:
        rows = [{"name": text(data, "name"), "website": text(data, "website"), "trade": text(data, "trade"),
                 "reviews": lists.number(data.get("reviews")), "years": lists.number(data.get("years"))}]
        if not rows[0]["name"] and not rows[0]["website"]:
            abort(400, "Type a name or a website.")
        rows[0]["name"] = rows[0]["name"] or lists.name_from(rows[0]["website"])
    have = {(r["name"].lower(), _site(r["website"])) for r in db().execute(
        "SELECT name, website FROM businesses WHERE user_id = ?", (session["user_id"],))}
    left_out = max(0, len(rows) - lists.MAX_ROWS)
    added, skipped = [], 0
    with db():
        for row in rows[:lists.MAX_ROWS]:
            key = (row["name"].lower(), _site(row["website"]))
            if key in have:
                skipped += 1
                continue
            if len(have) >= MAX_BUSINESSES:
                left_out += 1
                continue
            have.add(key)
            if row["website"]:
                try:
                    row["website"] = reader.clean_url(row["website"])
                except reader.CannotRead as why:
                    if len(rows) == 1:
                        abort(400, str(why))
                    # Kept as typed, so the check says it isn't an address instead of "no website".
            new = db().execute(
                "INSERT INTO businesses (user_id, name, website, trade, reviews, years) VALUES (?, ?, ?, ?, ?, ?)",
                (session["user_id"], row["name"], row["website"], row["trade"], row["reviews"], row["years"]))
            added.append(new.lastrowid)
    return jsonify(added=added, skipped=skipped, left_out=left_out)


def _site(website: str) -> str:
    return website.lower().split("://")[-1].removeprefix("www.").rstrip("/")


@login_required
def api_check(business_id: int):
    """Read the homepage now and store what was found."""
    row = owned(business_id)
    result, state, image, look, ai_note = None, "checked", None, None, ""
    if not row["website"]:
        result = checks.no_website(row["reviews"], row["years"])
    else:
        try:
            page = reader.read(row["website"])
            link = "" if row["years"] else checks.about_link(page.url, page.html)
            about = reader.read_extra(link) if link else ""

            def score(html: str) -> checks.Result:
                return checks.check(page.url, html, row["reviews"], row["years"], page.last_modified, about=about)
            result = score(page.html)
        except reader.SiteGone:
            result = checks.gone(row["reviews"], row["years"])
        except reader.CannotRead as why:
            state = "failed"
            result = checks.unread(str(why), row["reviews"], row["years"])
        else:
            shot, look, ai_note = _look(page.url)
            image = shot and shot.image
            if shot and result.problem == checks.NO_TEXT:
                result = score(shot.html)  # its words only appear once its scripts have run
    with db():
        owned(business_id)  # it may have been removed while its site was being read
        db().execute(
            """UPDATE businesses SET state = ?, problem = ?, established = ?, outdated = ?, sure = ?, checked_on = ?,
               ai_score = ?, ai_reasons = ?, ai_note = ?, photo = ? WHERE id = ?""",
            (state, result.problem, result.established, result.outdated, result.sure, date.today().isoformat(),
             look.score if look else None, json.dumps(look.reasons if look else []), ai_note, image, business_id))
        db().execute("DELETE FROM findings WHERE business_id = ?", (business_id,))
        db().executemany("INSERT INTO findings (business_id, side, code, points, title, seen) VALUES (?,?,?,?,?,?)",
                         [(business_id, f.side, f.code, f.points, f.title, f.seen) for f in result.findings])
    return jsonify(describe(owned(business_id)))


def _look(url: str) -> tuple[photo.Photo | None, ai_look.Look | None, str]:
    """The optional extras: a photo of the site, then what the AI makes of it."""
    if not photo.available():
        return None, None, ""
    try:
        shot = photo.take(url)
    except photo.NoPhoto as why:
        return None, None, str(why)
    if not ai_look.enabled():
        return shot, None, ""
    try:
        return shot, ai_look.look(shot.image), ""
    except ai_look.LookUnavailable as why:
        return shot, None, str(why)


@login_required
def api_edit(business_id: int):
    """Change the user's verdict or the facts they typed in."""
    owned(business_id)
    data = body()
    changes = {}
    if "verdict" in data:
        if data["verdict"] not in ("", "dated", "fine"):
            abort(400, "Pick dated or fine.")
        changes["verdict"] = data["verdict"]
    if "name" in data:
        changes["name"] = text(data, "name") or abort(400, "The business needs a name.")
    if "website" in data:
        site = text(data, "website")
        try:
            changes["website"] = reader.clean_url(site) if site else ""
        except reader.CannotRead as why:
            abort(400, str(why))
    if "trade" in data:
        changes["trade"] = text(data, "trade")
    for key in ("reviews", "years"):
        if key in data:
            changes[key] = lists.number(data[key])
    if changes.keys() & {"website", "reviews", "years"}:
        changes["state"] = "waiting"  # the scores no longer match, so the page checks it again
    if changes:
        with db():
            db().execute(f"UPDATE businesses SET {', '.join(f'{k} = ?' for k in changes)} WHERE id = ?",
                         (*changes.values(), business_id))
    return jsonify(describe(owned(business_id)))


@login_required
def api_delete(business_id: int):
    owned(business_id)
    with db():
        db().execute("DELETE FROM businesses WHERE id = ?", (business_id,))
    return jsonify(ok=True)


@login_required
def api_visit(business_id: int):
    owned(business_id)
    data = body()
    if data.get("outcome") not in ranking.VISITED_OUTCOMES:
        abort(400, "Pick how it went.")
    try:
        day = date.fromisoformat(text(data, "day", 10)).isoformat()
    except ValueError:
        abort(400, "Pick the day of the visit.")
    with db():
        db().execute("INSERT INTO visits (business_id, day, spoke_to, outcome, notes) VALUES (?, ?, ?, ?, ?)",
                     (business_id, day, text(data, "spoke_to"), data["outcome"], text(data, "notes", 2000)))
    return jsonify(describe(owned(business_id)))


@login_required
def api_delete_visit(business_id: int, visit_id: int):
    owned(business_id)
    with db():
        db().execute("DELETE FROM visits WHERE id = ? AND business_id = ?", (visit_id, business_id))
    return jsonify(describe(owned(business_id)))


ROUTES = [
    ("/", index, ["GET"]),
    ("/register", register, ["GET", "POST"]),
    ("/login", login, ["GET", "POST"]),
    ("/logout", logout, ["POST"]),
    ("/export.csv", export, ["GET"]),
    ("/photos/<int:business_id>", photo_file, ["GET"]),
    ("/api/street", api_street, ["GET"]),
    ("/api/businesses", api_add, ["POST"]),
    ("/api/businesses/<int:business_id>", api_edit, ["PATCH"]),
    ("/api/businesses/<int:business_id>", api_delete, ["DELETE"]),
    ("/api/businesses/<int:business_id>/check", api_check, ["POST"]),
    ("/api/businesses/<int:business_id>/visits", api_visit, ["POST"]),
    ("/api/businesses/<int:business_id>/visits/<int:visit_id>", api_delete_visit, ["DELETE"]),
]


def main():
    """`doorway` starts it for one person on their own computer."""
    print("Doorway is at http://127.0.0.1:5050  (press Control-C to stop)")
    create_app().run(host="127.0.0.1", port=5050, threaded=True)


if __name__ == "__main__":
    main()
