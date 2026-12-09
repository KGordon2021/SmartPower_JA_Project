"""Saved explanations: model answers kept so the demo needs no live model.

tests/save_demo_explanations.py asks the model once, on a machine where
Ollama is running, and saves each clean answer to models/. The Ask the
advisor screen then uses a saved answer when the model is off.

A saved answer is used only when it still fits exactly what was asked: the
same question, the same retrieved tips in the same order, and the same
household context. The context must match because an answer can quote the
household's own figures, so it must never be shown for a different
household or after the tips library changes. The answer is also run through
check_answer() again before it is shown.

A missing or unreadable file is never an error: it means nothing is saved.
"""

from datetime import date

from modules import advisor
from modules.storage import DataFileError, load_json


def load_saved(path):
    """The saved data, or None when the file is missing or unusable."""
    try:
        data = load_json(path, None)
    except (DataFileError, OSError):
        return None
    if not isinstance(data, dict) or not isinstance(
        data.get("explanations"), list
    ):
        return None
    return data


def normalise_question(question):
    """Lower case, with surrounding and repeated spaces removed."""
    return " ".join(str(question).lower().split())


def tip_ids(passages):
    """The retrieved tip IDs, in the order retrieval ranked them."""
    return [tip["id"] for _, tip in passages]


def find_entry(saved, question, passages, context):
    """The saved entry for this exact question, tips and context, or None."""
    if not saved:
        return None
    wanted = normalise_question(question)
    ids = tip_ids(passages)
    for entry in saved.get("explanations", []):
        if not isinstance(entry, dict):
            continue
        if (normalise_question(entry.get("question", "")) == wanted
                and entry.get("tip_ids") == ids
                and entry.get("context") == context):
            return entry
    return None


def saved_answer(saved, question, passages, context=None):
    """A saved answer that is safe to show, or None.

    Returns {"answer", "checks", "model", "saved_on"}. The checks are run
    again now: if the answer would be withheld, nothing is returned and
    the screen shows the tips as it does for any other failed answer.
    """
    entry = find_entry(saved, question, passages, context)
    if not entry or not isinstance(entry.get("answer"), str):
        return None
    checks = advisor.check_answer(entry["answer"], question, passages, context)
    if checks["withheld_because"]:
        return None
    return {
        "answer": entry["answer"],
        "checks": checks,
        "model": saved.get("model", ""),
        "saved_on": saved.get("saved_on", "")
    }


def caption(hit):
    """The line shown under a saved answer."""
    when = ""
    try:
        day = date.fromisoformat(hit["saved_on"])
        when = f" on {day.day} {day:%B %Y}"
    except (ValueError, TypeError):
        pass
    model = f" by {hit['model']}" if hit["model"] else ""
    return (
        "Saved answer: the local model is off. "
        f"Worded{model}{when} and checked against the tips."
    )
