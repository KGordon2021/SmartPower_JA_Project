"""Saving tips matched to this household, with the baseline for comparison."""

import pandas as pd
import streamlit as st

import config
from modules import energy, tips
from screens import look
from screens.tariff import (
    bill_caption, billed_kwh, household_bill, rates_caption,
    with_header_background
)

ALL_CATEGORIES = "All"


def _show_tip(place, match, cost_by_appliance=None, delay=0.0):
    """One tip as a card, as the design: its category and ID, a headline
    for the appliance it is matched to, then the advice."""
    tip = match["tip"]
    headline = ""
    if cost_by_appliance and match.get("appliance"):
        cost = energy.format_money(cost_by_appliance[match["appliance"]])
        headline = (f"{match['appliance']} uses {match['share'] * 100:.0f}% "
                    f"of your electricity, about {cost} a month")
    place.html(look.tip_card_html(
        tip["category"], tip["id"], tip["text"], headline, delay
    ))


def _show_tips_in_a_row(matches, cost_by_appliance=None):
    for position, (column, match) in enumerate(
            zip(st.columns(len(matches)), matches)):
        _show_tip(column, match, cost_by_appliance, 0.3 + position * 0.1)


def _show_library(all_tips):
    """Every tip in a table, with a filter by category."""
    categories = sorted({tip["category"] for tip in all_tips})
    chosen = st.pills(
        "Category",
        [ALL_CATEGORIES] + categories,
        default=ALL_CATEGORIES,
        key="tips_library_category"
    )
    shown = [
        tip for tip in all_tips
        if chosen in (None, ALL_CATEGORIES) or tip["category"] == chosen
    ]
    library = pd.DataFrame([
        {"Tip": tip["id"], "Category": tip["category"], "Advice": tip["text"]}
        for tip in sorted(shown, key=lambda tip: (tip["category"], tip["id"]))
    ]).set_index("Tip")
    st.table(with_header_background(library))


def _show_sources(all_tips):
    """Where each tip comes from: one line if they all share a source,
    otherwise a table with one row per tip."""
    sources = sorted({tip["source"] for tip in all_tips})
    if len(sources) == 1:
        st.caption(f"Source of every tip: {sources[0]}")
        return
    table = pd.DataFrame([
        {"Tip": tip["id"], "Source": tip["source"]}
        for tip in sorted(all_tips, key=lambda tip: tip["id"])
    ]).set_index("Tip")
    st.table(with_header_background(table))


def show_tips():
    st.title("How to cut the bill")
    st.write(
        "Saving tips picked for this household's biggest users of "
        "electricity."
    )

    household = st.session_state.household
    appliances = household["appliances"]
    all_tips = st.session_state.tips

    if not appliances:
        st.info("Add appliances first, on the Appliances screen.")
        return

    # Each appliance's share of the household's bill, as on the Dashboard.
    # A bill upload changes the kWh and costs, not the shares, so the same
    # tips are matched either way.
    billed = billed_kwh()
    bill = household_bill(appliances)
    rows = energy.breakdown(
        appliances, bill["cost_per_kwh"], billed,
        total_cost=bill["current_charges"]
    )
    cost_by_appliance = {row["name"]: row["cost_per_month"] for row in rows}
    matches = tips.match_tips(rows, all_tips, limit=3)

    column1, column2, column3 = st.columns(3)
    look.tile(column1, "Tips matched", str(len(matches)), kind="mango")
    look.tile(column2, "Largest user", rows[0]["name"],
              f"{rows[0]['share'] * 100:.0f}% of the total", delay=.08,
              pink=True)
    look.tile(column3, "Tips in the library", str(len(all_tips)), delay=.16)

    if matches:
        look.section_title(
            st, "Matched to this household",
            "A tip appears when the appliance it names is one of this "
            "household's larger users. These are rules, not guesses."
        )
        _show_tips_in_a_row(matches, cost_by_appliance)
    else:
        look.section_title(st, "Matched to this household")
        st.info(
            "No appliance is a large enough share of the total to trigger "
            "a specific tip. The general advice below still applies."
        )

    look.section_title(st, "More tips")
    with st.expander("Compare with the baseline (no AI)"):
        st.caption(
            "The baseline shows the same three generally useful tips to "
            "every household, whatever appliances it has. The scores for "
            "both methods are in docs/evaluation_results.md."
        )
        baseline = tips.baseline_tips(all_tips, config.BASELINE_TIP_IDS)
        if baseline:
            _show_tips_in_a_row(baseline)

    with st.expander(f"The full tips library ({len(all_tips)} tips)"):
        _show_library(all_tips)

    with st.expander("Where the tips come from"):
        _show_sources(all_tips)

    # Where the units come from, and which tariff and rates the J$
    # figures above were built on.
    from_bill = bill_caption(appliances)
    if from_bill:
        st.caption(from_bill)
    st.caption(rates_caption())
