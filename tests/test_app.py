import re

import pytest

from doorway import ai_look, photo, reader
from doorway import app as web
from doorway.app import create_app
from doorway.reader import CannotRead, Homepage, SiteGone

OLD = ("<html><body><center><font>Since 1978</font></center>" + "<p>We bake bread for the whole county every morning.</p>" * 4
       + "&copy; 2011</body></html>")


@pytest.fixture
def pages(monkeypatch):
    """What the internet holds during a test: address -> homepage or error."""
    known = {}

    def read(url, client=None):
        found = known.get(url, CannotRead("There's no website at that address."))
        if isinstance(found, Exception):
            raise found
        return Homepage(url, found, None)

    monkeypatch.setattr(reader, "read", read)
    monkeypatch.setattr(reader, "read_extra", lambda url: known.get(url, ""))
    monkeypatch.setattr(photo, "available", lambda: False)
    return known


@pytest.fixture
def app(tmp_path, pages):
    return create_app(tmp_path / "test.db", secret="test")


def join(app, name="ana"):
    client = app.test_client()
    token = re.search(r'name="token" value="(\w+)"', client.get("/register").text)[1]
    answer = client.post("/register", data={"token": token, "username": name, "password": "longenough"})
    assert answer.status_code == 302
    client.environ_base["HTTP_X_DOORWAY"] = "1"
    return client


@pytest.fixture
def me(app):
    return join(app)


def add(client, **data):
    return client.post("/api/businesses", json=data).json["added"][0]


def check(client, id):
    return client.post(f"/api/businesses/{id}/check").json


def test_first_visit_leads_to_making_an_account(app):
    client = app.test_client()
    assert client.get("/").location == "/login"
    assert client.get("/login").location == "/register"


def test_log_out_and_back_in(app, me):
    token = re.search(r'name="token" value="(\w+)"', me.get("/").text)[1]
    me.post("/logout", data={"token": token})
    assert me.get("/api/street").status_code == 401
    token = re.search(r'name="token" value="(\w+)"', me.get("/login").text)[1]
    assert me.post("/login", data={"token": token, "username": "ana", "password": "wrong"}).status_code == 400
    assert me.post("/login", data={"token": token, "username": "ANA", "password": "longenough"}).status_code == 302


def test_changes_from_other_websites_are_refused(app, me):
    del me.environ_base["HTTP_X_DOORWAY"]
    assert me.post("/api/businesses", json={"name": "X"}).status_code == 400
    assert me.post("/logout", data={}).status_code == 400


def test_add_check_and_read_the_evidence(me, pages):
    pages["https://calloway.example"] = OLD
    id = add(me, name="Calloway Bakery", website="calloway.example", reviews="1,204")
    b = check(me, id)
    assert (b["state"], b["established"], b["outdated"]) == ("checked", 5, 5) and b["score"] == 25
    assert any("1978" in f["seen"] for f in b["findings"])
    assert me.get("/api/street").json["businesses"] == [b]


def test_no_website_a_gone_one_and_an_unreadable_one(me, pages):
    pages["https://gone.example"] = SiteGone("gone")
    assert check(me, add(me, name="None"))["outdated"] == 5
    assert check(me, add(me, name="Gone", website="gone.example"))["outdated"] == 5
    b = check(me, add(me, name="Shy", website="shy.example", reviews=150))
    assert (b["state"], b["outdated"], b["established"]) == ("failed", 0, 2) and b["problem"]


def test_a_verdict_beats_the_score(me, pages):
    pages["https://old.example"] = OLD
    old, plain = add(me, name="Old", website="old.example"), add(me, name="Plain", website="shy.example")
    check(me, old), check(me, plain)
    names = lambda: [b["name"] for b in me.get("/api/street").json["businesses"]]
    assert names() == ["Old", "Plain"]
    assert me.patch(f"/api/businesses/{plain}", json={"verdict": "dated"}).json["outdated"] == 4
    assert names() == ["Plain", "Old"]
    assert me.patch(f"/api/businesses/{old}", json={"verdict": "fine"}).json["score"] == 0
    assert me.patch(f"/api/businesses/{old}", json={"verdict": "ugly"}).status_code == 400


def test_visits(me):
    id = add(me, name="Shop")
    b = me.post(f"/api/businesses/{id}/visits", json={"day": "2026-12-30", "outcome": "no", "spoke_to": "Sam", "notes": "Busy"}).json
    assert b["group"] == 3 and b["visits"][0]["spoke_to"] == "Sam"
    assert me.post(f"/api/businesses/{id}/visits", json={"day": "soon", "outcome": "no"}).status_code == 400
    assert me.post(f"/api/businesses/{id}/visits", json={"day": "2026-12-30", "outcome": "x"}).status_code == 400
    assert me.delete(f"/api/businesses/{id}/visits/{b['visits'][0]['id']}").json["visits"] == []


def test_a_list_skips_repeats(me):
    rows = "Calloway Bakery, calloway.example\nOrtega Roofing, ortega.example\nCalloway Bakery, https://www.calloway.example/"
    answer = me.post("/api/businesses", json={"list": rows}).json
    assert (len(answer["added"]), answer["skipped"]) == (2, 1)
    assert me.post("/api/businesses", json={"list": " \n "}).status_code == 400


def test_editing_the_facts_asks_for_a_new_check(me):
    id = add(me, name="Shop")
    check(me, id)
    assert me.patch(f"/api/businesses/{id}", json={"trade": "Books"}).json["state"] == "checked"
    assert me.patch(f"/api/businesses/{id}", json={"years": "30"}).json["state"] == "waiting"
    assert me.patch(f"/api/businesses/{id}", json={"website": "javascript:alert(1)"}).status_code == 400


def test_people_only_see_and_change_their_own(app, me):
    id = add(me, name="Mine")
    other = join(app, "ben")
    assert other.get("/api/street").json["businesses"] == []
    for method, path in [("post", "/check"), ("patch", ""), ("delete", ""), ("post", "/visits"), ("delete", "/visits/1")]:
        assert getattr(other, method)(f"/api/businesses/{id}{path}", json={}).status_code == 404
    assert other.get(f"/photos/{id}").status_code == 404
    assert me.delete(f"/api/businesses/{id}").json == {"ok": True}


def test_the_spreadsheet_never_starts_a_formula(me):
    add(me, name="=HYPERLINK(1)")
    assert "'=HYPERLINK(1)" in me.get("/export.csv").text


def test_photo_and_ai_look(me, pages, monkeypatch):
    pages["https://old.example"] = OLD
    id = add(me, name="Old", website="old.example")
    monkeypatch.setattr(photo, "available", lambda: True)
    monkeypatch.setattr(photo, "take", lambda url: photo.Photo(b"jpeg", OLD))
    assert check(me, id)["ai_score"] is None  # no key: a photo and nothing else
    assert me.get(f"/photos/{id}").data == b"jpeg"
    monkeypatch.setattr(ai_look, "enabled", lambda: True)
    monkeypatch.setattr(ai_look, "look", lambda image: ai_look.Look(2, ["Small text"], "m"))
    b = check(me, id)
    assert (b["ai_score"], b["ai_reasons"], b["code_outdated"], b["outdated"]) == (2, ["Small text"], 5, 4)

    def busy(image):
        raise ai_look.LookUnavailable("Busy.")
    monkeypatch.setattr(ai_look, "look", busy)
    b = check(me, id)
    assert (b["ai_note"], b["outdated"], b["state"]) == ("Busy.", 5, "checked")


def test_a_page_built_by_scripts_is_read_in_the_browser(me, pages, monkeypatch):
    pages["https://scripts.example"] = "<body><div id=app></div><script src=x.js></script></body>"
    id = add(me, name="Scripts", website="scripts.example")
    assert "almost no readable text" in check(me, id)["problem"]
    monkeypatch.setattr(photo, "available", lambda: True)
    monkeypatch.setattr(photo, "take", lambda url: photo.Photo(b"jpeg", OLD))
    b = check(me, id)
    assert (b["problem"], b["outdated"]) == ("", 5)


def test_the_about_page_fills_in_missing_years(me, pages):
    pages["https://a.example"] = OLD.replace("Since 1978", "Hi") .replace("</body>", '<a href="/about-us">About</a></body>')
    pages["https://a.example/about-us"] = "<body>Founded in 1990 by two sisters.</body>"
    b = check(me, add(me, name="A", website="a.example"))
    assert b["established"] == 3 and any(f["seen"].startswith("About page") for f in b["findings"])


def test_wrong_passwords_run_out(app, me, monkeypatch):
    monkeypatch.setattr(web, "_wrong", {})
    client = app.test_client()
    token = re.search(r'name="token" value="(\w+)"', client.get("/login").text)[1]
    def enter(password):
        return client.post("/login", data={"token": token, "username": "ana", "password": password})
    for _ in range(5):
        assert "match" in enter("wrong").text
    assert "Too many" in enter("longenough").text
    monkeypatch.setattr(web, "WRONG_WAIT", 0)
    assert enter("longenough").status_code == 302


def test_scripts_are_served_as_javascript(app):
    """Browsers refuse to run a module that a Windows computer calls plain text."""
    assert app.test_client().get("/static/app.js").mimetype == "text/javascript"


def test_the_spreadsheet_opens_with_accents_in_excel(me):
    assert me.get("/export.csv").data.startswith(b"\xef\xbb\xbf")


def test_odd_input_is_refused_without_a_crash(app, me):
    assert app.test_client().post("/login", data={"token": "\u00e9"}).status_code == 400
    assert me.post("/api/businesses", json={"name": "A", "reviews": "9" * 5000}, headers={"X-Doorway": "1"}).status_code == 200


def test_removing_a_business_while_its_site_is_being_read(me, monkeypatch):
    here = {"X-Doorway": "1"}
    number = me.post("/api/businesses", json={"name": "A", "website": "a.example"}, headers=here).json["added"][0]

    def slow(url):
        with me.application.app_context(), web.db() as database:
            database.execute("DELETE FROM businesses")
        return Homepage(url, OLD, None)
    monkeypatch.setattr(reader, "read", slow)
    assert me.post(f"/api/businesses/{number}/check", headers=here).status_code == 404


def test_a_list_says_what_it_left_out(me):
    here = {"X-Doorway": "1"}
    answer = me.post("/api/businesses", json={"list": "\n".join(f"Shop {n}" for n in range(203))}, headers=here).json
    assert (len(answer["added"]), answer["left_out"]) == (200, 3)


def test_a_mistyped_address_is_not_called_no_website(me):
    here = {"X-Doorway": "1"}
    rows = "name,website\nTypo Co,www.typo co.com\nNone Co,n/a"
    typo, none = (me.post(f"/api/businesses/{n}/check", headers=here).json
                  for n in me.post("/api/businesses", json={"list": rows}, headers=here).json["added"])
    assert (typo["state"], typo["outdated"]) == ("failed", 0)
    assert (none["state"], none["outdated"]) == ("checked", 5)


def test_impossible_ids_and_broken_letters(me):
    here = {"X-Doorway": "1"}
    assert me.post(f"/api/businesses/{10 ** 30}/check", headers=here).status_code == 404
    assert me.post("/api/businesses", data=b'{"name":"A\\ud800"}', content_type="application/json", headers=here).status_code == 200
