"""Inside your bill: the tariff values and how each bill line is worked out.

The values can be typed in, or read from an uploaded bill. Only the
values listed in BILL_FIELDS are kept from a bill; the file, its text and
everything else on it are discarded as soon as it has been read.
"""

import html
from datetime import date

import pandas as pd
import streamlit as st

import config
from modules import bill_lines, bill_reader, bill_store, energy, tariff
from screens import look

# Short labels for the input boxes.
INPUT_LABELS = {
    "kwh": "Units used",
    "fuel_rate": "Fuel rate",
    "ipp_rate": "IPP rate",
    "fx_percent": "Foreign exchange",
    "balance_brought_forward": "Balance brought forward",
    "deposit_interest": "Interest on deposit",
    "days_in_month": "Days in the billing period",
}

# name, widget settings, unit, where it comes from
NUMBER_INPUTS = [
    ("kwh",
     dict(min_value=0.0, step=1.0, format="%.2f"),
     "kWh", "Units used in the billing period"),
    ("fuel_rate",
     dict(min_value=0.0, step=0.01, format="%.3f"),
     "J$ per kWh", "Fuel charge printed on the bill"),
    ("ipp_rate",
     dict(min_value=0.0, step=0.01, format="%.3f"),
     "J$ per kWh", "Independent Power Producer charge printed on the bill"),
    ("fx_percent",
     dict(min_value=-100.0, max_value=100.0, step=0.1, format="%.3f"),
     "%", "Foreign exchange adjustment, for example 2.5 means 2.5%"),
    ("balance_brought_forward",
     dict(step=100.0, format="%.2f"),
     "J$", "Unpaid amount or credit from the last bill"),
    ("deposit_interest",
     dict(min_value=0.0, step=10.0, format="%.2f"),
     "J$", "Interest on Deposit Applied, if the bill shows it. Type it "
           "without the minus sign; it is taken off"),
    ("days_in_month",
     dict(min_value=config.BILLING_DAYS_MIN,
          max_value=config.BILLING_DAYS_MAX, step=1),
     "days", "Days in the billing period, used for the per-day averages"),
]

# What an uploaded bill can fill in, in the order the message lists them.
# Most names are inputs below. "fuel_and_ipp" is a bill that prints one
# rate for both, "period" is the two dates, "payment" is late or on_time.
BILL_FIELDS = [
    ("kwh", "units used"),
    ("fuel_rate", "fuel rate"),
    ("ipp_rate", "IPP rate"),
    ("fuel_and_ipp",
     "fuel and IPP, printed as one rate (all of it is in `fuel_rate`, and "
     "`ipp_rate` is 0)"),
    ("fx_percent", "foreign exchange %"),
    ("balance_brought_forward", "balance brought forward"),
    ("deposit_interest", "interest on deposit"),
    ("days_in_month", "days in the billing period"),
    ("period", "dates of the billing period"),
    ("payment", "late or on time"),
]

# What happens to the file. Said wherever the uploader is shown.
UPLOAD_PRIVACY = (
    "The file is "
    "read in memory and only these values are kept: units used, fuel "
    "rate, IPP rate, foreign exchange %, balance brought forward, interest "
    "on deposit, the days "
    "and dates of the billing period, and whether it was late or on time. "
    "Everything else on the bill, including your name, account number and "
    "address, is discarded, and the file itself is never saved. Those "
    "values are kept on this computer so they are still here after the "
    "page is refreshed, until you choose Remove this bill. Scanned or "
    "photographed bills cannot be read."
)
UPLOAD_NOTE = (
    "Or fill them in from a PDF or text copy of your bill. " + UPLOAD_PRIVACY
)
# The Dashboard has the same uploader. There the values go to the Inside
# your bill screen, and the bill's units replace the estimate.
DASHBOARD_UPLOAD_NOTE = (
    "Upload a PDF or text copy of your bill and its units, rates and "
    "payment details replace the starting values on Inside your bill. "
    + UPLOAD_PRIVACY
)


def highlight_colour():
    """The theme's widget colour, used to fill header and total rows."""
    return st.get_option("theme.secondaryBackgroundColor")


def with_header_background(frame):
    """The table with its header row filled in the theme's widget colour."""
    colour = highlight_colour()
    if not colour:
        return frame
    return frame.style.set_table_styles([
        {"selector": "thead th", "props": [("background-color", colour)]}
    ])


def _key(name):
    return f"tariff_{name}"


def _late_changed():
    # A late bill cannot also be on time.
    if st.session_state[_key("late")]:
        st.session_state[_key("on_time")] = False


def _on_time_changed():
    # An on-time bill cannot also be late.
    if st.session_state[_key("on_time")]:
        st.session_state[_key("late")] = False


def current_rates():
    """The fuel, IPP and FX rates for the other screens' estimates.

    What the user last entered on this screen, or the starting values in
    config.py if they have not been here yet.
    """
    saved = st.session_state.get("tariff_inputs", {})
    return {
        "fuel_rate": saved.get("fuel_rate", config.DEFAULT_FUEL_RATE),
        "ipp_rate": saved.get("ipp_rate", config.DEFAULT_IPP_RATE),
        "fx_percent": saved.get("fx_percent", config.DEFAULT_FX_PERCENT)
    }


def billed_kwh():
    """The units on Inside your bill, for the other screens, or None.

    Always this screen's kWh input: uploaded with a bill, typed in, or
    still at its starting value (config.DEFAULT_KWH). The other screens
    share it among the appliances, so their J$ figures rest on the units
    a bill shows and not on the appliance list's own total, which is
    built from rated watts and comes out far higher. None only when the
    input is 0: there is then nothing to share out, and the other screens
    fall back to the appliance list's estimate.
    """
    kwh = st.session_state.get("tariff_inputs", {}).get(
        "kwh", config.DEFAULT_KWH
    )
    if kwh <= 0:
        return None
    return float(kwh)


def bill_is_uploaded():
    """True when the units came from an uploaded bill, not typed or default."""
    bill = st.session_state.get("uploaded_bill")
    return bool(bill) and "kwh" in bill["found"]


def household_bill(appliances, kwh=None):
    """The household's bill, as the other screens show and share it out.

    With an uploaded bill that can be shared among the appliances, this is
    the same calculation as Inside your bill: the bill's rates and also
    its late fee or early payment incentive, interest on deposit and
    balance brought forward, so current_charges and total_due are the
    figures printed on the bill. Otherwise it is the plain estimate for
    the appliance list, with none of those.

    kwh is for the what-if: a different number of units on the same terms.
    """
    billed = billed_kwh()
    if kwh is None:
        kwh = energy.household_kwh(appliances, billed)
    rates = current_rates()
    estimate = energy.household_kwh_per_month(appliances)
    if not energy.uses_bill(estimate, billed):
        return tariff.estimate_bill(kwh, **rates)
    saved = st.session_state.get("tariff_inputs", {})
    return tariff.calculate_bill(
        kwh, rates["fuel_rate"], rates["ipp_rate"], rates["fx_percent"],
        saved.get("balance_brought_forward", 0.0),
        bool(saved.get("late")), bool(saved.get("on_time")),
        saved.get("deposit_interest", 0.0)
    )


def bill_totals_caption(appliances, bill):
    """How the shared-out figure ties back to the uploaded bill, or None."""
    billed = billed_kwh()
    estimate = energy.household_kwh_per_month(appliances)
    if not energy.uses_bill(estimate, billed):
        return None
    money = lambda amount: energy.format_money(amount).replace("$", "\\$")
    extras = []
    if bill["late_fee"]:
        extras.append(f"the late fee of {money(bill['late_fee'])}")
    if bill["incentive"]:
        extras.append(
            f"the early payment incentive of {money(bill['incentive'])}"
        )
    if bill["deposit_interest"]:
        extras.append(
            f"interest on deposit of {money(bill['deposit_interest'])}"
        )
    balance = bill["total_due"] - bill["current_charges"]
    if balance < 0:
        carried = f"less the credit brought forward of {money(-balance)}"
    elif balance > 0:
        carried = f"plus the balance brought forward of {money(balance)}"
    else:
        carried = "with no balance brought forward"
    text = (
        f"The amount to pay is {money(bill['total_due'])}: this period's "
        f"current charges of {money(bill['current_charges'])} {carried}. "
        f"The appliances share the current charges"
    )
    if extras:
        text += ", which include " + " and ".join(extras)
    return text + ". Each line is on Inside your bill."


def bill_entries():
    """The Inside your bill tables as entries the advisor can explain.

    Built from the same inputs and the same calculation as the Inside
    your bill screen: what the user last entered or uploaded there, or
    the starting values if they have not been there yet.
    """
    values = _input_defaults()
    values.update(st.session_state.get("tariff_inputs", {}))
    bill = tariff.calculate_bill(
        values["kwh"], values["fuel_rate"], values["ipp_rate"],
        values["fx_percent"], values["balance_brought_forward"],
        values["late"], values["on_time"], values["deposit_interest"]
    )
    return bill_lines.passages(values, bill)


def _day(iso_date):
    day = date.fromisoformat(iso_date)
    return f"{day.day} {day:%b %Y}"


def period_text(bill):
    """'26 Jul 2025 to 26 Aug 2025 (31 days)', or as much as the bill gave."""
    parts = []
    if bill.get("period_start") and bill.get("period_end"):
        parts.append(
            f"{_day(bill['period_start'])} to {_day(bill['period_end'])}"
        )
    if bill.get("days_in_month"):
        parts.append(f"({bill['days_in_month']} days)")
    return " ".join(parts)


# The appliance list is called out when its own total is this many times
# the units being shared out, or that fraction of them.
LIST_GAP_FACTOR = 1.5


def show_metric_style():
    """Make the large figure in every tile fit the width of its tile.

    A metric value is one line of large text and is cut off with "..."
    when it is wider than its column: "J$12,479..." and "Refrigera..."
    on a 1360 pixel window. The text is now sized from the width of the
    tile (18% of it, never larger than the usual size), which leaves
    room for 12 characters such as "J$123,456.78". Called once by
    app.py, so it covers every screen.
    """
    st.html(
        "<style>"
        "[data-testid='stMetric'] { container-type: inline-size; }"
        "[data-testid='stMetricValue'] {"
        " font-size: clamp(1.25rem, 18cqw, 2.25rem); }"
        "</style>"
    )


def show_largest_user(column, row):
    """Show the "Largest user" tile in the given column, with the whole name.

    An appliance name can be any length, so on top of show_metric_style()
    this tile's value may wrap onto a second line ("Air conditioner")
    and is never cut off.
    """
    st.html(
        "<style>"
        ".st-key-largest_user [data-testid='stMetricValue'] {"
        " line-height: 1.25; }"
        ".st-key-largest_user [data-testid='stMetricValue'] * {"
        " white-space: normal; overflow: visible; text-overflow: clip;"
        " overflow-wrap: break-word; }"
        "</style>"
    )
    # No arrow and no green: the share is a fact, not an increase.
    column.container(key="largest_user").metric(
        "Largest user",
        row["name"],
        f"{row['share'] * 100:.0f}% of the total",
        delta_color="off",
        delta_arrow="off"
    )


def bill_caption(appliances):
    """One line saying where the units being shared out come from, or None.

    Shown on every screen that shares the kWh among the appliances.
    """
    billed = billed_kwh()
    if billed is None:
        return None
    estimate = energy.household_kwh_per_month(appliances)
    if bill_is_uploaded():
        period = period_text(st.session_state.uploaded_bill)
        units = energy.format_kwh(billed) + (
            f" for {period}" if period else ""
        )
        start = f"Using your uploaded bill: {units}."
        blocked = f"Your uploaded bill shows {units}"
    else:
        units = energy.format_kwh(billed)
        start = (
            f"Using the units on Inside your bill: {units}. Change the kWh "
            "there, or upload a bill, to use your own."
        )
        blocked = f"Inside your bill shows {units}"
    if not energy.uses_bill(estimate, billed):
        return (
            f"{blocked}, but the appliance list adds up to 0 kWh, so the "
            "units cannot be shared among the appliances."
        )
    text = (
        f"{start} Your appliance list adds up to "
        f"{energy.format_kwh(estimate)} a month, so each appliance is given "
        f"its share of the {energy.format_kwh(billed)}."
    )
    # The list is built from rated watts and the hours typed in. A large
    # gap means the shares may be off too, not only the total.
    if estimate >= billed * LIST_GAP_FACTOR:
        text += (
            f" The list is {estimate / billed:.1f} times those units, so "
            "the hours or watts on the Appliances screen are probably too "
            "high: check the largest appliances first."
        )
    elif estimate * LIST_GAP_FACTOR <= billed:
        text += (
            f" The list is only {estimate / billed:.0%} of those units, so "
            "some appliances are probably missing from it, or their hours "
            "are too low."
        )
    return text


def rates_caption():
    """One line saying which tariff and rates a J$ estimate was built on."""
    rates = current_rates()
    return (
        # \\$ and not $: two bare dollar signs in one piece of Streamlit
        # text are read as the start and end of a maths formula.
        f"{config.TARIFF_SOURCE_SHORT} Fuel J\\${rates['fuel_rate']:.3f} "
        f"and IPP J\\${rates['ipp_rate']:.3f} per kWh, foreign exchange "
        f"{rates['fx_percent']:.2f}%: change these on Inside your bill."
    )


def _show_sources():
    st.write(config.TARIFF_SOURCE)
    for document in config.TARIFF_DOCUMENTS:
        st.markdown(
            f"- [{document['title']}]({document['link']}), "
            f"{document['publisher']}. {document['date']}."
        )
    st.caption(
        "LATE_FEE and EARLY_INCENTIVE (J$250 each) are JPS's Early "
        "Payment Incentive/Late Payment Fee programme for residential "
        "customers, as described in an [Office of Utilities Regulation "
        f"consultation document]({config.OUR_EPI_LPF_LINK}) of 23 March "
        "2018. Charging GCT on fuel and IPP as well as energy follows "
        "the sample bill in JPS's "
        f"[Understanding your bill guide]({config.BILL_GUIDE_LINK}): one "
        "example, not a rate document."
    )


def _input_defaults():
    """The starting value of every input on this screen."""
    return {
        "kwh": config.DEFAULT_KWH,
        "fuel_rate": config.DEFAULT_FUEL_RATE,
        "ipp_rate": config.DEFAULT_IPP_RATE,
        "fx_percent": config.DEFAULT_FX_PERCENT,
        "balance_brought_forward": 0.0,
        "deposit_interest": 0.0,
        "days_in_month": energy.DAYS_PER_MONTH,
        "late": False,
        "on_time": False,
    }


def _restore_inputs(defaults):
    """Bring the inputs back after a visit to another screen.

    Streamlit forgets a widget's value once the widget is off screen, so
    the values are also kept in st.session_state.tariff_inputs.
    """
    saved = st.session_state.setdefault("tariff_inputs", {})
    for name, default in defaults.items():
        if _key(name) not in st.session_state:
            st.session_state[_key(name)] = saved.get(name, default)
    return saved


def _upload_key():
    # A new number after every upload gives a new, empty uploader, and
    # Streamlit forgets the old one and the file in it.
    return f"bill_upload_{st.session_state.get('bill_upload_version', 0)}"


def _drop_streamlit_copy(upload):
    """Delete Streamlit's own in-memory copy of the uploaded file.

    A new uploader key only drops the reference to it: the bytes stay in
    Streamlit's upload store until the browser tab is closed.
    st.chat_input deletes its uploads the same way once read. Internal
    Streamlit names, so if they change the copy simply waits for the tab
    to close.
    """
    try:
        from streamlit.runtime.memory_uploaded_file_manager import (
            MemoryUploadedFileManager
        )
        from streamlit.runtime.scriptrunner import get_script_run_ctx
    except ImportError:
        return
    context = get_script_run_ctx()
    if context is None:
        return
    manager = getattr(context, "uploaded_file_mgr", None)
    if isinstance(manager, MemoryUploadedFileManager):
        manager.remove_file(session_id=context.session_id,
                            file_id=upload.file_id)


def _input_values(found):
    """The values read from a bill, made to fit the inputs' limits.

    Setting an input outside its limits would stop the page with an error.
    """
    values = {}
    for name, settings, _, _ in NUMBER_INPUTS:
        if name not in found:
            continue
        value = float(found[name])
        value = max(value, settings.get("min_value", value))
        value = min(value, settings.get("max_value", value))
        values[name] = int(value) if name == "days_in_month" else value
    # Never both: a late bill is not on time. A bill with neither line is
    # neither, so both are switched off: a late fee or incentive left on
    # from an earlier bill would put the total J$250 or more out.
    late = bool(found.get("late"))
    values["late"] = late
    values["on_time"] = bool(found.get("on_time")) and not late
    return values


def _kept_inputs(raw):
    """Every input, from kept values where there are any, else its default."""
    inputs = _input_defaults()
    inputs.update(_input_values(raw))
    return inputs


def restore_saved_bill():
    """Bring the uploaded bill back after a browser refresh.

    A refresh starts a new session with nothing in it, so the bill's
    values are read back from config.SAVED_BILL_FILE. Called by app.py
    before any screen is drawn, and it only acts once per session.
    """
    if st.session_state.get("bill_restore_done"):
        return
    st.session_state.bill_restore_done = True
    kept = bill_store.load(config.SAVED_BILL_FILE)
    if not kept:
        return
    labels = dict(BILL_FIELDS)
    bill = kept["bill"]
    bill["found"] = [name for name in bill["found"] if name in labels]
    bill["missing"] = [name for name in bill["missing"] if name in labels]
    st.session_state.tariff_inputs = _kept_inputs(kept["inputs"])
    st.session_state.uploaded_bill = bill
    if kept["previous_inputs"] is not None:
        st.session_state.bill_previous_inputs = _kept_inputs(
            kept["previous_inputs"]
        )


def _keep_bill():
    """Write the bill's values to disk when they have changed.

    Does nothing with no bill loaded: values typed in by hand are not
    kept. A disk that cannot be written to only loses the refresh.
    """
    bill = st.session_state.get("uploaded_bill")
    if not bill:
        return
    snapshot = {
        "inputs": dict(st.session_state.get("tariff_inputs", {})),
        "previous_inputs": st.session_state.get("bill_previous_inputs"),
        "bill": dict(bill)
    }
    if snapshot == st.session_state.get("bill_kept"):
        return
    try:
        bill_store.save(config.SAVED_BILL_FILE, **snapshot)
    except OSError:
        return
    st.session_state.bill_kept = snapshot


def _field_names(found, combined):
    """(found, missing): BILL_FIELDS names, in the order they are listed."""
    present = set(found)
    if "period_start" in found:
        present.add("period")
    if "late" in found or "on_time" in found:
        present.add("payment")
    if combined:
        present.add("fuel_and_ipp")
        skip = {"fuel_rate", "ipp_rate"}
    else:
        skip = {"fuel_and_ipp"}
    names = [name for name, _ in BILL_FIELDS if name not in skip]
    # Not every bill has an interest on deposit line, or a late fee or
    # early payment line, so their absence is not something to ask the
    # user for.
    optional = {"deposit_interest", "payment"}
    return ([name for name in names if name in present],
            [name for name in names
             if name not in present and name not in optional])


def _read_uploaded_bill(key):
    """Fill the inputs from the uploaded bill, then discard the file.

    The uploader's on_change. It runs before the page is drawn, which is
    the only time the inputs' values may be set. Only the values listed
    in BILL_FIELDS are kept; the file, its name and its text are local
    here and are gone when this returns.
    """
    upload = st.session_state.get(key)
    st.session_state.bill_upload_version = (
        st.session_state.get("bill_upload_version", 0) + 1
    )
    # Streamlit can call this again after the file has been dropped, with
    # a placeholder that has no name and no contents. The bill was read
    # the first time, so there is nothing to do.
    if upload is None or not hasattr(upload, "getvalue"):
        return
    try:
        text = bill_reader.extract_text(upload.name, upload.getvalue())
        found = bill_reader.read_bill(text)
        combined = bill_reader.fuel_and_ipp_combined(text)
    except bill_reader.BillReadError as error:
        st.session_state.bill_problem = ("error", str(error))
        return
    finally:
        _drop_streamlit_copy(upload)

    if not found:
        st.session_state.bill_problem = (
            "warning",
            "No bill values were found in that file, so nothing was "
            "changed. The reader knows the wording of the sample bill in "
            "JPS's guide only."
        )
        return

    saved = st.session_state.setdefault("tariff_inputs", {})
    # A bill with no interest on deposit line has none: an amount left
    # from an earlier bill must not carry over.
    have, missing = _field_names(found, combined)
    found.setdefault("deposit_interest", 0.0)
    # What the inputs held before the first bill, for "Remove this bill".
    # A second bill read over the first does not replace it.
    if "bill_previous_inputs" not in st.session_state:
        st.session_state.bill_previous_inputs = {
            name: saved.get(name, default)
            for name, default in _input_defaults().items()
        }
    for name, value in _input_values(found).items():
        saved[name] = value
        st.session_state[_key(name)] = value
    st.session_state.uploaded_bill = {
        "period_start": found.get("period_start"),
        "period_end": found.get("period_end"),
        "days_in_month": found.get("days_in_month"),
        "found": have,
        "missing": missing
    }
    _keep_bill()
    _forget_advisor_answer()


def _forget_advisor_answer():
    # The advisor's last answer was given for the household figures before
    # the bill changed them, and may be a saved demo answer that only
    # matched those figures. It is asked again rather than shown stale.
    st.session_state.pop("advisor_result", None)


def _remove_bill():
    """Take the bill out: its values here and its kWh on the other screens.

    The inputs go back to what they held before the bill was read (the
    starting values, or what the user had typed), and the other screens
    share out the kWh that was there before it.
    """
    previous = st.session_state.pop("bill_previous_inputs", None)
    if previous:
        saved = st.session_state.setdefault("tariff_inputs", {})
        for name, value in previous.items():
            saved[name] = value
            st.session_state[_key(name)] = value
    st.session_state.pop("uploaded_bill", None)
    st.session_state.pop("bill_kept", None)
    bill_store.clear(config.SAVED_BILL_FILE)
    _forget_advisor_answer()


def show_bill_upload(on_dashboard=False, with_card=True):
    """The bill uploader, its messages and "Remove this bill".

    Shown on Inside your bill, above the inputs it fills in, and on the
    Dashboard (on_dashboard=True), where the wording points back to
    Inside your bill for the values. One screen is drawn at a time, so
    both use the same uploader key and the same loaded bill.
    """
    key = _upload_key()
    st.file_uploader(
        "Your bill (PDF or text file)",
        type=["pdf", "txt"],
        key=key,
        on_change=_read_uploaded_bill,
        args=(key,),
        max_upload_size=config.BILL_MAX_UPLOAD_MB
    )
    # The privacy note, folded away so the figures come sooner. It is one
    # click from the uploader on every screen that has it.
    with st.expander("How your bill is read and kept", icon=":material/lock:"):
        st.caption(DASHBOARD_UPLOAD_NOTE if on_dashboard else UPLOAD_NOTE)

    kind, message = st.session_state.pop("bill_problem", (None, ""))
    if kind == "error":
        st.error(message)
    elif kind == "warning":
        if on_dashboard:
            message += (" Type the values in on the Inside your bill "
                        "screen instead.")
        else:
            message += " Type the values in below instead."
        st.warning(message)

    if with_card:
        show_bill_read(on_dashboard)


def show_bill_read(on_dashboard=False):
    """The teal card that says which bill was read, with "Remove this
    bill" in it, then anything still to type in. Nothing with no bill."""
    bill = st.session_state.get("uploaded_bill")
    if not bill:
        return
    labels = dict(BILL_FIELDS)
    period = period_text(bill)
    details = ""
    if bill["found"]:
        details = "Filled in: " + ", ".join(
            labels[name] for name in bill["found"]
        ) + "."
    if on_dashboard:
        details += " See or correct them on the Inside your bill screen."
    if "kwh" in bill["found"]:
        shared = ("This screen and the others share this bill's units among "
                  "your appliances until it is removed." if on_dashboard else
                  "The other screens share this bill's units among your "
                  "appliances until it is removed.")
    else:
        shared = ("The bill's units were not found, so this screen keeps "
                  "the kWh already on Inside your bill." if on_dashboard else
                  "The bill's units were not found, so the other screens "
                  "keep the kWh already entered below.")
    details += (
        f" {shared} Removing it also puts the bill values back to what "
        "they were before it was read. The J$ figures here are this app's "
        "own calculation from these values, not the total printed on the "
        "bill."
    )
    # As the design: the card, with "Remove this bill" at its right end.
    with st.container(key="bill_read", horizontal=True,
                      vertical_alignment="center", gap="medium"):
        look.bill_card(
            st, f"Bill read: {period}" if period else "Bill read",
            details.strip()
        )
        st.button("Remove this bill", on_click=_remove_bill,
                  width="content", key="remove_bill")
    if bill["missing"]:
        st.warning("Not found, please type in: " + ", ".join(
            labels[name] for name in bill["missing"]
        ) + ".")


def _show_fixed_values():
    st.caption("Set in config.py. They are the same on every bill.")
    st.table(with_header_background(pd.DataFrame(
        bill_lines.fixed_values(),
        columns=["Variable", "Value", "Meaning"]
    ).set_index("Variable")))


def _show_inputs(saved):
    # A grid of labelled boxes, four to a row, in a white card. The name
    # each value has in the formulas below is in its help text.
    values = {}
    with st.container(border=True, key="card_inputs"):
        look.section_title(
            st, "Values that change every bill",
            "Type these in from your bill, or add your bill above. The fuel, "
            "IPP and foreign exchange values start at their maximums, and "
            f"kWh starts at {config.DEFAULT_KWH:g}. The other screens share "
            "this kWh among your appliances. Estimates only, not a bill."
        )
        grid = st.columns(4)
        for position, (name, settings, unit, source) in enumerate(
                NUMBER_INPUTS):
            values[name] = grid[position % 4].number_input(
                f"{INPUT_LABELS[name]} ({unit})", key=_key(name),
                help=f"{source}. Called `{name}` in the formulas below.",
                **settings
            )

        left, right = st.columns(2)
        values["late"] = left.toggle(
            "Late (adds the late fee)", key=_key("late"),
            on_change=_late_changed,
            help="Adds the late fee. Switching it on switches on_time off."
        )
        values["on_time"] = right.toggle(
            "On time (takes off the early incentive)", key=_key("on_time"),
            on_change=_on_time_changed,
            help="Takes off the early incentive. Switching it on switches "
                 "late off."
        )

    saved.update(values)
    # A correction typed over a value from the bill is kept as well.
    _keep_bill()
    return values


def _show_bill_lines(values, bill):

    # The same list the advisor explains from (modules/bill_lines.py).
    lines = bill_lines.line_formulas()

    def amount(name):
        text = energy.format_money(bill[name])
        if name == "cost_per_kwh":
            text = text + " per kWh"
        return text

    # Rounded rows, with the subtotals and totals picked out in teal.
    key_lines = {"energy_subtotal", "taxable", "current_charges", "total_due"}
    rows = "".join(
        f'<div class="sp-line{" key" if name in key_lines else ""}">'
        f'<span class="sp-step">{step}</span><span>{html.escape(name)}</span>'
        f'<code>{html.escape(formula)}</code>'
        f'<span class="sp-num">{html.escape(amount(name))}</span></div>'
        for step, (name, formula) in enumerate(lines, start=1)
    )
    with st.container(border=True, key="card_lines"):
        look.section_title(st, "How each bill line is worked out")
        st.html(
            '<div class="sp-lines"><div class="sp-line head"><span>Step</span>'
            '<span>Line</span><span>Formula</span>'
            '<span class="sp-num">Amount</span></div>' + rows + '</div>'
        )


def _show_summary(place, values, bill):
    """The four headline figures, drawn in the space kept at the top."""
    days = values["days_in_month"]
    # "per day" is in the label: in the value it is cut off on a
    # narrower window.
    column1, column2, column3, column4 = place.columns(4)
    look.tile(column1, "Total due", energy.format_money(bill["total_due"]),
              delay=.05)
    look.tile(column2, "Current charges",
              energy.format_money(bill["current_charges"]), delay=.1)
    look.tile(column3, "Average cost per day",
              energy.format_money(bill["current_charges"] / days), delay=.15)
    look.tile(column4, "Average use per day",
              f"{values['kwh'] / days:,.2f} kWh", delay=.2)


def show_tariff():
    saved = _restore_inputs(_input_defaults())
    # As the design: the title on the left and "Add your bill" on the
    # right, which opens the uploader. Above the inputs, so a bill it
    # reads fills them in before they are drawn.
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    with left:
        st.title("Inside your bill")
        st.write(
            "Enter the figures from your bill to see how each line is "
            "worked out and what it adds up to."
        )
    with right, st.container(key="add_bill", horizontal=True,
                             horizontal_alignment="right"):
        with st.popover("Add your bill", icon=":material/add_circle:"):
            show_bill_upload(with_card=False)
    show_bill_read()

    # The result goes at the top of the page, but it depends on the
    # inputs drawn below it, so its space is kept here and filled later.
    summary = st.container()

    values = _show_inputs(saved)

    bill = tariff.calculate_bill(
        values["kwh"], values["fuel_rate"], values["ipp_rate"],
        values["fx_percent"], values["balance_brought_forward"],
        values["late"], values["on_time"], values["deposit_interest"]
    )
    _show_summary(summary, values, bill)

    _show_bill_lines(values, bill)

    # Reference material, closed until it is wanted.
    with st.expander("Fixed tariff values"):
        _show_fixed_values()
    with st.expander("Where the tariff comes from"):
        _show_sources()
