"""Energy and cost calculations.

Pure Python. No Streamlit, no model calls, no file reads. Everything the
app reports as a number is calculated here, so it can be unit tested
against hand-worked examples (see tests/test_energy.py).
"""

DAYS_PER_MONTH = 30


DEFAULT_QUANTITY = 1


def parse_quantity(value):
    """Return the quantity as a whole number of at least 1.

    Raises ValueError for blanks, text, decimals, zero and negatives.
    """
    if value is None or isinstance(value, bool):
        raise ValueError("Quantity is required.")
    if isinstance(value, str) and not value.strip():
        raise ValueError("Quantity is required.")

    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("Quantity must be a whole number.")

    if number != number:                      # NaN: an emptied table cell
        raise ValueError("Quantity is required.")
    if number in (float("inf"), float("-inf")) or number != int(number):
        raise ValueError("Quantity must be a whole number, not a decimal.")
    if number < 1:
        raise ValueError("Quantity must be at least 1.")
    return int(number)


def quantity_of(appliance):
    """The appliance's quantity. Entries saved without one count as 1."""
    value = appliance.get("quantity")
    if value is None:
        return DEFAULT_QUANTITY
    return parse_quantity(value)


def validate_appliance(name, watts, hours_per_day, quantity):
    """Raise ValueError with a readable message if the input is unusable."""
    if not str(name).strip():
        raise ValueError("Appliance name is required.")

    try:
        watts = float(watts)
        hours_per_day = float(hours_per_day)
    except (TypeError, ValueError):
        raise ValueError("Watts and hours must be numbers.")
    quantity = parse_quantity(quantity)

    if watts <= 0:
        raise ValueError("Watts must be greater than zero.")
    if hours_per_day < 0 or hours_per_day > 24:
        raise ValueError("Hours per day must be between 0 and 24.")

    return {
        "name": str(name).strip(),
        "watts": watts,
        "hours_per_day": hours_per_day,
        "quantity": quantity
    }


def kwh_per_day(appliance):
    """watts x hours x quantity / 1000"""
    watts = float(appliance["watts"])
    hours = float(appliance["hours_per_day"])
    quantity = quantity_of(appliance)
    return watts * hours * quantity / 1000.0


def kwh_per_month(appliance):
    return kwh_per_day(appliance) * DAYS_PER_MONTH


def household_kwh_per_month(appliances):
    total = 0.0
    for appliance in appliances:
        total = total + kwh_per_month(appliance)
    return total


def cost_per_month(kwh, tariff_per_kwh):
    return kwh * tariff_per_kwh


def uses_bill(estimated_kwh, billed_kwh):
    """True when a bill's kWh can be shared among the appliances.

    There must be a bill with units on it (billed_kwh above 0), and the
    appliance list must add up to more than nothing, or there are no
    shares to give the bill out by.
    """
    return billed_kwh is not None and billed_kwh > 0 and estimated_kwh > 0


def bill_factor(estimated_kwh, billed_kwh=None):
    """What each appliance's estimate is multiplied by to add up to the bill.

    billed_kwh / estimated_kwh, or 1.0 (no change) when uses_bill() is
    False, for example when no bill is loaded (billed_kwh is None).
    """
    if not uses_bill(estimated_kwh, billed_kwh):
        return 1.0
    return billed_kwh / estimated_kwh


def household_kwh(appliances, billed_kwh=None):
    """The household's kWh for the month, as every screen shows it.

    The bill's units when a bill is loaded and can be shared out,
    otherwise the appliance list's estimate.
    """
    estimate = household_kwh_per_month(appliances)
    if uses_bill(estimate, billed_kwh):
        return float(billed_kwh)
    return estimate


def share_out(total, weights):
    """Split an amount of money into whole cents, one part per weight.

    Each part is in proportion to its weight and the parts add up to the
    total exactly, to the cent. Every part is first rounded down, and the
    cents left over go one each to the parts that lost the most by it.
    Rounding each part on its own could leave the sum a cent or two off
    the bill. All zeros when the weights add up to nothing.
    """
    weights = [float(weight) for weight in weights]
    whole = sum(weights)
    if whole <= 0:
        return [0.0 for _ in weights]
    cents = round(float(total) * 100)
    exact = [cents * weight / whole for weight in weights]
    parts = [int(amount // 1) for amount in exact]
    left_over = cents - sum(parts)
    by_loss = sorted(
        range(len(parts)), key=lambda i: exact[i] - parts[i], reverse=True
    )
    for position in by_loss[:left_over]:
        parts[position] += 1
    return [part / 100 for part in parts]


def breakdown(appliances, tariff_per_kwh=0.0, billed_kwh=None,
              total_cost=None):
    """One row per appliance, largest user first, with its share of the total.

    tariff_per_kwh is the household's average cost per kWh for the month
    (the bill divided by its kWh), which shares the bill out in
    proportion to each appliance's kWh. Leave it out when only kWh and
    shares are needed.

    billed_kwh is the units on an uploaded bill. When given, each
    appliance gets that many kWh times its share of the appliance list's
    estimate, so the rows add up to the bill. The shares do not change,
    and the unscaled figure stays in "estimated_kwh_per_month". Left out
    (None), the rows are the estimate, exactly as before.

    total_cost is the household's bill (its current charges). When given,
    it is shared out with share_out(), so the rows' costs are whole cents
    and add up to it exactly, and tariff_per_kwh is not used.
    """
    total = household_kwh_per_month(appliances)
    factor = bill_factor(total, billed_kwh)

    rows = []
    for appliance in appliances:
        estimated = kwh_per_month(appliance)
        monthly = estimated * factor
        if total > 0:
            share = estimated / total
        else:
            share = 0.0
        rows.append({
            "name": appliance["name"],
            "watts": float(appliance["watts"]),
            "hours_per_day": float(appliance["hours_per_day"]),
            "quantity": quantity_of(appliance),
            # Scaled by the same factor, so it stays kwh_per_month / 30.
            "kwh_per_day": kwh_per_day(appliance) * factor,
            "kwh_per_month": monthly,
            "estimated_kwh_per_month": estimated,
            "cost_per_month": cost_per_month(monthly, tariff_per_kwh),
            "share": share
        })

    if total_cost is not None:
        costs = share_out(
            total_cost, [row["estimated_kwh_per_month"] for row in rows]
        )
        for row, cost in zip(rows, costs):
            row["cost_per_month"] = cost

    rows.sort(key=lambda row: row["kwh_per_month"], reverse=True)
    return rows


def what_if(appliances, name, new_hours_per_day):
    """A copy of the appliance list with one appliance's hours changed."""
    changed = []
    for appliance in appliances:
        copy = dict(appliance)
        if copy["name"] == name:
            copy["hours_per_day"] = float(new_hours_per_day)
        changed.append(copy)
    return changed


def what_if_kwh(appliances, changed, billed_kwh=None):
    """The household's kWh after a what-if change.

    Without a bill, the changed list's estimate. With one, the billed kWh
    moved by the same proportion as the estimate moved:
    billed x (new estimate / old estimate).
    """
    old = household_kwh_per_month(appliances)
    new = household_kwh_per_month(changed)
    if not uses_bill(old, billed_kwh):
        return new
    return billed_kwh * new / old


def format_money(amount):
    return f"J${amount:,.2f}"


def format_kwh(amount):
    return f"{amount:,.1f} kWh"
