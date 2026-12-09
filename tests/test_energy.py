"""Hand-worked examples. If these fail, every number in the app is wrong."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import energy


FRIDGE = {"name": "Refrigerator", "watts": 150, "hours_per_day": 24, "quantity": 1}
AC = {"name": "Air conditioner", "watts": 1500, "hours_per_day": 8, "quantity": 1}
BULBS = {"name": "LED bulbs", "watts": 10, "hours_per_day": 6, "quantity": 8}


def test_fridge_kwh():
    # 150 W x 24 h x 1 / 1000 = 3.6 kWh/day; x 30 = 108 kWh/month
    assert energy.kwh_per_day(FRIDGE) == 3.6
    assert energy.kwh_per_month(FRIDGE) == 108.0


def test_air_conditioner_kwh():
    # 1500 x 8 / 1000 = 12.0 kWh/day; x 30 = 360 kWh/month
    assert energy.kwh_per_day(AC) == 12.0
    assert energy.kwh_per_month(AC) == 360.0


def test_quantity_is_multiplied():
    # 10 W x 6 h x 8 bulbs / 1000 = 0.48 kWh/day; x 30 = 14.4 kWh/month
    assert energy.kwh_per_day(BULBS) == 0.48
    assert round(energy.kwh_per_month(BULBS), 10) == 14.4


def test_household_total_and_cost():
    household = [FRIDGE, AC, BULBS]
    total = energy.household_kwh_per_month(household)
    assert round(total, 10) == 482.4
    # 482.4 kWh x J$40.00 = J$19,296.00
    assert round(energy.cost_per_month(total, 40.0), 2) == 19296.00


def test_shares_and_ordering():
    rows = energy.breakdown([FRIDGE, AC, BULBS], 40.0)
    assert rows[0]["name"] == "Air conditioner"      # largest user first
    assert round(rows[0]["share"], 3) == 0.746        # 360 / 482.4
    assert round(sum(row["share"] for row in rows), 6) == 1.0


def test_what_if_reduces_use_without_touching_the_original():
    household = [dict(AC), dict(FRIDGE)]
    changed = energy.what_if(household, "Air conditioner", 6)
    assert energy.kwh_per_month(changed[0]) == 270.0   # 1500 x 6 x 30 / 1000
    assert household[0]["hours_per_day"] == 8          # original untouched


def test_validation_rejects_bad_input():
    import pytest
    with pytest.raises(ValueError):
        energy.validate_appliance("", 100, 1, 1)
    with pytest.raises(ValueError):
        energy.validate_appliance("Fan", 0, 1, 1)
    with pytest.raises(ValueError):
        energy.validate_appliance("Fan", 60, 25, 1)
    with pytest.raises(ValueError):
        energy.validate_appliance("Fan", 60, 5, 0)


def test_quantity_three_triples_kwh_and_cost():
    one = energy.breakdown([FRIDGE], 40.0)[0]
    three = energy.breakdown([dict(FRIDGE, quantity=3)], 40.0)[0]
    assert one["kwh_per_month"] == 108.0
    assert one["cost_per_month"] == 4320.0             # 108 x J$40.00
    assert round(three["kwh_per_month"], 10) == 324.0
    assert round(three["cost_per_month"], 10) == 12960.0
    assert one["share"] == 1.0 and three["share"] == 1.0


def test_shares_use_quantity_and_sum_to_100():
    rows = energy.breakdown([dict(FRIDGE, quantity=3), AC, BULBS], 40.0)
    # fridges 324 + AC 360 + bulbs 14.4 = 698.4 kWh
    by_name = {row["name"]: row for row in rows}
    assert round(by_name["Refrigerator"]["share"] * 100, 1) == 46.4
    assert round(sum(row["share"] for row in rows) * 100, 1) == 100.0
    total_cost = sum(row["cost_per_month"] for row in rows)
    assert round(total_cost, 2) == round(698.4 * 40.0, 2)


def test_missing_quantity_counts_as_one():
    old_entry = {"name": "Refrigerator", "watts": 150, "hours_per_day": 24}
    assert energy.kwh_per_month(old_entry) == 108.0
    assert energy.breakdown([old_entry], 40.0)[0]["quantity"] == 1


def test_empty_or_zero_household_does_not_divide_by_zero():
    assert energy.breakdown([], 40.0) == []
    idle = {"name": "Fan", "watts": 60, "hours_per_day": 0, "quantity": 2}
    assert energy.breakdown([idle], 40.0)[0]["share"] == 0.0


def test_quantity_rejects_blank_negative_and_decimal():
    import pytest
    for bad in ["", "  ", None, float("nan"), -1, 0, 2.5, "2.5", "two", True]:
        with pytest.raises(ValueError):
            energy.parse_quantity(bad)
    with pytest.raises(ValueError):
        energy.validate_appliance("Fan", 60, 5, 2.5)
    assert energy.parse_quantity(3) == 3
    assert energy.parse_quantity(3.0) == 3
    assert energy.parse_quantity("4") == 4


def test_money_format():
    assert energy.format_money(19296.0) == "J$19,296.00"


# --- Sharing an uploaded bill's kWh among the appliances ---------------
# FRIDGE + AC + BULBS estimate 482.4 kWh. A bill of 241.2 kWh is half of
# that, so every appliance is given half of its estimate.

def test_a_bill_is_shared_out_by_each_appliances_share():
    rows = energy.breakdown([FRIDGE, AC, BULBS], 40.0, billed_kwh=241.2)
    by_name = {row["name"]: row for row in rows}
    assert round(by_name["Air conditioner"]["kwh_per_month"], 10) == 180.0
    assert round(by_name["Refrigerator"]["kwh_per_month"], 10) == 54.0
    assert round(by_name["LED bulbs"]["kwh_per_month"], 10) == 7.2
    assert round(sum(row["kwh_per_month"] for row in rows), 10) == 241.2
    # Per day is scaled the same way: still kWh per month / 30.
    assert round(by_name["Air conditioner"]["kwh_per_day"], 10) == 6.0
    # The cost follows the shared-out kWh: 180 x J$40.00.
    assert round(by_name["Air conditioner"]["cost_per_month"], 6) == 7200.0
    # The estimate is kept, and the shares and the order do not change.
    assert by_name["Air conditioner"]["estimated_kwh_per_month"] == 360.0
    assert round(by_name["Air conditioner"]["share"], 3) == 0.746
    assert [row["name"] for row in rows] == [
        "Air conditioner", "Refrigerator", "LED bulbs"
    ]


def test_without_a_bill_the_breakdown_is_unchanged():
    household = [FRIDGE, AC, BULBS]
    plain = energy.breakdown(household, 40.0)
    assert energy.breakdown(household, 40.0, billed_kwh=None) == plain
    for row in plain:
        appliance = next(a for a in household if a["name"] == row["name"])
        assert row["kwh_per_month"] == energy.kwh_per_month(appliance)
        assert row["kwh_per_day"] == energy.kwh_per_day(appliance)
        assert row["estimated_kwh_per_month"] == row["kwh_per_month"]
        assert row["cost_per_month"] == row["kwh_per_month"] * 40.0


def test_a_bill_is_not_shared_when_it_or_the_list_adds_up_to_nothing():
    household = [FRIDGE, AC, BULBS]
    plain = energy.breakdown(household, 40.0)
    for no_units in (0, 0.0, -5):
        assert energy.breakdown(household, 40.0, billed_kwh=no_units) == plain
    idle = {"name": "Fan", "watts": 60, "hours_per_day": 0, "quantity": 2}
    row = energy.breakdown([idle], 40.0, billed_kwh=205.0)[0]
    assert row["kwh_per_month"] == 0.0 and row["share"] == 0.0
    assert energy.bill_factor(0.0, 205.0) == 1.0     # no division by zero


def test_the_household_total_is_the_bill_when_one_is_loaded():
    household = [FRIDGE, AC, BULBS]
    assert energy.household_kwh(household, 241.2) == 241.2
    assert round(energy.household_kwh(household), 10) == 482.4
    assert round(energy.household_kwh(household, None), 10) == 482.4
    assert energy.household_kwh([], 241.2) == 0.0
    assert not energy.uses_bill(0.0, 241.2)
    assert not energy.uses_bill(482.4, None)
    assert energy.uses_bill(482.4, 241.2)
    assert energy.bill_factor(482.4, 241.2) == 0.5


def test_what_if_with_a_bill_moves_it_by_the_same_proportion():
    household = [dict(FRIDGE), dict(AC), dict(BULBS)]
    changed = energy.what_if(household, "Air conditioner", 6)
    # The estimate goes from 482.4 to 392.4 kWh. Without a bill the new
    # total is the new estimate; with one, 241.2 x 392.4 / 482.4 = 196.2.
    assert round(energy.what_if_kwh(household, changed), 10) == 392.4
    assert round(energy.what_if_kwh(household, changed, 241.2), 10) == 196.2
    # No change, no movement: exactly the billed kWh.
    same = energy.what_if(household, "Air conditioner", 8)
    assert energy.what_if_kwh(household, same, 241.2) == 241.2


def test_share_out_gives_whole_cents_that_add_up_exactly():
    # 100.00 three ways is 33.33 each and one cent over: it goes to one part.
    parts = energy.share_out(100.00, [1, 1, 1])
    assert sorted(parts) == [33.33, 33.33, 33.34]
    assert round(sum(parts), 2) == 100.00
    # Nothing to share by: every part is 0.
    assert energy.share_out(100.00, [0, 0]) == [0.0, 0.0]


def test_breakdown_costs_add_up_to_a_real_bill_to_the_cent():
    # Current charges of the bill invoiced 26-Nov-2025: 9,286.78 for 175.61 kWh.
    rows = energy.breakdown(
        [FRIDGE, AC, BULBS], billed_kwh=175.61, total_cost=9286.78
    )
    cents = [round(row["cost_per_month"] * 100) for row in rows]
    assert all(abs(row["cost_per_month"] * 100 - cent) < 1e-6
               for row, cent in zip(rows, cents))
    assert sum(cents) == 928678
    assert abs(sum(row["kwh_per_month"] for row in rows) - 175.61) < 1e-9
