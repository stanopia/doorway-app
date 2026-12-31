"""Every Gemini answer here is simulated; no test calls the real service."""

import json

import httpx
import pytest

from doorway import ai_look, settings

KEY = "test-key-not-real"


def reply(answer, status=200, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return httpx.Response(status, json={"candidates": [{"content": {"parts": [
            {"text": "thinking", "thought": True}, {"text": text}]}}]})
    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)


GOOD = {"can_judge": True, "score": 4, "reasons": ["Tiny text", "Beveled buttons"]}


def test_off_without_a_key():
    assert not ai_look.enabled()
    with pytest.raises(ai_look.LookUnavailable, match="off"):
        ai_look.look(b"img", client=reply(GOOD))


def test_reads_a_good_answer_and_keeps_the_key_out_of_the_url(key):
    seen = []
    result = ai_look.look(b"img", client=reply(GOOD, seen=seen))
    assert (result.score, result.reasons) == (4, GOOD["reasons"])
    assert KEY not in str(seen[0].url) and KEY not in seen[0].content.decode()
    assert seen[0].headers["x-goog-api-key"] == KEY


def test_fenced_json_is_read(key):
    assert ai_look.look(b"img", client=reply(f"```json\n{json.dumps(GOOD)}\n```")).score == 4


@pytest.mark.parametrize("answer", [
    "not json", "[]", {"score": 9, "reasons": ["x"]}, {"score": True, "reasons": ["x"]},
    {"score": 3, "reasons": []}, {"score": 3}, {"can_judge": False, "score": 5, "reasons": ["Parked"]}])
def test_unusable_answers_give_no_score(key, answer):
    with pytest.raises(ai_look.LookUnavailable):
        ai_look.look(b"img", client=reply(answer))


@pytest.mark.parametrize("status,words", [(429, "limit"), (400, "key"), (404, "GEMINI_MODEL"), (503, "later")])
def test_failures_are_explained_without_the_key(key, status, words):
    with pytest.raises(ai_look.LookUnavailable, match=words) as e:
        ai_look.look(b"img", client=reply(KEY, status))
    assert KEY not in str(e.value)


def test_no_connection(key):
    def down(request):
        raise httpx.ConnectError("down")
    with pytest.raises(ai_look.LookUnavailable, match="reach"):
        ai_look.look(b"img", client=httpx.Client(transport=httpx.MockTransport(down)))


def test_key_can_come_from_either_file():
    local, home = settings.ENV_FILES
    home.write_text(f"# note\nGEMINI_API_KEY = \u201c{KEY}\u201d\n", encoding="utf-8")
    local.write_text("GEMINI_API_KEY=\n")  # blank here must not hide the other file
    assert settings.get("GEMINI_API_KEY") == KEY
    home.write_text("GEMINI_API_KEY=\n")
    assert not ai_look.enabled()


def test_a_busy_model_falls_back_to_the_next(key):
    asked = []

    def handler(request):
        asked.append(request.url.path)
        if len(asked) == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(GOOD)}]}}]})
    result = ai_look.look(b"img", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert result.model == ai_look.MODELS[1] and len(asked) == 2


def test_a_chosen_model_is_the_only_one_tried(key, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "my-model")
    seen = []
    with pytest.raises(ai_look.LookUnavailable):
        ai_look.look(b"img", client=reply("", 503, seen))
    assert len(seen) == 1


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
def test_key_survives_how_windows_saves_text(tmp_path, monkeypatch, encoding):
    file = tmp_path / ".env"
    file.write_text(f"GEMINI_API_KEY=\u201c{KEY}\u201d\n", encoding=encoding)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(settings, "ENV_FILES", [file])
    assert settings.get("GEMINI_API_KEY") == KEY
