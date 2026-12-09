"""The rules engine: does the right tip fire, and only on the right appliance?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import energy, tips


ALL_TIPS = tips.load_tips(config.TIPS_FILE)


def test_keyword_match_is_whole_word_not_substring():
    ac_tip = tips.tips_by_id(ALL_TIPS)["TIP-AC-01"]
    # "ac" must not match inside "washing machine"
    assert tips._matches_appliance(ac_tip, "Washing machine") is False
    assert tips._matches_appliance(ac_tip, "Air conditioner") is True


def test_plurals_match():
    light_tip = tips.tips_by_id(ALL_TIPS)["TIP-LIGHT-01"]
    assert tips._matches_appliance(light_tip, "LED bulbs") is True
    assert tips._matches_appliance(light_tip, "Fluorescent lights") is True


def test_tip_does_not_fire_below_its_share_threshold():
    # One bulb in an AC house is far below TIP-LIGHT-01's 8% threshold.
    household = [
        {"name": "Air conditioner", "watts": 1500, "hours_per_day": 8, "quantity": 1},
        {"name": "LED bulbs", "watts": 10, "hours_per_day": 1, "quantity": 1},
    ]
    rows = energy.breakdown(household)
    fired = tips.tip_ids(tips.match_tips(rows, ALL_TIPS, limit=5))
    assert "TIP-LIGHT-01" not in fired
    assert "TIP-AC-01" in fired


def test_every_tip_has_a_source():
    for tip in ALL_TIPS:
        assert tip["source"].strip()


def test_baseline_returns_three_tips():
    chosen = tips.baseline_tips(ALL_TIPS, config.BASELINE_TIP_IDS)
    assert len(chosen) == 3
