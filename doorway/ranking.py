"""Put the doors in order. The rules people argue about live here, in one place."""

VISITED_OUTCOMES = {
    "interested": "Interested",
    "later": "Come back later",
    "no": "Not interested",
    "closed": "Nobody there",
}
STILL_TO_DO = ("later", "closed")  # these stay in line for another knock


def outdated(code_score: int, ai_score: int | None, verdict: str) -> int:
    """The user's own look beats everything. Otherwise the AI, which sees the page,
    and the code checks, which read it, count the same."""
    if verdict == "fine":
        return 0
    score = code_score if ai_score is None else int((code_score + ai_score) / 2 + 0.5)
    return max(score, 4) if verdict == "dated" else score


def group(verdict: str, last_outcome: str) -> int:
    """0 is the front of the street, 3 the back."""
    if last_outcome and last_outcome not in STILL_TO_DO:
        return 3
    return {"dated": 0, "": 1, "fine": 2}[verdict]


def order(business: dict) -> tuple:
    return (business["group"], -business["score"], -business["outdated"], -business["reviews"],
            business["name"].lower())
