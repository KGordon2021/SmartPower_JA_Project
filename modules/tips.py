"""Matching saving tips to a household.

Two methods live here so they can be compared:

  baseline_tips  - the no-AI comparison: the same three tips every time.
  match_tips     - the rules engine: a tip fires when the appliance it
                   names is present AND is a big enough share of the
                   household total.

Both return the same shape, so the evaluation can score them the same way.
"""

import re

from modules.storage import load_json


def load_tips(tips_file):
    tips = load_json(tips_file, [])
    if not tips:
        raise ValueError(f"No tips found in {tips_file}.")
    return tips


def tips_by_id(tips):
    index = {}
    for tip in tips:
        index[tip["id"]] = tip
    return index


def _singular(word):
    """Crude plural stripper, as used in the SmartBudget JA knowledge service."""
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _normalise(text):
    """'LED bulbs' -> ' led bulb '  so keywords match whole words only."""
    words = [_singular(word) for word in re.findall(r"[a-z0-9]+", text.lower())]
    return " " + " ".join(words) + " "


def _matches_appliance(tip, appliance_name):
    """True when a keyword appears as a whole word (or phrase) in the name.

    Whole words matter: a plain substring test would match the keyword
    "ac" inside "washing machine".
    """
    name = _normalise(appliance_name)
    for keyword in tip.get("appliance_keywords") or []:
        if _normalise(keyword).strip() and _normalise(keyword) in name:
            return True
    return False


def match_tips(rows, tips, limit=3):
    """Rules engine. `rows` is the output of energy.breakdown()."""
    matches = []

    for row in rows:
        for tip in tips:
            if not tip.get("appliance_keywords"):
                continue  # generic tips never fire on a rule
            if not _matches_appliance(tip, row["name"]):
                continue

            min_share = tip.get("trigger", {}).get("min_share", 0.0)
            if row["share"] < min_share:
                continue

            matches.append({
                "tip": tip,
                "appliance": row["name"],
                "share": row["share"],
                "min_share": min_share,
                "reason": (
                    f"{row['name']} uses "
                    f"{row['share'] * 100:.0f}% of this household's electricity."
                )
            })

    # Biggest user first; within one appliance, the more demanding
    # (higher min_share) tip first, because it is the more specific advice.
    matches.sort(key=lambda m: (m["share"], m["min_share"]), reverse=True)

    chosen = []
    seen = set()
    for match in matches:
        if match["tip"]["id"] in seen:
            continue
        seen.add(match["tip"]["id"])
        chosen.append(match)
        if len(chosen) >= limit:
            break
    return chosen


def baseline_tips(tips, baseline_ids, limit=3):
    """The no-AI comparison: the same generally useful tips for everyone."""
    index = tips_by_id(tips)
    chosen = []
    for tip_id in baseline_ids:
        if tip_id in index:
            chosen.append({
                "tip": index[tip_id],
                "appliance": None,
                "share": 0.0,
                "min_share": 0.0,
                "reason": "General advice, shown to every household."
            })
        if len(chosen) >= limit:
            break
    return chosen


def tip_ids(matches):
    return [match["tip"]["id"] for match in matches]
