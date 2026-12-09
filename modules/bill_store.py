"""Keeping the uploaded bill's values across a browser refresh.

Streamlit starts a new, empty session when the browser is refreshed, so
anything held only in st.session_state is gone. The values read from the
bill are therefore also written to one small file on this computer
(config.SAVED_BILL_FILE) and read back when the app is opened.

Only the values the Inside your bill screen already keeps are written:
the inputs, the billing period and the list of what was found. Never the
bill file, its text, or a name, account number or address. "Remove this
bill" deletes the file.

Pure Python, no Streamlit, so it can be unit tested
(tests/test_bill_store.py). A missing, damaged or hand-edited file is
never an error: load() returns None and the app opens with no bill.
"""

import math
from datetime import date
from pathlib import Path

from modules.storage import DataFileError, load_json, save_json

NUMBER_NAMES = (
    "kwh", "fuel_rate", "ipp_rate", "fx_percent", "balance_brought_forward",
    "deposit_interest", "days_in_month"
)
FLAG_NAMES = ("late", "on_time")


def _inputs(raw):
    """The input values in raw that are usable, or None if raw is not a dict."""
    if not isinstance(raw, dict):
        return None
    clean = {}
    for name in NUMBER_NAMES:
        value = raw.get(name)
        # bool is a kind of int in Python, and True is not a reading.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        if math.isfinite(value):
            clean[name] = value
    for name in FLAG_NAMES:
        if isinstance(raw.get(name), bool):
            clean[name] = raw[name]
    return clean


def _iso_date(value):
    """The value if it is a real "2026-03-24" date, else None."""
    if not isinstance(value, str):
        return None
    try:
        date.fromisoformat(value)
    except ValueError:
        return None
    return value


def _names(value):
    if not isinstance(value, list):
        return []
    return [name for name in value if isinstance(name, str)]


def _bill(raw):
    """What the screen keeps about the bill itself, or None if unusable."""
    if not isinstance(raw, dict):
        return None
    days = raw.get("days_in_month")
    if isinstance(days, bool) or not isinstance(days, int):
        days = None
    start = _iso_date(raw.get("period_start"))
    end = _iso_date(raw.get("period_end"))
    if start is None or end is None:
        start = end = None
    return {
        "period_start": start,
        "period_end": end,
        "days_in_month": days,
        "found": _names(raw.get("found")),
        "missing": _names(raw.get("missing"))
    }


def load(file_path):
    """The kept bill, or None when there is none or the file is unusable.

    Returns {"inputs": {...}, "previous_inputs": {...} or None, "bill": {...}}.
    """
    try:
        raw = load_json(file_path, None)
    except (DataFileError, OSError):
        return None
    if not isinstance(raw, dict):
        return None
    inputs = _inputs(raw.get("inputs"))
    bill = _bill(raw.get("bill"))
    if inputs is None or bill is None:
        return None
    return {
        "inputs": inputs,
        "previous_inputs": _inputs(raw.get("previous_inputs")),
        "bill": bill
    }


def save(file_path, inputs, previous_inputs, bill):
    """Write the kept values. Only what load() reads back is written."""
    save_json(file_path, {
        "inputs": _inputs(inputs) or {},
        "previous_inputs": _inputs(previous_inputs),
        "bill": _bill(bill)
    })


def clear(file_path):
    """Delete the kept bill. No error if there is none."""
    try:
        Path(file_path).unlink(missing_ok=True)
    except OSError:
        pass
