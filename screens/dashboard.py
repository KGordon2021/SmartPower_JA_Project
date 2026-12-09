"""Where the electricity goes, what it costs, and the what-if control."""

import streamlit as st

import config
from modules import energy, tips
from modules.storage import save_json
from screens import look
from screens.tariff import (
    bill_caption, bill_is_uploaded, bill_totals_caption, billed_kwh,
    household_bill, period_text, rates_caption, show_bill_upload
)

TOTAL_LABEL = "Total"

TABLE_ROWS = 6      # rows shown before "Show all"

# Relative widths of the table's columns, in the order they are drawn.
COLUMN_WIDTHS = {
    "Appliance": 2.4, "Quantity": 1.3, "Hours per day": 1.1,
    "kWh per month": 1.1, "Cost per month": 1.3, "Share": 0.9
}
NUMBER_COLUMNS = {"Hours per day", "kWh per month", "Cost per month", "Share"}

def _set_quantity(appliances, name, key):
    """Save a quantity typed into a row. Runs before the page is redrawn."""
    try:
        quantity = energy.parse_quantity(st.session_state[key])
    except ValueError as problem:
        st.session_state.quantity_error = (
            f"{name}: {problem} The old value was kept."
        )
        return
    for appliance in appliances:
        if appliance["name"] == name:
            appliance["quantity"] = quantity
            break
    save_json(config.HOUSEHOLD_FILE, st.session_state.household)


def _row_texts(row):
    """How each column of one row is written on screen."""
    return {
        "Appliance": row["name"],
        "Hours per day": f"{row['hours_per_day']:.1f} h",
        "kWh per month": f"{row['kwh_per_month']:,.2f}",
        "Cost per month": energy.format_money(round(row["cost_per_month"], 2)),
        "Share": f"{row['share'] * 100:.1f}%"
    }


def _show_breakdown_table(appliances, rows, total_kwh, total_cost):
    """The appliance table, as rounded rows. Quantity is the one editable
    column: a number box in each row, saved as soon as it changes."""
    message = st.session_state.pop("quantity_error", None)
    if message:
        st.error(message)

    # The totals. The cost is the household's bill, which the cost figure
    # at the top also shows. The rows are whole cents shared out of it
    # (energy.share_out), so they add up to it exactly.
    totals = {
        "Appliance": TOTAL_LABEL,
        "Quantity": f"{sum(row['quantity'] for row in rows)}",
        # The Hours per day column added up, as it is shown: one figure
        # per row, not multiplied by the quantity.
        "Hours per day": f"{sum(row['hours_per_day'] for row in rows):,.1f} h",
        "kWh per month": f"{round(total_kwh, 2):,.2f}",
        "Cost per month": energy.format_money(round(total_cost, 2)),
        "Share": "100.0%" if total_kwh > 0 else "0.0%"
    }

    with st.container(border=True, key="card_table"):
        # Title on the left; on the right, chips that show or hide the
        # kWh, cost and share columns, as in the design.
        top_left, top_right = st.columns([2, 1], vertical_alignment="center")
        look.section_title(top_left, "Appliance by appliance",
                           "Change a quantity to say how many you own.")
        chips = {"kWh": "kWh per month", "Cost": "Cost per month",
                 "Share": "Share"}
        with top_right:
            chosen = st.pills(
                "Columns to show", list(chips), selection_mode="multi",
                default=list(chips), key="breakdown_columns",
                label_visibility="collapsed", width="content"
            )
        shown = ["Appliance", "Quantity", "Hours per day"] + [
            chips[chip] for chip in chips if chip in (chosen or [])
        ]
        widths = [COLUMN_WIDTHS[name] for name in shown]

        # Sorted by use, largest first. The first rows show; the rest
        # open with "Show all".
        ordered = sorted(rows, key=lambda row: row["kwh_per_month"],
                         reverse=True)
        show_all = st.session_state.get("breakdown_show_all", False)
        visible = ordered if show_all else ordered[:TABLE_ROWS]

        look.table_header(
            shown, widths, [name in NUMBER_COLUMNS for name in shown]
        )
        for position, row in enumerate(visible):
            texts = _row_texts(row)
            with st.container(key=f"row_dash_{position}"):
                cells = st.columns(widths, vertical_alignment="center")
                for cell, name in zip(cells, shown):
                    if name == "Appliance":
                        cell.markdown(f"**{row['name']}**")
                    elif name == "Quantity":
                        key = f"quantity_{row['name']}"
                        st.session_state[key] = int(row["quantity"])
                        cell.number_input(
                            f"How many: {row['name']}", key=key,
                            min_value=1, step=1, label_visibility="collapsed",
                            on_change=_set_quantity,
                            args=(appliances, row["name"], key),
                            help="How many of this appliance. A whole "
                                 "number, 1 or more."
                        )
                    else:
                        look.cell(cell, texts[name], number=True,
                                  strong=name == "Share")
        with st.container(key="row_total"):
            cells = st.columns(widths, vertical_alignment="center")
            totals["Appliance"] = f"{TOTAL_LABEL}, {len(rows)} appliances"
            for cell, name in zip(cells, shown):
                look.cell(cell, totals[name], number=name in NUMBER_COLUMNS)
        if len(ordered) > TABLE_ROWS:
            st.toggle(
                f"Show all {len(ordered)} appliances",
                key="breakdown_show_all"
            )


CHART_ROWS = 8      # bars on the chart; every appliance is in the table


def _show_chart(rows):
    """Rounded bars in a white card, the largest users first."""
    top = rows[:CHART_ROWS]
    largest = max((row["kwh_per_month"] for row in top), default=0) or 1
    bars = [
        (row["name"], row["kwh_per_month"], row["kwh_per_month"] / largest)
        for row in top
    ]
    note = (f"The {len(top)} largest of {len(rows)} appliances. "
            "Every one is in the table below."
            if len(rows) > len(top) else "")
    look.bar_chart(st, "Which appliances use the most", "kWh per month",
                   bars, note)


def _show_what_if(appliances, rows, total_kwh, total_cost, billed):
    look.section_title(
        st, "What if",
        "Change the hours on one appliance and watch the estimate move."
    )

    # One under the other: the what-if sits in the narrower right-hand
    # column of the Dashboard, beside the chart.
    names = [row["name"] for row in rows]
    chosen = st.selectbox("Appliance", names, index=0)
    if chosen is None:
        chosen = names[0]
    current_hours = next(
        appliance["hours_per_day"]
        for appliance in appliances
        if appliance["name"] == chosen
    )
    new_hours = st.slider(
        "Hours per day", 0.0, 24.0, float(current_hours), 0.5
    )

    changed = energy.what_if(appliances, chosen, new_hours)
    # With a bill loaded, the bill's kWh moves by the same proportion.
    new_kwh = energy.what_if_kwh(appliances, changed, billed)
    # On the same terms as the total: with a bill loaded, its late fee or
    # incentive and interest on deposit stay in both figures.
    new_cost = household_bill(appliances, new_kwh)["current_charges"]
    saving = total_cost - new_cost

    if abs(saving) <= 0.005:
        st.caption(
            f"The {chosen.lower()} runs {float(current_hours):.1f} hours a "
            f"day now. Move the slider to see what a change would do."
        )
        return

    # One line, as in the design: the new hours on the left, the change
    # in the bill on the right; the yearly figure and new use under it.
    direction = "Save about" if saving > 0 else "Adds about"
    look.what_if_result(
        st,
        f"{new_hours:.1f} hours a day (now {float(current_hours):.1f})",
        f"{direction} {energy.format_money(abs(saving))} a month",
        f"{energy.format_money(abs(saving) * 12)} a year · new use "
        f"{energy.format_kwh(new_kwh)} a month "
        f"({new_kwh - total_kwh:+,.1f} kWh) · new cost "
        f"{energy.format_money(new_cost)}",
        saving > 0
    )


def _subtitle(appliances):
    """The line under the title: which bill or units are in use."""
    if bill_is_uploaded():
        period = period_text(st.session_state.uploaded_bill)
        loaded = f"Your bill for {period} is loaded." if period else \
            "Your bill is loaded."
        return (f"{loaded} Its units are shared among your appliances on "
                "every screen.")
    return ("Using the units on Inside your bill. Add your bill to use your "
            "own.")


def show_dashboard():
    household = st.session_state.household
    appliances = household["appliances"]

    # Title and subtitle on the left; "Add your bill" on the right. The
    # uploader, its privacy note and "Remove this bill" open from it.
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    with left:
        st.title("Where your electricity goes")
        if appliances:
            st.caption(_subtitle(appliances))
    with right, st.container(key="add_bill", horizontal=True,
                             horizontal_alignment="right"):
        with st.popover("Add your bill", icon=":material/add_circle:"):
            show_bill_upload(on_dashboard=True)

    if not appliances:
        st.info("Add appliances first, on the Appliances screen.")
        return

    # The tiers are applied to the household's total kWh, then the bill is
    # shared out to each appliance in proportion to its kWh. With a bill
    # uploaded, the total is the bill's kWh, shared out the same way.
    billed = billed_kwh()
    total_kwh = energy.household_kwh(appliances, billed)
    # With a bill loaded the cost is the bill's own current charges, late
    # fee or incentive and interest on deposit included, and the rows are
    # whole cents that add up to it exactly.
    bill = household_bill(appliances)
    total_cost = bill["current_charges"]
    rows = energy.breakdown(
        appliances, bill["cost_per_kwh"], billed, total_cost=total_cost
    )
    totals_caption = bill_totals_caption(appliances, bill)

    # "per month" is in the labels: in the value it was cut off to
    # "810.0 kWh / m..." on narrower windows.
    # The money figure comes first, on the teal sun card, and is a little
    # wider than the other three.
    days = (st.session_state.uploaded_bill.get("days_in_month")
            if bill_is_uploaded() else None) or energy.DAYS_PER_MONTH
    column1, column2, column3, column4 = st.columns([1.35, 1, 1, 1])
    if totals_caption:
        # With a bill loaded, the amount to pay comes first: the bill's
        # total due, after any credit or balance brought forward. The
        # current charges beside it are what the appliances share.
        look.sun_card(
            column1, "Amount to pay", energy.format_money(bill["total_due"]),
            "Current charges plus any balance brought forward"
        )
        look.tile(column3, "Current charges", energy.format_money(total_cost),
                  "Each line is on Inside your bill", delay=.16)
    else:
        look.sun_card(
            column1, "Estimated cost per month",
            energy.format_money(total_cost),
            "From the starting kWh on Inside your bill"
        )
        look.tile(column3, "Average cost per kWh",
                  energy.format_money(bill["cost_per_kwh"]),
                  "Its share of the whole bill", delay=.16)
    look.tile(column2, "Used per month", energy.format_kwh(total_kwh),
              f"{total_kwh / days:,.2f} kWh a day", delay=.08)
    look.tile(column4, "Largest user", rows[0]["name"],
              f"{rows[0]['share'] * 100:.0f}% of the total", delay=.24,
              pink=True)

    # The explanations that were under the cards, one click away.
    from_bill = bill_caption(appliances)
    if from_bill or totals_caption:
        with st.expander("How these figures are worked out",
                         icon=":material/info:"):
            if from_bill:
                st.caption(from_bill)
            if totals_caption:
                st.caption(totals_caption)

    # As in the Island Daylight design: the chart on the left, and on the
    # right this household's top saving tip and the what-if. On a phone
    # the right-hand column drops under the chart.
    left, right = st.columns([1.5, 1], gap="medium")
    with left:
        _show_chart(rows)
    with right:
        matches = tips.match_tips(rows, st.session_state.tips, limit=1)
        if matches:
            look.tip_card(st, matches[0])
        with st.container(border=True, key="card_whatif"):
            _show_what_if(appliances, rows, total_kwh, total_cost, billed)

    _show_breakdown_table(appliances, rows, total_kwh, total_cost)

    # Which tariff and rates every J$ figure above was built on.
    if from_bill:
        month = (f"The shares come from the appliance list, which counts a "
                 f"month as {energy.DAYS_PER_MONTH} days.")
    else:
        month = f"A month is counted as {energy.DAYS_PER_MONTH} days."
    st.caption(f"{rates_caption()} {month}")
