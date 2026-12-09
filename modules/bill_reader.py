"""Reading the few figures the Inside your bill screen needs from a bill.

Pure Python, like modules/tariff.py: no Streamlit and nothing written to
disk, so it can be unit tested on fictional bill text
(tests/test_bill_reader.py).

read_bill() returns only the keys in READ_KEYS: the screen's inputs and
the billing period. Nothing else on the bill (the name, account number,
address, meter number, amounts paid) is ever returned, so the screen
cannot keep it by mistake.

The label wording is taken from the sample bill in JPS's "Understanding
your bill" guide (config.BILL_GUIDE_LINK) and from real bills. It has
been checked against five real bills from one customer; other layouts and
scanned bills are untried. A value that is not clear is left out: the user
can type in a missing value, but a wrong one would pass for the bill's.
"""

import io
import math
import re
from datetime import date
from pathlib import PurePath

import config

READ_KEYS = (
    "kwh", "fuel_rate", "ipp_rate", "fx_percent", "balance_brought_forward",
    "deposit_interest",
    "days_in_month", "late", "on_time", "period_start", "period_end"
)

SCANNED_MESSAGE = (
    "No text could be read from this PDF. Scanned or photographed bills "
    "cannot be read: type the values in below instead."
)

MONTHS = [
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december"
]

# 6,118.55 or 6118.55 or 205
NUMBER = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
# $11,138.63, -$2.01, $-2.01, J$603.54. Only these count as money.
MONEY = rf"(?:-[ ]?)?J?\$[ ]?-?(?:{NUMBER})"
# 26-Jul-2025, or 26/07/2025: day first, as Jamaican bills write it.
DATE = r"\d{1,2}-[A-Za-z]{3,9}-\d{4}|\d{1,2}/\d{1,2}/\d{4}"
# The lookarounds stop "123-Jul-2025" being read as the 23rd.
PERIOD = rf"(?<![\w/-])({DATE})\s*(?:-|\bto\b)\s*({DATE})(?![\w/-])"
PRINTED_DAYS = r"BILLING\s+PERIOD\s*\(\s*(\d{1,3})\s*Days?\s*\)"

# The rate inside the brackets, as in "Fuel Charge ($23.560 per kWh)".
# There is no minus sign in it, so a negative rate is never read.
RATE = r"\(\s*J?\$?\s*(\d+(?:\.\d+)?)\s*(?:per|/)\s*kWh\s*\)"
FUEL = rf"Fuel\s+Charge\s*{RATE}"
IPP = rf"IPP\s+(?:Variable\s+)?Charge\s*{RATE}"
# One rate for both. Not in the JPS sample, so this wording is a guess.
FUEL_AND_IPP = rf"Fuel\s*(?:&|and|\+)\s*IPP\b[^()]{{0,40}}?{RATE}"
FX = r"(?:FX|F/E)\s+Adjust(?:ment)?\s*[@:]?\s*(-?[ ]?\d+(?:\.\d+)?)\s*%"

KWH_LABEL = r"ENERGY\s+USED\s*\(\s*kWh\s*\)"
CHARGES_HEADING = r"\bCHARGES\b"
MULTIPLIER = r"MULTIPLIER\s*:?\s*(\d+(?:\.\d+)?)(?!\S)"

BALANCE_LABEL = r"BALANCE\s+BROUGHT\s+FORWARD"
CHARGES_TABLE = r"LAST\s+BILL\s+YOU\s+PAID\s+BALANCE\s+B\s*/\s*F"
# The other headings of that table (CURRENT CHARGES, TOTAL CHARGES,
# DEPOSIT) can sit between it and its amounts. More words than this and
# the amounts that follow are not that table's.
MAX_HEADING_WORDS = 8

# A charge line: the label, perhaps "(T)", then the amount at the end of
# the SAME line. A sentence that mentions the fee ("A Late Payment Fee
# of $250.00 applies...") does not end with the amount, so it is skipped.
LINE_END_AMOUNT = rf"[ \t]*(?:\([^)\n]*\))?[ \t]*:?[ \t]*({MONEY})[ \t]*$"
LATE_FEE = r"Late\s+Payment\s+Fee" + LINE_END_AMOUNT
# The JPS sample bill has no early-payment line, so this wording is a
# guess and has not been seen on a bill.
EARLY_PAYMENT = (
    r"Early\s+Payment(?:\s+(?:Incentive|Discount|Credit|Rebate|Reward))?"
    + LINE_END_AMOUNT
)

# "Interest on Deposit Applied -$45.10": a credit some bills print under
# OTHER. Not on the JPS sample bill; the wording is from a bill checked on
# 30 November 2026.
DEPOSIT_INTEREST = r"Interest\s+on\s+(?:Security\s+)?Deposit(?:\s+Applied)?" + LINE_END_AMOUNT

# The pieces of the meter reading table. A date, an amount and a plain
# number are told apart, so "26-Aug-2025" and "$2.01" are never read as
# a meter reading. Anything glued to letters ("RT10") is "other".
TOKEN = re.compile(
    rf"(?P<date>{DATE})(?!\S)"
    rf"|(?P<money>{MONEY})(?!\S)"
    rf"|(?P<number>{NUMBER})(?!\S)"
    r"|(?P<newline>\n)"
    r"|(?P<other>\S+)"
)


class BillReadError(ValueError):
    """The file cannot be read as a bill. The message is for the user."""


def extract_text(file_name, data):
    """The text of a .pdf or .txt bill. data is the file's bytes.

    Raises BillReadError with a plain message when it cannot be read.
    """
    suffix = PurePath(str(file_name)).suffix.lower()
    if suffix == ".txt":
        # utf-8-sig also drops the byte-order mark some editors add.
        return bytes(data).decode("utf-8-sig", errors="replace")
    if suffix == ".pdf":
        return _pdf_text(bytes(data))
    raise BillReadError(
        "Only a PDF or a text (.txt) copy of the bill can be read."
    )


def _pdf_text(data):
    try:
        import pypdf
    except ImportError:
        raise BillReadError(
            "Reading a PDF bill needs the pypdf package: run "
            "pip install -r requirements.txt. A .txt copy can still be read."
        ) from None

    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        # Many PDFs are locked only against editing and open with an empty
        # password. Those can be read; one that needs a real password not.
        locked = reader.is_encrypted and not reader.decrypt("")
        pages = []
        if not locked:
            for number in range(min(len(reader.pages), config.BILL_MAX_PAGES)):
                pages.append(reader.pages[number].extract_text() or "")
    except Exception as error:
        # pypdf raises many different errors on a damaged or unusual file.
        raise BillReadError(
            "This PDF could not be read. Try another copy of the bill, or "
            "type the values in below."
        ) from error

    if locked:
        raise BillReadError(
            "This PDF is protected by a password, so it cannot be read. "
            "Type the values in below instead."
        )
    text = "\n".join(pages)
    if not text.strip():
        raise BillReadError(SCANNED_MESSAGE)
    return text


def read_bill(text):
    """The values found in a bill's text, as a dictionary.

    Only keys from READ_KEYS, and only the ones actually found: a missing
    value is simply absent. The two dates are ISO strings, "2025-07-26".
    """
    text = _normalise(text)
    found = {}

    period = _period(text)
    if period:
        found["period_start"] = period[0].isoformat()
        found["period_end"] = period[1].isoformat()
    days = _days(text, period)
    if days is not None:
        found["days_in_month"] = days

    kwh = _kwh(text)
    if kwh is not None and kwh >= 0:
        found["kwh"] = kwh

    fuel, ipp, _ = _rates(text)
    if fuel is not None and fuel >= 0:
        found["fuel_rate"] = fuel
    if ipp is not None and ipp >= 0:
        found["ipp_rate"] = ipp

    fx = _first_number(FX, text)
    if fx is not None and abs(fx) <= 100:
        found["fx_percent"] = fx

    balance = _balance(text)
    if balance is not None:
        found["balance_brought_forward"] = balance

    # Printed as a negative amount; kept as the positive credit it is.
    interest = _line_amount(DEPOSIT_INTEREST, text)
    if interest is not None and interest != 0:
        found["deposit_interest"] = abs(interest)

    # Late wins over on time, as it does in modules/tariff.py.
    late_fee = _line_amount(LATE_FEE, text)
    early = _line_amount(EARLY_PAYMENT, text)
    if late_fee is not None and late_fee > 0:
        found["late"] = True
    elif early is not None and early != 0:
        found["on_time"] = True

    return {key: found[key] for key in READ_KEYS if key in found}


def fuel_and_ipp_combined(text):
    """True when the bill gives one rate for fuel and IPP together.

    read_bill() then puts that rate in fuel_rate and 0.0 in ipp_rate: the
    bill comes to the same either way. The screen uses this to say so.
    """
    return _rates(_normalise(text))[2]


def _normalise(text):
    """One space between words, no blank lines, plain hyphens.

    PDF text can come out with tabs, runs of spaces, en dashes or minus
    signs, and table cells split by "|".
    """
    text = str(text).replace("\r\n", "\n").replace("\r", "\n")
    for dash in "–—−":
        text = text.replace(dash, "-")
    text = text.replace(" ", " ").replace("|", " ")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def _number(text):
    """'-$1,234.50' -> -1234.5. None if it is not a finite number."""
    negative = "-" in text
    try:
        value = float(re.sub(r"[^\d.]", "", text))
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    return -value if negative else value


def _first_number(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE)
    return _number(match.group(1)) if match else None


def _line_amount(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return _number(match.group(1)) if match else None


def _month(name):
    """'Jul', 'July' or 'Sept' -> 7 or 9. None if it is not a month."""
    name = name.lower()
    for number, month in enumerate(MONTHS, start=1):
        if len(name) >= 3 and month.startswith(name):
            return number
    return None


def _date(text):
    """'26-Jul-2025' or '26/07/2025' -> a date. None if impossible."""
    try:
        if "/" in text:
            day, month, year = (int(part) for part in text.split("/"))
        else:
            day, name, year = text.split("-")
            month = _month(name)
            if month is None:
                return None
            day, year = int(day), int(year)
        return date(year, month, day)
    except ValueError:
        return None


def _period(text):
    """(start, end) from the first "date - date" in the bill, or None."""
    match = re.search(PERIOD, text, re.IGNORECASE)
    if not match:
        return None
    start, end = _date(match.group(1)), _date(match.group(2))
    if start is None or end is None:
        return None
    # An end before the start, or a period the days input cannot hold, is
    # a misread, not a billing period.
    if not config.BILLING_DAYS_MIN <= (end - start).days <= config.BILLING_DAYS_MAX:
        return None
    return start, end


def _days(text, period):
    """The days printed as "BILLING PERIOD (31 Days)", else end - start."""
    allowed = range(config.BILLING_DAYS_MIN, config.BILLING_DAYS_MAX + 1)
    printed = re.search(PRINTED_DAYS, text, re.IGNORECASE)
    if printed and int(printed.group(1)) in allowed:
        return int(printed.group(1))
    if period:
        return (period[1] - period[0]).days
    return None


def _rates(text):
    """(fuel, ipp, combined). Each rate is None when not found.

    combined is True when the bill has one "Fuel & IPP" rate and no
    separate fuel or IPP rate: that rate is returned as the fuel rate and
    the IPP rate as 0.0.
    """
    combined = re.search(FUEL_AND_IPP, text, re.IGNORECASE)
    rest = text
    if combined:
        # Taken out first, or "IPP Charge (...)" inside it would be read
        # as a separate IPP rate.
        rest = text[:combined.start()] + "\n" + text[combined.end():]
    fuel = _first_number(FUEL, rest)
    ipp = _first_number(IPP, rest)
    if combined and fuel is None and ipp is None:
        return _number(combined.group(1)), 0.0, True
    return fuel, ipp, False


def _tokens(text, start=0):
    return [(match.lastgroup, match.group())
            for match in TOKEN.finditer(text, start)]


def _multiplier(text):
    value = _first_number(MULTIPLIER, text)
    return value if value and value > 0 else 1.0


def _kwh(text):
    """The units used, from the meter reading table. None if unclear.

    PDF text can put the table's values on the same line as its labels,
    on the next line, or one cell per line, so three rules are tried in
    order between "ENERGY USED (kWh)" and the CHARGES heading.
    """
    label = re.search(KWH_LABEL, text, re.IGNORECASE)
    if not label:
        return None
    region = text[label.end():]
    heading = re.search(CHARGES_HEADING, region, re.IGNORECASE)
    if heading:
        region = region[:heading.start()]
    tokens = _tokens(region)

    # 1. A number straight after the label on the same line. Only when it
    #    is the only number there: three would be previous, current, used.
    same_line = []
    for kind, value in tokens:
        if kind == "newline":
            break
        if kind == "other" and re.fullmatch(r"[:=-]+", value):
            continue
        same_line.append((kind, value))
    numbers_on_line = [value for kind, value in same_line if kind == "number"]
    if same_line and same_line[0][0] == "number" and len(numbers_on_line) == 1:
        return _number(same_line[0][1])

    # 2. Previous, current and used in a row, where the readings agree:
    #    (current - previous) x multiplier = used.
    numbers = [_number(value) for kind, value in tokens if kind == "number"]
    multipliers = {1.0, _multiplier(text)}
    used = set()
    for previous, current, units in zip(numbers, numbers[1:], numbers[2:]):
        for multiplier in multipliers:
            difference = (current - previous) * multiplier
            if abs(difference - units) <= config.BILL_READING_TOLERANCE_KWH:
                used.add(units)
    if len(used) == 1:
        return used.pop()
    if used:
        return None          # two different readings: not clear which

    # 3. A single number on its own.
    if len(numbers) == 1:
        return numbers[0]
    return None


def _balance(text):
    """The balance brought forward. Negative is a credit. None if unclear."""
    label = re.search(BALANCE_LABEL, text, re.IGNORECASE)
    if label:
        line, _, after = text[label.end():].partition("\n")
        amount = re.search(MONEY, line)
        if amount:
            return _number(amount.group())
        next_line = after.partition("\n")[0].strip()
        if re.fullmatch(MONEY, next_line):
            return _number(next_line)
    return _balance_from_table(text)


def _balance_from_table(text):
    """The third amount under LAST BILL, YOU PAID, BALANCE B/F, ..."""
    headings = re.search(CHARGES_TABLE, text, re.IGNORECASE)
    if not headings:
        return None
    amounts = []
    words = 0
    for kind, value in _tokens(text, headings.end()):
        if kind == "money":
            amounts.append(value)
        elif kind == "newline":
            continue
        elif amounts or kind != "other":
            break            # the row of amounts has ended, or never began
        else:
            words += 1
            if words > MAX_HEADING_WORDS:
                break
    if len(amounts) < 3:
        return None
    return _number(amounts[2])
