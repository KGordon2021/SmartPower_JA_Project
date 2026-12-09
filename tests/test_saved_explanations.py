"""Saved explanations: when a saved answer may be used.

The data here is written by hand, except in the last test, which reads
the saved demo answers. None of these tests needs Ollama.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import saved

TIP_AC = {
    "id": "TIP-AC-01",
    "appliance_keywords": ["air conditioner", "ac"],
    "text": "Set the air conditioner thermostat to 20 to 22 degrees Celsius "
            "and run a ceiling fan with it, so the room feels cooler.",
    "category": "Cooling",
    "source": "test"
}
TIP_FILTER = {
    "id": "TIP-AC-02",
    "appliance_keywords": ["air conditioner", "ac"],
    "text": "Clean or replace the air conditioner filter every month.",
    "category": "Cooling",
    "source": "test"
}

QUESTION = "How can I cut my air conditioner bill?"
PASSAGES = [(0.3, TIP_AC), (0.2, TIP_FILTER)]
CONTEXT = "- Air conditioner: 360 kWh per month (60% of the total)"
ANSWER = ("Set the air conditioner thermostat to 20 to 22 degrees Celsius "
          "and run a ceiling fan with it [TIP-AC-01]. Clean the filter "
          "every month [TIP-AC-02].")


def saved_data(answer=ANSWER):
    return {
        "model": "llama3.2:3b",
        "saved_on": "2026-11-28",
        "explanations": [{
            "question": QUESTION,
            "answer": answer,
            "tip_ids": ["TIP-AC-01", "TIP-AC-02"],
            "context": CONTEXT
        }]
    }


def test_an_exact_match_is_a_hit():
    hit = saved.saved_answer(saved_data(), QUESTION, PASSAGES, CONTEXT)
    assert hit["answer"] == ANSWER
    assert hit["checks"]["withheld_because"] == []
    assert hit["model"] == "llama3.2:3b"
    assert hit["saved_on"] == "2026-11-28"


def test_case_and_extra_spaces_in_the_question_are_ignored():
    typed = "  how can  I CUT my air conditioner   bill?  "
    assert saved.saved_answer(saved_data(), typed, PASSAGES, CONTEXT)


def test_a_different_household_context_is_not_a_hit():
    other = "- Air conditioner: 90 kWh per month (30% of the total)"
    assert saved.saved_answer(saved_data(), QUESTION, PASSAGES, other) is None
    assert saved.saved_answer(saved_data(), QUESTION, PASSAGES, None) is None


def test_different_retrieved_tips_are_not_a_hit():
    # A changed library: another tip, or the same tips in another order.
    only_one = [(0.3, TIP_AC)]
    swapped = [(0.3, TIP_FILTER), (0.2, TIP_AC)]
    assert saved.saved_answer(saved_data(), QUESTION, only_one, CONTEXT) is None
    assert saved.saved_answer(saved_data(), QUESTION, swapped, CONTEXT) is None


def test_a_different_question_is_not_a_hit():
    other = "Is my fridge too old?"
    assert saved.saved_answer(saved_data(), other, PASSAGES, CONTEXT) is None


def test_a_saved_answer_that_fails_the_checks_is_not_used():
    # An invented figure: the answer is checked again before it is shown.
    bad = "Set the thermostat to 18 degrees [TIP-AC-01]."
    data = saved_data(bad)
    assert saved.find_entry(data, QUESTION, PASSAGES, CONTEXT) is not None
    assert saved.saved_answer(data, QUESTION, PASSAGES, CONTEXT) is None


def test_a_missing_file_means_nothing_saved(tmp_path):
    assert saved.load_saved(tmp_path / "nothing_here.json") is None
    assert saved.saved_answer(None, QUESTION, PASSAGES, CONTEXT) is None


def test_an_unreadable_or_odd_file_means_nothing_saved(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{ not json", encoding="utf-8")
    assert saved.load_saved(broken) is None

    wrong_shape = tmp_path / "wrong_shape.json"
    wrong_shape.write_text(json.dumps(["a", "list"]), encoding="utf-8")
    assert saved.load_saved(wrong_shape) is None


def test_a_saved_file_is_read_back(tmp_path):
    path = tmp_path / "saved.json"
    path.write_text(json.dumps(saved_data()), encoding="utf-8")
    data = saved.load_saved(path)
    assert saved.saved_answer(data, QUESTION, PASSAGES, CONTEXT)


def test_the_caption_names_the_model_and_the_date():
    hit = saved.saved_answer(saved_data(), QUESTION, PASSAGES, CONTEXT)
    assert saved.caption(hit) == (
        "Saved answer: the local model is off. Worded by llama3.2:3b on "
        "28 November 2026 and checked against the tips."
    )


def test_an_uploaded_bill_stops_the_demo_answers_matching():
    # The demo answers were saved for the starting kWh on Inside your
    # bill. A bill shares different kWh out, so the context no longer
    # matches.
    import config
    from modules import advisor
    from modules.storage import load_json

    appliances = load_json(config.HOUSEHOLD_FILE, None)["appliances"]
    demo = saved.load_saved(config.SAVED_EXPLANATIONS_FILE)
    plain = advisor.household_context(appliances, config.DEFAULT_KWH)
    billed = advisor.household_context(appliances, billed_kwh=232.68)
    assert plain != billed
    assert not any(
        entry["context"] == billed for entry in demo["explanations"]
    )
