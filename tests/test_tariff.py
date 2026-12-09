"""Hand-worked bills. If these fail, the Inside your bill screen is wrong.

Every line is rounded to whole cents, half-up, before it is added.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import tariff

# The supplied check cases: fuel 33.008, ipp 13.84, fx 1.63%.
FUEL, IPP, FX = 33.008, 13.84, 1.63

# case, kWh, late, on_time, balance, taxable, current_charges, total_due
CASES = [
    ("A", 155.74, False, False, 0, 10105.67, 9802.50, 9802.50),
    ("B", 155.74, False, True, 0, 10105.67, 9552.50, 9552.50),
    # C was 10105.67 / 10070.00 until 4 December 2026, when the late fee
    # became a taxable line that gets the rebate and subsidy too (see the
    # real bills test below): 9802.50 + 250.00 - 3% of 250.00.
    ("C", 155.74, True, False, 0, 10355.67, 10045.00, 10045.00),
    ("D", 155.74, False, False, 5000, 10105.67, 9802.50, 14802.50),
    ("E", 155.74, False, False, -500, 10105.67, 9802.50, 9302.50),
    ("F", 80, False, False, 0, 5036.85, 4885.74, 4885.74),
    ("G", 100, False, False, 0, 6142.72, 5958.44, 5958.44),
    # H was 6027.41 until 30 November 2026, when GCT and the subsidy were
    # changed to be worked out on each line (see the JPS sample test below).
    ("H", 101, False, False, 0, 6213.82, 6027.40, 6027.40),
    ("I", 250, False, False, 0, 16807.26, 16303.04, 16303.04),
    ("J", 251, False, False, 0, 16878.36, 18059.85, 18059.85),
    ("K", 300, False, False, 0, 20362.11, 21787.46, 21787.46),
]


@pytest.mark.parametrize(
    "case, kwh, late, on_time, balance, taxable, current, total", CASES
)
def test_supplied_cases(case, kwh, late, on_time, balance,
                        taxable, current, total):
    bill = tariff.calculate_bill(kwh, FUEL, IPP, FX, balance, late, on_time)
    assert bill["taxable"] == taxable
    assert bill["current_charges"] == current
    assert bill["total_due"] == total


def test_case_a_line_by_line():
    bill = tariff.calculate_bill(155.74, FUEL, IPP, FX)
    assert bill["tier1"] == 831.00
    assert bill["tier2"] == 1329.96
    assert bill["energy_subtotal"] == 2764.50
    assert bill["fx"] == 45.06
    assert bill["fuel"] == 5140.67
    assert bill["ipp"] == 2155.44
    assert bill["gct"] == 707.40
    assert bill["rebate"] == 707.40
    assert bill["subsidy"] == 303.17


def test_tier2_starts_above_100_kwh():
    assert tariff.calculate_bill(100, FUEL, IPP, FX)["tier2"] == 0.0
    assert tariff.calculate_bill(101, FUEL, IPP, FX)["tier2"] == 23.86


def test_relief_stops_above_250_kwh():
    at_limit = tariff.calculate_bill(250, FUEL, IPP, FX)
    above = tariff.calculate_bill(251, FUEL, IPP, FX)
    assert at_limit["rebate"] == 1176.51 and at_limit["subsidy"] == 504.22
    assert above["rebate"] == 0.0 and above["subsidy"] == 0.0
    assert round(above["total_due"] - at_limit["total_due"], 2) == 1756.81
    assert tariff.calculate_bill(250.01, FUEL, IPP, FX)["rebate"] == 0.0


def test_late_wins_over_on_time():
    both = tariff.calculate_bill(155.74, FUEL, IPP, FX, late=True, on_time=True)
    assert both["late_fee"] == 250.00
    assert both["incentive"] == 0.0
    assert both["total_due"] == 10045.00


def test_late_fee_above_the_relief_limit_keeps_its_gct():
    # No rebate or subsidy above 250 kWh, so the fee costs 250 + 7%.
    on_time = tariff.calculate_bill(300, FUEL, IPP, FX)
    late = tariff.calculate_bill(300, FUEL, IPP, FX, late=True)
    assert round(late["total_due"] - on_time["total_due"], 2) == 267.50


# Nine real bills from one customer, invoices of November 2025 to October
# 2026, read on 4 December 2026. Only the figures the calculation needs
# and the two totals each bill prints: nothing that identifies anyone.
# kWh, fuel, ipp, fx %, balance b/f, late, on_time, deposit interest,
# printed CURRENT CHARGES, printed TOTAL
REAL_BILLS = [
    ("Nov 2025", 175.61, 27.649, 9.28, 3.336, -428.20, False, True, 0,
     9286.78, 8858.58),
    ("Dec 2025", 170.69, 29.836, 11.19, 3.202, -141.42, False, True, 62.27,
     9604.88, 9463.46),
    ("Jan 2026", 191.16, 26.284, 14.88, 2.446, -36.54, False, True, 0,
     10969.82, 10933.28),
    ("Feb 2026", 158.73, 29.73, 12.69, 1.312, -0.72, False, False, 0,
     9318.17, 9317.45),
    ("Mar 2026", 155.74, 33.008, 13.84, 1.168, -0.55, False, True, 0,
     9540.11, 9539.56),
    ("Apr 2026", 20.47, 26.852, 7.86, 1.85, 9539.56, True, False, 0,
     1696.05, 11235.61),
    ("May 2026", 20.88, 27.697, 9.12, 1.63, 6235.61, True, False, 0,
     1754.20, 7989.81),
    ("Sep 2026", 21.24, 27.629, 9.28, 2.077, -267.71, True, False, 0,
     1775.27, 1507.56),
    ("Oct 2026", 22.21, 29.756, 9.72, 2.515, 1507.56, True, False, 0,
     1876.64, 3384.20),
]


@pytest.mark.parametrize(
    "month, kwh, fuel, ipp, fx, balance, late, on_time, interest, "
    "current, total", REAL_BILLS
)
def test_real_bills_come_out_to_the_cent(month, kwh, fuel, ipp, fx, balance,
                                         late, on_time, interest,
                                         current, total):
    bill = tariff.calculate_bill(kwh, fuel, ipp, fx, balance, late, on_time,
                                 interest)
    assert bill["current_charges"] == current
    assert bill["total_due"] == total


def test_real_late_bill_line_by_line():
    # September 2026: the printed taxable total, GCT, rebate and subsidy
    # all include the 250.00 late fee.
    bill = tariff.calculate_bill(21.24, 27.629, 9.28, 2.077, -267.71, True)
    assert bill["late_fee"] == 250.00
    assert bill["taxable"] == 1830.19
    assert bill["gct"] == 128.12
    assert bill["rebate"] == 128.12
    assert bill["subsidy"] == 54.92


def test_balance_changes_total_due_only():
    base = tariff.calculate_bill(155.74, FUEL, IPP, FX)
    owed = tariff.calculate_bill(155.74, FUEL, IPP, FX, 5000)
    for line in base:
        if line != "total_due":
            assert owed[line] == base[line]


def test_each_line_is_rounded_before_it_is_added():
    # 300 kWh, fuel 20, ipp 5, fx 2.5%
    bill = tariff.calculate_bill(300, 20, 5, 2.5)
    assert bill["fx"] == 155.16                        # 155.1635 half-up
    assert bill["taxable"] == 13861.70                 # 6206.54+155.16+7500
    assert bill["gct"] == 970.32                       # 970.319
    assert bill["current_charges"] == 14832.02


def test_estimate_shares_the_whole_bill_out_by_kwh():
    # What the Dashboard does: tiers on the total, then share by kWh.
    from modules import energy
    household = [
        {"name": "Refrigerator", "watts": 150, "hours_per_day": 24, "quantity": 3},
        {"name": "Air conditioner", "watts": 1500, "hours_per_day": 8, "quantity": 1},
        {"name": "LED bulbs", "watts": 10, "hours_per_day": 6, "quantity": 8},
    ]
    total_kwh = energy.household_kwh_per_month(household)        # 698.4
    bill = tariff.estimate_bill(total_kwh, FUEL, IPP, FX)
    assert bill == tariff.calculate_bill(total_kwh, FUEL, IPP, FX)
    assert bill["late_fee"] == 0.0 and bill["incentive"] == 0.0

    rows = energy.breakdown(household, bill["cost_per_kwh"])
    shared_out = sum(row["cost_per_month"] for row in rows)
    assert round(shared_out, 2) == bill["current_charges"]
    fridge = next(row for row in rows if row["name"] == "Refrigerator")
    assert round(fridge["cost_per_month"] / bill["current_charges"], 6) == (
        round(324 / 698.4, 6)
    )


def test_estimate_falls_back_to_the_starting_rates():
    import config
    assert tariff.estimate_bill(300) == tariff.calculate_bill(
        300, config.DEFAULT_FUEL_RATE, config.DEFAULT_IPP_RATE,
        config.DEFAULT_FX_PERCENT
    )


def test_zero_use_is_the_customer_charge_only():
    bill = tariff.calculate_bill(0, 20, 5, 0)
    assert bill["taxable"] == 603.54
    assert bill["cost_per_kwh"] == 0.0                 # no division by zero


def test_cost_per_kwh_ignores_the_balance_brought_forward():
    # 14832.02 / 300 = 49.44
    bill = tariff.calculate_bill(300, 20, 5, 2.5, balance_brought_forward=900)
    assert round(bill["cost_per_kwh"], 2) == 49.44


def test_gct_is_worked_on_each_line_like_the_jps_sample_bill():
    # The sample bill in JPS's "Understanding your bill" guide: 205.04 kWh,
    # fuel 23.56, IPP 11.27, FX 3.225%, late. It prints GCT of 802.17 on
    # taxable charges of 11,459.42 (which include the 250.00 late fee),
    # and a rebate of 784.67. 7% of 11,459.42 is 802.1594, which would
    # round to 802.16: the printed figure is 7% of each line, rounded,
    # then added.
    bill = tariff.calculate_bill(205.04, 23.56, 11.27, 3.225, -2.01, True)
    assert bill["taxable"] == 11459.42             # as printed, with the fee
    assert bill["gct"] == 802.17                   # as printed
    # The sample prints a rebate of 784.67 and a subsidy of 336.28, which
    # leave the late fee out, and so a total of 11,138.63. Real late bills
    # work both on the fee as well (test_real_bills_come_out_to_the_cent),
    # and the app follows the real bills: it is 25.00 below this sample.
    assert bill["rebate"] == 802.17
    assert bill["subsidy"] == 343.78
    assert bill["current_charges"] == 11115.64
    assert bill["total_due"] == 11113.63
    assert round(11138.63 - bill["total_due"], 2) == 25.00


def test_interest_on_deposit_is_taken_off_the_current_charges():
    base = tariff.calculate_bill(155.74, FUEL, IPP, FX)
    credited = tariff.calculate_bill(155.74, FUEL, IPP, FX,
                                     deposit_interest=45.10)
    assert credited["deposit_interest"] == 45.10
    assert credited["current_charges"] == round(
        base["current_charges"] - 45.10, 2
    )
    assert credited["total_due"] == round(base["total_due"] - 45.10, 2)
    for line in ("taxable", "gct", "rebate", "subsidy"):
        assert credited[line] == base[line]
    assert base["deposit_interest"] == 0.0


def test_interest_on_deposit_cannot_be_negative():
    with pytest.raises(ValueError):
        tariff.calculate_bill(100, FUEL, IPP, FX, deposit_interest=-1)
