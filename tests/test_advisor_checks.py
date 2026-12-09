"""The checks on the model's answers, and the topic gate.

Every answer here is written by hand, so none of these tests needs
Ollama. The model's real answers are checked by tests/check_citations.py.
"""

import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import advisor

# A small hand-written library, so these tests do not move when
# data/demo/tips.json is edited.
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
# The wording that once made the advisor answer an income tax question.
TIP_EVERY_YEAR = {
    "id": "TIP-GEN-04",
    "appliance_keywords": [],
    "text": "Arrange maintenance by a qualified technician for your "
            "appliances every year.",
    "category": "General",
    "source": "test"
}

PASSAGES = [(0.3, TIP_AC)]
QUESTION = "How can I cut my air conditioner bill?"


# --- Citations --------------------------------------------------------

def test_a_clean_answer_passes():
    answer = ("Set the air conditioner thermostat to 20 to 22 degrees "
              "Celsius and run a ceiling fan with it [TIP-AC-01].")
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["withheld_because"] == []
    assert checks["weak_sentences"] == []
    assert checks["cited"] == ["TIP-AC-01"]


def test_an_answer_that_cites_nothing_is_withheld():
    answer = "Set the thermostat to 20 to 22 degrees and run a ceiling fan."
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["cited"] == []
    assert checks["withheld_because"] != []


def test_an_invented_tip_id_is_withheld():
    answer = "Run a ceiling fan [TIP-AC-01] and close the curtains [TIP-AC-09]."
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["invented"] == ["TIP-AC-09"]
    assert checks["withheld_because"] != []


# --- Numbers ----------------------------------------------------------

def test_an_invented_number_is_caught():
    answer = "Set the thermostat to 18 degrees [TIP-AC-01]."
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["unsupported_numbers"] == ["18"]
    assert checks["withheld_because"] != []


def test_an_invented_saving_in_jamaican_dollars_is_caught():
    answer = "This will save you J$2,500 a month [TIP-AC-01]."
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["unsupported_numbers"] == ["2500"]


def test_numbers_from_the_tip_the_context_and_the_question_are_allowed():
    question = "Is 24 degrees a good setting for my air conditioner?"
    context = "- Air conditioner: 360 kWh per month (60% of the total)"
    answer = ("Your air conditioner uses 360 kWh a month, 60% of the total. "
              "24 is fine, or set it to 20 to 22 degrees with a ceiling fan "
              "[TIP-AC-01].")
    checks = advisor.check_answer(answer, question, PASSAGES, context)
    assert checks["unsupported_numbers"] == []


def test_tip_id_digits_are_not_counted_as_numbers():
    passages = [(0.3, TIP_AC), (0.2, TIP_FILTER)]
    answer = "Use a ceiling fan [TIP-AC-01] and clean the filter [TIP-AC-02]."
    checks = advisor.check_answer(answer, QUESTION, passages)
    assert checks["unsupported_numbers"] == []
    assert advisor.numbers_in("See TIP-AC-07.") == set()


def test_money_commas_decimals_percentages_and_ranges_are_read():
    found = advisor.numbers_in("J$1,500.50, then 20%, then 20-22, then 0.5")
    assert found == {1500.5, 20.0, 22.0, 0.5}


def test_spelled_out_numbers_count_only_before_a_unit():
    assert advisor.numbers_in("run it for two hours") == {2.0}
    assert advisor.numbers_in("switch it on one hour before") == {1.0}
    # "one" as a pronoun, and counting the tips, are not figures.
    assert advisor.numbers_in("one of the largest loads") == set()
    assert advisor.numbers_in("these two tips together") == set()


def test_a_spelled_out_number_from_the_answer_is_checked():
    answer = "Run the ceiling fan for three hours [TIP-AC-01]."
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["unsupported_numbers"] == ["3"]


def test_numbered_list_markers_are_not_figures():
    answer = ("1. Set the thermostat to 20 to 22 degrees [TIP-AC-01].\n"
              "2. Run a ceiling fan with it.")
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    assert checks["unsupported_numbers"] == []


# --- Wording support --------------------------------------------------

def test_an_unsupported_sentence_is_flagged():
    answer = ("Run a ceiling fan with the air conditioner [TIP-AC-01]. "
              "Solar panels on your roof will pay for themselves quickly.")
    checks = advisor.check_answer(answer, QUESTION, PASSAGES)
    flagged = [sentence for sentence, _ in checks["weak_sentences"]]
    assert flagged == ["Solar panels on your roof will pay for themselves quickly."]
    # Weak wording is a caution, not a reason to withhold the answer.
    assert checks["withheld_because"] == []


def test_the_no_advice_sentence_is_not_flagged():
    for answer in [
        "I do not have advice on that.",
        "Sorry, I don't have any advice on that question.",
        "There is no advice on that in these tips [TIP-AC-01].",
    ]:
        assert advisor.weak_sentences(
            answer, advisor.source_text(QUESTION, PASSAGES), cutoff=0.9
        ) == [], answer


def test_light_stemming_joins_plural_and_verb_forms():
    from modules.words import normalise_word

    for group in [
        ["bulb", "bulbs"],
        ["wash", "washing"],
        ["save", "saves", "saving", "savings"],
        ["set", "setting", "settings"],
        ["plug", "plugged"],
        ["need", "needs", "needed"],
        ["glass", "glasses"],
    ]:
        assert len({normalise_word(word) for word in group}) == 1, group


def test_plural_and_verb_forms_count_as_support():
    # "setting", "thermostats" and "fans" are not in the tip, but "set",
    # "thermostat" and "fan" are.
    sources = advisor.source_text(QUESTION, PASSAGES)
    assert advisor.wording_support(
        "Setting thermostats and running fans", advisor.content_words(sources)
    ) == 1.0


# --- Topic gate (modules/retrieval.py) --------------------------------

def test_the_topic_gate_declines_income_tax_against_every_year():
    pytest.importorskip("sklearn", reason="scikit-learn is needed for retrieval")
    from modules.retrieval import TipIndex

    index = TipIndex([TIP_AC, TIP_EVERY_YEAR])
    question = "How much income tax do I have to pay this year?"
    # The threshold alone lets it through, on the shared word "year"...
    assert index.search(question, config.DECLINE_THRESHOLD, topic_gate=False)
    # ...the gate does not, because "year" is not an electricity word.
    assert index.search(question, config.DECLINE_THRESHOLD) == []


def test_the_topic_gate_keeps_an_on_topic_match():
    pytest.importorskip("sklearn", reason="scikit-learn is needed for retrieval")
    from modules.retrieval import TipIndex

    index = TipIndex([TIP_AC, TIP_EVERY_YEAR])
    results = index.search(QUESTION, config.DECLINE_THRESHOLD)
    assert [tip["id"] for _, tip in results] == ["TIP-AC-01"]


# --- Model topic check (mocked, no Ollama) ----------------------------

class FakeResponse:
    def __init__(self, reply):
        self.reply = reply

    def raise_for_status(self):
        pass

    def json(self):
        return {"response": self.reply}


def test_yes_no_parsing_is_strict():
    assert advisor.parse_yes_no("Yes.") is True
    assert advisor.parse_yes_no(" **No**") is False
    assert advisor.parse_yes_no("no, it is about tax") is False
    assert advisor.parse_yes_no("I think so") is None
    assert advisor.parse_yes_no("Maybe yes") is None
    assert advisor.parse_yes_no("") is None


def test_the_topic_check_reads_the_model_reply(monkeypatch):
    sent = {}

    def fake_post(url, json, timeout):
        sent.update(json)
        return FakeResponse(replies.pop(0))

    replies = ["Yes", "No.", "It depends on the question."]
    monkeypatch.setattr(advisor.requests, "post", fake_post)

    assert advisor.is_on_topic("q", "url", "model", 5) is True
    assert advisor.is_on_topic("q", "url", "model", 5) is False
    assert advisor.is_on_topic("q", "url", "model", 5) is None
    # The reply is kept to a few tokens and does not vary between runs.
    assert sent["options"]["temperature"] == 0
    assert sent["options"]["num_predict"] <= 5


def test_the_topic_check_does_not_block_when_ollama_is_down(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    assert advisor.is_on_topic("q", "url", "model", 5) is None


def test_advise_falls_back_to_the_tips_when_ollama_is_down(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(QUESTION, PASSAGES, "url", "model", 5)
    # Not declined: the screen shows the retrieved tips with the error.
    assert result["declined_by"] is None
    assert result["answer"] is None
    assert result["error"].startswith("The local model is not available")


def test_advise_declines_when_the_topic_check_says_no(monkeypatch):
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json["prompt"])
        return FakeResponse("No")

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(QUESTION, PASSAGES, "url", "model", 5)
    assert result["declined_by"] == "topic check"
    assert result["answer"] is None
    assert len(calls) == 1  # the answer was never worded


def test_advise_answers_when_the_topic_check_has_no_usable_reply(monkeypatch):
    replies = ["Hmm", "Run a ceiling fan with the air conditioner [TIP-AC-01]."]

    def fake_post(url, json, timeout):
        return FakeResponse(replies.pop(0))

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(QUESTION, PASSAGES, "url", "model", 5)
    assert result["topic_check"] is None
    assert result["declined_by"] is None
    assert result["checks"]["withheld_because"] == []


def test_a_question_that_names_the_topic_skips_the_model_topic_check(
        monkeypatch):
    # llama3.2:3b said "no" to this question every time (run of 29 November).
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json["prompt"])
        return FakeResponse("Run a ceiling fan as well [TIP-AC-01].")

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(
        "How do I reduce my JPS bill?", PASSAGES, "url", "model", 5
    )
    assert result["topic_named"] is True
    assert result["topic_check"] is True
    assert result["declined_by"] is None
    assert len(calls) == 1  # only the answer was asked for


def test_only_words_with_one_meaning_name_the_topic():
    assert advisor.names_the_topic("Why is my electricity bill so high?")
    assert advisor.names_the_topic("How many kWh does a fan use?")
    # "bill", "current" and "power" are also everyday words.
    assert not advisor.names_the_topic("How do I pay my phone bill?")
    assert not advisor.names_the_topic("Who is the current prime minister?")
    assert not advisor.names_the_topic("How do I wash my car?")


def test_a_sentence_that_only_points_at_a_tip_is_not_flagged():
    # This sentence scored 0 and put a caution on a sound answer.
    answer = (
        "Run the pool pump for fewer hours each day. "
        "This is supported by [TIP-PUMP-01]."
    )
    sources = "How many hours should the pool pump run?\nRun the pool pump for fewer hours each day."
    assert advisor.weak_sentences(answer, sources, 0.35) == []


def test_advise_asks_again_when_the_first_answer_fails_a_hard_check(
        monkeypatch):
    replies = [
        "Yes",
        "Run a ceiling fan with the air conditioner.",          # no citation
        "Run a ceiling fan with the air conditioner [TIP-AC-01]."
    ]

    def fake_post(url, json, timeout):
        return FakeResponse(replies.pop(0))

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(QUESTION, PASSAGES, "url", "model", 5)
    assert result["attempts"] == 2
    assert "[TIP-AC-01]" in result["answer"]
    assert result["checks"]["withheld_because"] == []


def test_advise_keeps_the_first_answer_withheld_when_both_tries_fail(
        monkeypatch):
    replies = ["Yes", "First try, no citation.", "Second try, none either."]

    def fake_post(url, json, timeout):
        return FakeResponse(replies.pop(0))

    monkeypatch.setattr(advisor.requests, "post", fake_post)
    result = advisor.advise(QUESTION, PASSAGES, "url", "model", 5)
    assert result["attempts"] == 1
    assert result["answer"] == "First try, no citation."
    assert result["checks"]["withheld_because"]
    assert replies == []  # asked twice, no more
