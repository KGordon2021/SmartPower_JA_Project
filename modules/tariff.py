"""The bill calculation, one line at a time.

Pure Python, like modules/energy.py: no Streamlit and no file reads, so
it can be unit tested against hand-worked bills (tests/test_tariff.py).
The fixed values live in config.py.

Money is worked in decimal arithmetic, not binary floating point. Each
of tier1, tier2, fx, fuel and ipp is rounded to whole cents, half-up,
BEFORE it is added to anything.

GCT, the rebate and the subsidy are worked out on each taxable line
(tier1, tier2, customer, fx, fuel, ipp and, on a late bill, the late
fee), rounded to the cent, and then added. That is how JPS's printed bills come out: the sample bill in its
"Understanding your bill" guide prints GCT of 802.17 where 7% of the
printed taxable total would round to 802.16. Working it on the total
and rounding once can be 1 cent off the bill.
"""

from decimal import Decimal, ROUND_HALF_UP

import config

CENT = Decimal("0.01")
ZERO = Decimal("0")


def _decimal(value):
    # Through str() so 8.31 becomes exactly 8.31, not 8.3100000000000004...
    return Decimal(str(value))


def _cents(amount):
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def estimate_bill(kwh, fuel_rate=None, ipp_rate=None, fx_percent=None):
    """The bill for a month's use, as the other screens estimate it.

    No late fee, incentive or balance: those depend on payment, not on
    use. Rates left out fall back to the starting values in config.py.
    """
    if fuel_rate is None:
        fuel_rate = config.DEFAULT_FUEL_RATE
    if ipp_rate is None:
        ipp_rate = config.DEFAULT_IPP_RATE
    if fx_percent is None:
        fx_percent = config.DEFAULT_FX_PERCENT
    return calculate_bill(kwh, fuel_rate, ipp_rate, fx_percent)


def _on_each_line(lines, rate):
    """A percentage of each line, each rounded to the cent, then added."""
    return sum((_cents(line * rate) for line in lines), ZERO)


def calculate_bill(kwh, fuel_rate, ipp_rate, fx_percent,
                   balance_brought_forward=0.0, late=False, on_time=False,
                   deposit_interest=0.0):
    """Every line of the bill, in the order it is worked out.

    deposit_interest is the "Interest on Deposit Applied" credit some
    bills print: a positive amount here is taken off the current charges.
    """
    kwh = _decimal(kwh)
    if kwh < 0:
        raise ValueError("kWh cannot be negative.")
    deposit_interest = _cents(_decimal(deposit_interest))
    if deposit_interest < 0:
        raise ValueError("Interest on deposit cannot be negative.")

    tier1_limit = _decimal(config.TIER1_LIMIT_KWH)
    gct_rate = _decimal(config.GCT_RATE)

    tier1 = _cents(min(kwh, tier1_limit) * _decimal(config.TIER1_RATE))
    tier2 = _cents(
        max(kwh - tier1_limit, ZERO) * _decimal(config.TIER2_RATE)
    )
    customer = _cents(_decimal(config.CUSTOMER_CHARGE))
    energy_subtotal = tier1 + tier2 + customer

    fx = _cents(energy_subtotal * _decimal(fx_percent) / 100)
    fuel = _cents(kwh * _decimal(fuel_rate))
    ipp = _cents(kwh * _decimal(ipp_rate))

    # The late fee is a taxable line like the others: real bills print it
    # as "Late Payment Fee (T)" inside TOTAL TAXABLE CHARGES, and work the
    # GCT, the rebate and the subsidy on it too. Checked against four real
    # late bills (April, May, September and October 2026): leaving the fee
    # out of the rebate and subsidy made each one J$25.00 too high.
    if late:
        late_fee = _cents(_decimal(config.LATE_FEE))
    else:
        late_fee = ZERO
    taxable = energy_subtotal + fx + fuel + ipp + late_fee

    taxable_lines = [tier1, tier2, customer, fx, fuel, ipp, late_fee]
    gct = _on_each_line(taxable_lines, gct_rate)
    if kwh <= _decimal(config.GCT_RELIEF_LIMIT_KWH):
        rebate = _on_each_line(
            taxable_lines, _decimal(config.GCT_REBATE_RATE)
        )
        subsidy = _on_each_line(
            taxable_lines, _decimal(config.GCT_SUBSIDY_RATE)
        )
    else:
        rebate = ZERO
        subsidy = ZERO

    # The incentive is ignored on a late bill.
    if on_time and not late:
        incentive = _cents(_decimal(config.EARLY_INCENTIVE))
    else:
        incentive = ZERO

    # The late fee is already inside taxable.
    current_charges = (taxable + gct - rebate - subsidy
                       - incentive - deposit_interest)
    # Whole cents here too, so total_due is never a fraction of a cent.
    total_due = current_charges + _cents(_decimal(balance_brought_forward))

    # This period's charges only: the balance brought forward is not a
    # cost of this period's units. A rate, not an amount of money, so it
    # is not rounded: the other screens multiply it back up by kWh, and a
    # rounded rate would not add back up to current_charges.
    cost_per_kwh = current_charges / kwh if kwh > 0 else ZERO

    lines = {
        "tier1": tier1,
        "tier2": tier2,
        "customer": customer,
        "energy_subtotal": energy_subtotal,
        "fx": fx,
        "fuel": fuel,
        "ipp": ipp,
        "taxable": taxable,
        "gct": gct,
        "rebate": rebate,
        "subsidy": subsidy,
        "late_fee": late_fee,
        "incentive": incentive,
        "deposit_interest": deposit_interest,
        "current_charges": current_charges,
        "total_due": total_due,
        "cost_per_kwh": cost_per_kwh
    }
    # Floats again for the screens; the cents were fixed above.
    return {name: float(amount) for name, amount in lines.items()}
