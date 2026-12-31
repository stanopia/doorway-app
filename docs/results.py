"""Work out the README's accuracy numbers again from results.csv.

    python docs/results.py

Each row is one real homepage with its name left out: which half it was in, whether it
looked dated, and what each version scored it. The ranges are 95% bootstrap intervals.
"""

import csv
import random
from math import comb
from pathlib import Path

ROWS = [r for r in csv.DictReader(Path(__file__).with_name("results.csv").open(encoding="utf-8"))
        if r["half"] == "kept aside"]
DATED = [r["looks_dated"] == "yes" for r in ROWS]


def with_ai(row: dict) -> float:
    code = int(row["version2_score"])
    return int((code + int(row["ai_score"])) / 2 + 0.5) if row["ai_score"] else code


# name -> (what the ranking uses, what the 2-point cut uses)
VERSIONS = {
    "Version 1": ([int(r["version1_points"]) for r in ROWS],) * 2,
    "Version 2": ([float(r["version2_points"]) for r in ROWS], [int(r["version2_score"]) for r in ROWS]),
    "Version 2 with the AI look": ([with_ai(r) for r in ROWS],) * 2,
}


def ranks_right(scores: list, dated: list) -> float:
    """The chance that a dated site scores above a good one. Ties count half."""
    old = [s for s, d in zip(scores, dated, strict=True) if d]
    good = [s for s, d in zip(scores, dated, strict=True) if not d]
    return sum((a > b) + (a == b) / 2 for a in old for b in good) / (len(old) * len(good))


def interval(scores: list) -> tuple[float, float]:
    """Draw the dated and the good sites again, with repeats, 2,000 times."""
    draw = random.Random(1)
    old = [s for s, d in zip(scores, DATED, strict=True) if d]
    good = [s for s, d in zip(scores, DATED, strict=True) if not d]
    labels = [True] * len(old) + [False] * len(good)
    runs = sorted(ranks_right(draw.choices(old, k=len(old)) + draw.choices(good, k=len(good)), labels)
                  for _ in range(2000))
    return runs[50], runs[1949]


def by_luck(before: list, after: list) -> float:
    """How often luck alone gives a gap this big between two versions (exact McNemar test)."""
    won = sum(d and a >= 2 > b for b, a, d in zip(before, after, DATED, strict=True))
    lost = sum(d and b >= 2 > a for b, a, d in zip(before, after, DATED, strict=True))
    n = won + lost
    return min(1, 2 * sum(comb(n, k) for k in range(min(won, lost) + 1)) / 2 ** n) if n else 1


if __name__ == "__main__":
    print(f"{len(ROWS)} homepages kept aside, {sum(DATED)} of them dated\n")
    for name, (order, cut) in VERSIONS.items():
        caught = sum(s >= 2 and d for s, d in zip(cut, DATED, strict=True))
        wrong = sum(s >= 2 and not d for s, d in zip(cut, DATED, strict=True))
        low, high = interval(order)
        print(f"{name}: caught {caught}, wrongly flagged {wrong}, "
              f"ranks right {ranks_right(order, DATED):.0%} (likely {low:.0%} to {high:.0%})")
    print(f"\nChance that luck alone explains version 2 catching more: "
          f"{by_luck(VERSIONS['Version 1'][1], VERSIONS['Version 2'][1]):.0%}")
