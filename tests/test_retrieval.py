"""Retrieval: does it find the right tip, and does it decline when it should?"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import tips

pytest.importorskip("sklearn", reason="scikit-learn is needed for retrieval")
from modules.retrieval import TipIndex


ALL_TIPS = tips.load_tips(config.TIPS_FILE)
INDEX = TipIndex(ALL_TIPS)
QUESTIONS = json.loads(Path(config.TEST_QUESTIONS_FILE).read_text(encoding="utf-8"))


def test_off_topic_questions_are_declined():
    """An empty result is how the advisor says 'I do not have advice on that'."""
    for item in QUESTIONS:
        if item["should_decline"]:
            results = INDEX.search(item["question"], config.DECLINE_THRESHOLD)
            assert results == [], f"should have declined: {item['question']}"


def test_on_topic_questions_find_their_tip_in_the_top_three():
    for item in QUESTIONS:
        if not item["should_decline"]:
            results = INDEX.search(item["question"], config.DECLINE_THRESHOLD)
            found = [tip["id"] for _, tip in results]
            assert item["expected_tip_id"] in found, (
                f"{item['question']} -> {found}"
            )


def test_empty_question_returns_nothing():
    assert INDEX.search("   ", config.DECLINE_THRESHOLD) == []
