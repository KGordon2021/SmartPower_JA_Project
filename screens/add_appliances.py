"""Appliance list: add and remove the household's appliances."""

import streamlit as st

import config
from modules import energy
from modules.storage import save_json
from screens import look
from screens.tariff import (
    bill_caption, bill_totals_caption, billed_kwh, household_bill,
    rates_caption
)


# How the rows can be sorted: (key, largest first). The key gets the
# appliance, its cost and the bill factor. None keeps the list's order.
SORTS = {
    "List order": (None, False),
    "kWh per month": (
        lambda appliance, cost, factor: energy.kwh_per_month(appliance), True),
    "Cost per month": (lambda appliance, cost, factor: cost, True),
    "Watts": (lambda appliance, cost, factor: float(appliance["watts"]), True),
    "Name": (lambda appliance, cost, factor: appliance["name"].lower(), False),
}


def _save():
    save_json(config.HOUSEHOLD_FILE, st.session_state.household)


def _show_add_form(appliances):
    with st.container(border=True, key="card_addform"), st.form(
            "add_appliance", clear_on_submit=True, border=False):
        look.section_title(st, "Add an appliance")
        column1, column2, column3, column4, column5 = st.columns(
            [2, 1, 1, 1, 0.6], vertical_alignment="bottom"
        )
        name = column1.text_input("Name", placeholder="Enter appliance name. e.g  Air conditioner")
        watts = column2.number_input(
            "Watts (from the label)", min_value=1, value=100, step=10
        )
        hours = column3.number_input(
            "Hours per day", min_value=0.0, max_value=24.0,
            value=1.0, step=0.5
        )
        quantity = column4.number_input(
            "Quantity", min_value=1, value=1, step=1
        )
        submitted = column5.form_submit_button(
            "Add", width="stretch", type="primary", icon=":material/add:"
        )

    if not submitted:
        return
    try:
        appliance = energy.validate_appliance(name, watts, hours, quantity)
    except ValueError as error:
        st.error(str(error))
        return

    existing = [a["name"].lower() for a in appliances]
    if appliance["name"].lower() in existing:
        st.error(f"{appliance['name']} is already in the list.")
        return

    appliances.append(appliance)
    _save()
    st.session_state.appliance_message = f"Added {appliance['name']}."
    st.rerun()


def _show_current(appliances, average_rate, billed, total_cost):
    # 1.0 with no bill. With one, what turns each appliance's estimate
    # into its share of the bill's kWh, as on the Dashboard.
    estimate = energy.household_kwh_per_month(appliances)
    factor = energy.bill_factor(estimate, billed)
    # Whole cents that add up to the household's bill exactly.
    costs = energy.share_out(
        total_cost, [energy.kwh_per_month(appliance) for appliance in appliances]
    )
    card = st.container(border=True, key="card_table")
    # The title on the left; the sort chips and "Remove selected" on the
    # right, as in the design. The button is drawn once the rows are, as
    # it needs to know which are ticked.
    top_left, top_right = card.columns([1, 1.6], vertical_alignment="center")
    look.section_title(top_left, "Current appliances",
                       "Tick a row to select it for removal.")
    controls = top_right.container(horizontal=True, vertical_alignment="center",
                                   horizontal_alignment="right", gap="small")
    # Each appliance as a rounded row with a tick box for removal. The
    # rows can be sorted; the tick boxes keep to their appliance.
    sort_by = controls.segmented_control(
        "Sort by", list(SORTS), default="List order", required=True,
        key="appliance_sort", label_visibility="collapsed", width="content"
    )
    remove_slot = controls.empty()
    positions = list(range(len(appliances)))
    sort_key, largest_first = SORTS[sort_by or "List order"]
    if sort_key:
        positions.sort(
            key=lambda i: sort_key(appliances[i], costs[i], factor),
            reverse=largest_first
        )

    # A new key after every removal redraws the rows with nothing ticked.
    version = st.session_state.get("appliance_table_version", 0)
    labels = ["", "Appliance", "Watts", "Hours per day", "Quantity",
              "kWh per month", "Cost per month"]
    widths = [0.35, 2.4, 1, 1.1, 1, 1.2, 1.4]
    ticked = []
    with card:
        look.table_header(labels, widths, [False, False] + [True] * 5)
        for position in positions:
            appliance = appliances[position]
            with st.container(key=f"row_app_{position}"):
                cells = st.columns(widths, vertical_alignment="center")
                if cells[0].checkbox(
                    f"Select {appliance['name']}",
                    key=f"pick_{version}_{position}",
                    label_visibility="collapsed"
                ):
                    ticked.append(position)
                cells[1].markdown(
                    f"{look.appliance_icon(appliance['name'])} "
                    f"**{appliance['name']}**"
                )
                look.cell(cells[2], f"{float(appliance['watts']):,.0f} W", True)
                look.cell(cells[3],
                          f"{float(appliance['hours_per_day']):.1f} h", True)
                look.cell(cells[4], energy.quantity_of(appliance), True)
                look.cell(cells[5], f"{energy.kwh_per_month(appliance) * factor:,.2f}", True)
                look.cell(cells[6], energy.format_money(costs[position]),
                          True, strong=True)
    ticked.sort()
    names = [appliances[position]["name"] for position in ticked]

    label = f"Remove selected ({len(ticked)})" if ticked else "Remove selected"
    if remove_slot.button(label, disabled=not ticked, width="content",
                          key="remove_selected", icon=":material/delete:"):
        for position in reversed(ticked):
            appliances.pop(position)
        _save()
        st.session_state.appliance_message = "Removed " + ", ".join(names) + "."
        st.session_state.appliance_table_version = version + 1
        st.rerun()
    if ticked:
        card.caption("Selected: " + ", ".join(names))

    formula = (f"watts x hours per day x quantity x "
               f"{energy.DAYS_PER_MONTH} days ÷ 1000")
    if energy.uses_bill(estimate, billed):
        kwh_line = (f"kWh per month = the {energy.format_kwh(billed)} on "
                    f"Inside your bill "
                    f"x this appliance's share of the list's estimate "
                    f"({formula}).")
    else:
        kwh_line = f"kWh per month = {formula}."
    card.caption(
        "To change how many you own, edit Quantity on the Dashboard. "
        f"{kwh_line} "
        f"Cost per month = kWh per month x J\\${average_rate:,.2f}, the "
        f"household's average cost per kWh: its share of the whole bill. "
        f"{rates_caption()}"
    )


def show_appliances():
    st.title("Appliances")
    st.write(
        "The appliances in this household: each one's power in watts, how "
        "many hours it runs on a normal day, and how many you own."
    )

    household = st.session_state.household
    appliances = household["appliances"]

    # The household's bill for all the appliances together. Dividing it
    # by their total kWh gives the average cost per kWh. With a bill
    # uploaded, the total is the bill's kWh.
    billed = billed_kwh()
    total_kwh = energy.household_kwh(appliances, billed)
    bill = household_bill(appliances)
    totals_caption = bill_totals_caption(appliances, bill)

    if totals_caption:
        # The amount to pay first: the bill's total due, after any credit
        # or balance brought forward.
        column1, column2, column4, column3 = st.columns(4)
        look.tile(column4, "Amount to pay",
                  energy.format_money(bill["total_due"]), delay=.16)
    else:
        column1, column2, column3 = st.columns(3)
    look.tile(column1, "Appliances", str(len(appliances)))
    look.tile(column2, "Used per month", energy.format_kwh(total_kwh),
              "from your bill" if totals_caption else "", delay=.08)
    look.tile(
        column3,
        "Current charges" if totals_caption
        else "Estimated cost per month",
        energy.format_money(bill["current_charges"]) if appliances
        else energy.format_money(0), delay=.24
    )
    # Where the units come from, in the mango notice.
    from_bill = bill_caption(appliances) if appliances else None
    look.notice(st, [from_bill, totals_caption])

    # One line saying what the last Add or Remove did.
    message = st.session_state.pop("appliance_message", None)
    if message:
        st.success(message)

    _show_add_form(appliances)

    if not appliances:
        with st.container(border=True, key="card_table"):
            look.section_title(st, "Current appliances")
            st.info("No appliances yet. Add one above.")
        return
    _show_current(
        appliances, bill["cost_per_kwh"], billed, bill["current_charges"]
    )
