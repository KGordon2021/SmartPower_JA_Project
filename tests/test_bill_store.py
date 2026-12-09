"""The uploaded bill's values must survive a browser refresh.

A refresh empties st.session_state, so the values are written to a file
and read back (modules/bill_store.py). These tests use a temporary file.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import bill_store

INPUTS = {
    "kwh": 21.24, "fuel_rate": 27.629, "ipp_rate": 9.28, "fx_percent": 2.077,
    "balance_brought_forward": -267.71, "deposit_interest": 0.0,
    "days_in_month": 30, "late": True, "on_time": False
}
PREVIOUS = {
    "kwh": 101.0, "fuel_rate": 33.008, "ipp_rate": 13.84, "fx_percent": 1.63,
    "balance_brought_forward": 0.0, "deposit_interest": 0.0,
    "days_in_month": 30, "late": False, "on_time": False
}
BILL = {
    "period_start": "2026-08-24", "period_end": "2026-09-23",
    "days_in_month": 30,
    "found": ["kwh", "fuel_rate", "ipp_rate", "period", "payment"],
    "missing": []
}


def test_what_is_saved_is_read_back(tmp_path):
    file = tmp_path / "user" / "last_bill.json"
    bill_store.save(file, INPUTS, PREVIOUS, BILL)
    kept = bill_store.load(file)
    assert kept == {"inputs": INPUTS, "previous_inputs": PREVIOUS, "bill": BILL}


def test_no_file_means_no_bill(tmp_path):
    assert bill_store.load(tmp_path / "last_bill.json") is None


def test_clear_deletes_the_file(tmp_path):
    file = tmp_path / "last_bill.json"
    bill_store.save(file, INPUTS, PREVIOUS, BILL)
    bill_store.clear(file)
    assert not file.exists()
    assert bill_store.load(file) is None
    bill_store.clear(file)                     # twice is not an error


def test_only_the_known_values_are_written(tmp_path):
    # Anything else handed in, such as a name, never reaches the file.
    file = tmp_path / "last_bill.json"
    inputs = dict(INPUTS, customer_name="Jane Doe", account="000000")
    bill = dict(BILL, text="the whole bill", file_name="bill.pdf")
    bill_store.save(file, inputs, PREVIOUS, bill)
    written = file.read_text(encoding="utf-8")
    for secret in ("Jane Doe", "000000", "the whole bill", "bill.pdf"):
        assert secret not in written
    assert set(json.loads(written)) == {"inputs", "previous_inputs", "bill"}


def test_a_damaged_file_is_no_bill_not_an_error(tmp_path):
    file = tmp_path / "last_bill.json"
    for content in ("{not json", "[]", '"text"', '{"inputs": 5, "bill": {}}',
                    '{"inputs": {}}'):
        file.write_text(content, encoding="utf-8")
        assert bill_store.load(file) is None


def test_unusable_values_are_left_out(tmp_path):
    file = tmp_path / "last_bill.json"
    file.write_text(json.dumps({
        "inputs": {"kwh": "many", "fuel_rate": True, "ipp_rate": 9.28,
                   "late": "yes"},
        "previous_inputs": "none",
        "bill": {"period_start": "24/08/2026", "period_end": "2026-09-23",
                 "days_in_month": "30", "found": ["kwh", 7], "missing": None}
    }), encoding="utf-8")
    kept = bill_store.load(file)
    assert kept["inputs"] == {"ipp_rate": 9.28}
    assert kept["previous_inputs"] is None
    assert kept["bill"] == {
        "period_start": None, "period_end": None, "days_in_month": None,
        "found": ["kwh"], "missing": []
    }
