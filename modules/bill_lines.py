"""The Inside your bill tables, as text the advisor can explain.

Two tables live here, so the screen and the advisor say the same thing:

  line_formulas()  - "How each bill line is worked out": every line of
                     the bill and its formula.
  fixed_values()   - "Fixed tariff values": the values set in config.py.

passages() turns both into entries shaped like the tips in
data/demo/tips.json (id, text, category, source), so the advisor can
retrieve one, pass it to the model and check the answer against it in
exactly the same way as a tip. Each entry's text holds the formula and
the amounts from the household's own bill, so the model never has to
calculate: every figure it may state is already in the text, and the
number check in modules/advisor.py withholds an answer with any other.

Pure Python: no Streamlit and no file reads.
"""

import config
from modules import energy

CATEGORY = "Your bill"
SOURCE = (
    "The Inside your bill screen of this app (modules/tariff.py and "
    "config.py). " + config.TARIFF_SOURCE
)
LINE_ID = "TIP-BILL-{:02d}"
VALUE_ID = "TIP-TARIFF-{:02d}"


def is_bill_entry(tip):
    """True for an entry made here, False for a tip from the library."""
    return tip.get("category") == CATEGORY


def line_formulas():
    """[(line name, formula)] in the order the bill is worked out."""
    limit = config.TIER1_LIMIT_KWH
    relief = config.GCT_RELIEF_LIMIT_KWH
    gct = f"{config.GCT_RATE:.0%}"
    rebate = f"{config.GCT_REBATE_RATE:.0%}"
    subsidy = f"{config.GCT_SUBSIDY_RATE:.0%}"
    return [
        ("tier1", f"first {limit} kWh x {config.TIER1_RATE:.3f}"),
        ("tier2", f"kWh above {limit} x {config.TIER2_RATE:.3f}"),
        ("customer", f"{config.CUSTOMER_CHARGE:.2f}"),
        ("energy_subtotal", "tier1 + tier2 + customer"),
        ("fx", "energy_subtotal x fx_percent ÷ 100"),
        ("fuel", "kWh x fuel_rate"),
        ("ipp", "kWh x ipp_rate"),
        ("late_fee",
         f"{config.LATE_FEE:.2f}, only if late. A taxable line like the "
         "others"),
        ("taxable", "energy_subtotal + fx + fuel + ipp + late_fee"),
        ("gct", f"{gct} of each taxable line, each rounded to the cent, "
                "then added"),
        ("rebate", f"{rebate} of each taxable line, as for gct, only if "
                   f"kWh ≤ {relief}, otherwise 0"),
        ("subsidy", f"{subsidy} of each taxable line, as for gct, only if "
                    f"kWh ≤ {relief}, otherwise 0"),
        ("incentive",
         f"{config.EARLY_INCENTIVE:.0f}, only if on time and not late"),
        ("deposit_interest",
         "Interest on Deposit Applied, from the bill; 0 if it has none"),
        ("current_charges",
         "taxable + gct - rebate - subsidy - incentive "
         "- deposit_interest"),
        ("total_due", "current_charges + balance_brought_forward"),
        ("cost_per_kwh", "current_charges ÷ kWh, 0 if kWh is 0"),
    ]


def fixed_values():
    """[(variable, value as text, meaning)] for the Fixed tariff values."""
    limit = config.TIER1_LIMIT_KWH
    return [
        ("TIER1_LIMIT_KWH", f"{limit} kWh",
         "Size of the first, cheaper block of units"),
        ("TIER1_RATE", f"J${config.TIER1_RATE:.3f} per kWh",
         f"Energy rate for the first {limit} kWh"),
        ("TIER2_RATE", f"J${config.TIER2_RATE:.3f} per kWh",
         f"Energy rate for every kWh above {limit}"),
        ("CUSTOMER_CHARGE", energy.format_money(config.CUSTOMER_CHARGE),
         "Fixed monthly charge, whatever the usage"),
        ("GCT_RATE", f"{config.GCT_RATE:.0%}",
         "General Consumption Tax on the taxable amount"),
        ("GCT_REBATE_RATE", f"{config.GCT_REBATE_RATE:.0%}",
         "Rebate taken off, only at or below the relief limit"),
        ("GCT_SUBSIDY_RATE", f"{config.GCT_SUBSIDY_RATE:.0%}",
         "Subsidy taken off, only at or below the relief limit"),
        ("GCT_RELIEF_LIMIT_KWH", f"{config.GCT_RELIEF_LIMIT_KWH} kWh",
         "Usage at or below this gets the rebate and subsidy"),
        ("EARLY_INCENTIVE", energy.format_money(config.EARLY_INCENTIVE),
         "Taken off when the bill is paid on time"),
        ("LATE_FEE", energy.format_money(config.LATE_FEE),
         "Added when the bill is late. Taxed, rebated and subsidised "
         "like the other charges"),
    ]


# What each line is, in plain words, with the name JPS prints for it, and
# the words a question must share with it to count as a question about it
# (see BillIndex in modules/retrieval.py).
#   strong: one is enough. Words with one meaning here, such as "gct".
#   weak:   everyday words, such as "late" and "fee". Two of them, or one
#           together with an electricity word, are needed.
LINES = {
    "tier1": (
        'Energy 1st, the energy charge for the first block of units',
        "The first, cheaper block of units is charged at the lower energy "
        "rate.",
        ["tier"], ["first", "energy", "block"]),
    "tier2": (
        'Energy Next, the energy charge for units above the first block',
        "Every unit above the first block is charged at the higher energy "
        "rate.",
        ["tier"], ["next", "above", "energy", "block"]),
    "customer": (
        "Customer Charge",
        "A fixed monthly charge that is the same whatever the usage.",
        [], ["customer", "charge", "fixed", "monthly"]),
    "energy_subtotal": (
        "Subtotal - ENERGY",
        "The two energy charges and the customer charge added together.",
        ["subtotal"], ["energy"]),
    "fx": (
        "FX Adjustment, the foreign exchange adjustment",
        "A percentage of the energy subtotal, for the movement of the "
        "exchange rate. The percentage is printed on each bill.",
        ["fx"], ["foreign", "exchange", "adjustment"]),
    "fuel": (
        "Fuel Charge",
        "The cost of the fuel used to make the electricity, charged on "
        "every unit. The fuel rate is printed on each bill.",
        [], ["fuel", "charge", "rate"]),
    "ipp": (
        "IPP Variable Charge, the Independent Power Producer charge",
        "The cost of electricity bought from independent power producers, "
        "charged on every unit. The IPP rate is printed on each bill.",
        ["ipp"], ["independent", "producer", "variable", "charge"]),
    "late_fee": (
        "Late Payment Fee",
        "Added only when the last bill was paid late. It is a taxable "
        "line like the others.",
        [], ["late", "fee", "payment"]),
    "taxable": (
        "TOTAL TAXABLE CHARGES",
        "Every charge that General Consumption Tax is worked out on.",
        ["taxable"], ["charge"]),
    "gct": (
        "GCT, General Consumption Tax on the taxable charges",
        "The tax on the taxable charges. It is worked out on each taxable "
        "line, each rounded to the cent, and then added.",
        ["gct"], ["general", "consumption", "tax"]),
    "rebate": (
        "GOJ Tax Rebate",
        "A Government of Jamaica rebate that takes the tax back off, only "
        "for usage at or below the relief limit.",
        ["rebate", "goj"], ["tax", "relief", "government"]),
    "subsidy": (
        "GOJ Subsidy",
        "A Government of Jamaica subsidy taken off the bill, only for "
        "usage at or below the relief limit.",
        ["subsidy", "goj"], ["relief", "government"]),
    "incentive": (
        "Early Payment Incentive",
        "Taken off when the last bill was paid on time. It is not given "
        "on a late bill.",
        ["incentive"], ["early", "payment", "time"]),
    "deposit_interest": (
        "Interest on Deposit Applied",
        "Interest earned on the deposit held by JPS, taken off the bill "
        "when the bill shows it.",
        [], ["deposit"]),
    "current_charges": (
        "CURRENT CHARGES",
        "What this billing period cost, before any balance or credit "
        "from the last bill.",
        [], ["current", "charge", "period"]),
    "total_due": (
        "TOTAL, the amount to pay",
        "The current charges plus the balance brought forward from the "
        "last bill. A credit brought forward is a negative balance, so it "
        "lowers the amount to pay.",
        [], ["total", "due", "payable", "amount", "balance", "brought",
             "forward", "credit"]),
    "cost_per_kwh": (
        "Average cost per kWh",
        "The current charges divided by the units used: what one unit "
        "cost on average in this period.",
        [], ["average", "cost", "unit"]),
}

# The words for each fixed value. Its line's words would do, but a
# question about a rate or a limit should find the value first.
VALUES = {
    "TIER1_LIMIT_KWH": (["tier"], ["first", "block", "limit", "size"]),
    "TIER1_RATE": (["tier"], ["first", "energy", "rate"]),
    "TIER2_RATE": (["tier"], ["above", "next", "energy", "rate"]),
    "CUSTOMER_CHARGE": ([], ["customer", "charge", "fixed", "monthly"]),
    "GCT_RATE": (["gct"], ["general", "consumption", "tax", "rate"]),
    "GCT_REBATE_RATE": (["rebate"], ["tax", "rate", "relief"]),
    "GCT_SUBSIDY_RATE": (["subsidy"], ["rate", "relief"]),
    "GCT_RELIEF_LIMIT_KWH": (["relief"], ["limit", "rebate", "subsidy"]),
    "EARLY_INCENTIVE": (["incentive"], ["early", "payment", "time"]),
    "LATE_FEE": ([], ["late", "fee", "payment"]),
}


def _money(amount):
    return energy.format_money(amount)


def _worked(name, values, bill):
    """How the line came out on this bill, with the figures put in."""
    kwh = float(values["kwh"])
    limit = config.TIER1_LIMIT_KWH
    relief = config.GCT_RELIEF_LIMIT_KWH
    balance = bill["total_due"] - bill["current_charges"]
    within = (f"{kwh:,.2f} kWh is not more than {relief} kWh"
              if kwh <= relief else
              f"{kwh:,.2f} kWh is more than {relief} kWh, so it is 0")
    worked = {
        "tier1": f"{min(kwh, limit):,.2f} kWh x {config.TIER1_RATE:.3f}",
        "tier2": f"{max(kwh - limit, 0):,.2f} kWh x {config.TIER2_RATE:.3f}",
        "customer": "the fixed charge",
        "energy_subtotal": (
            f"{_money(bill['tier1'])} + {_money(bill['tier2'])} + "
            f"{_money(bill['customer'])}"),
        "fx": (f"{_money(bill['energy_subtotal'])} x "
               f"{float(values['fx_percent']):.3f} ÷ 100"),
        "fuel": f"{kwh:,.2f} kWh x {float(values['fuel_rate']):.3f}",
        "ipp": f"{kwh:,.2f} kWh x {float(values['ipp_rate']):.3f}",
        "late_fee": ("the bill is late" if values.get("late")
                     else "the bill is not late"),
        "taxable": (
            f"{_money(bill['energy_subtotal'])} + {_money(bill['fx'])} + "
            f"{_money(bill['fuel'])} + {_money(bill['ipp'])} + "
            f"{_money(bill['late_fee'])}"),
        "gct": (f"{config.GCT_RATE:.0%} of each line in the taxable "
                f"charges of {_money(bill['taxable'])}"),
        "rebate": within,
        "subsidy": within,
        "incentive": ("the bill is on time" if bill["incentive"]
                      else "the bill is late or not marked as on time"),
        "deposit_interest": "the amount entered from the bill",
        "current_charges": (
            f"{_money(bill['taxable'])} + {_money(bill['gct'])} - "
            f"{_money(bill['rebate'])} - {_money(bill['subsidy'])} - "
            f"{_money(bill['incentive'])} - "
            f"{_money(bill['deposit_interest'])}"),
        "total_due": (
            f"{_money(bill['current_charges'])} "
            + (f"- a credit brought forward of {_money(-balance)}"
               if balance < 0 else
               f"+ a balance brought forward of {_money(balance)}")),
        "cost_per_kwh": f"{_money(bill['current_charges'])} ÷ {kwh:,.2f} kWh",
    }
    return worked[name]


def passages(values, bill):
    """Every bill line and fixed value as an entry the advisor can cite.

    values is the Inside your bill inputs (kwh, fuel_rate, ipp_rate,
    fx_percent, late, ...) and bill is tariff.calculate_bill() for them.
    """
    entries = []
    for number, (name, formula) in enumerate(line_formulas(), start=1):
        title, meaning, strong, weak = LINES[name]
        amount = _money(bill[name])
        if name == "cost_per_kwh":
            amount += " per kWh"
        entries.append({
            "id": LINE_ID.format(number),
            "category": CATEGORY,
            "text": (
                f"{title}: the {name} line on Inside your bill. {meaning} "
                f"Formula: {name} = {formula}. On this bill: "
                f"{_worked(name, values, bill)}, which gives {amount}."
            ),
            "strong_words": strong,
            "weak_words": weak,
            "source": SOURCE
        })
    for number, (name, value, meaning) in enumerate(fixed_values(), start=1):
        strong, weak = VALUES[name]
        entries.append({
            "id": VALUE_ID.format(number),
            "category": CATEGORY,
            "text": (
                f"{name}, a fixed tariff value on Inside your bill: "
                f"{value}. {meaning}. It is set in the app and is the same "
                f"on every bill."
            ),
            "strong_words": strong,
            "weak_words": weak,
            "source": SOURCE
        })
    return entries
