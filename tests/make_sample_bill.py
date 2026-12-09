"""Write data/demo/sample_bill.pdf, the fictional bill for the demo.

Only needed to make the file again: the app and the tests read the PDF
that is already in data/demo/, through pypdf. This script needs pymupdf
(pip install pymupdf), which the app itself does not use.

    python tests/make_sample_bill.py

The bill is FICTIONAL. It is laid out like a JPS residential bill: the
same sections, in the same order, with the label wording of the sample
bill in JPS's "Understanding your bill" guide (config.BILL_GUIDE_LINK).
It carries no JPS logo or name as the issuer, and a banner across the
top says it is a fictional sample. Every amount on it is worked out by
modules/tariff.py from the figures below, so the app's own calculation
gives the same lines. tests/test_bill_reader.py reads it back.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from modules import tariff  # noqa: E402

# The bill's own figures. The kWh is not the demo appliance list's 939.3.
PREVIOUS_READING = 6118.55
CURRENT_READING = 6351.23
KWH = 232.68                          # current - previous
FUEL_RATE = 23.560
IPP_RATE = 11.270
FX_PERCENT = 3.225
BALANCE_BROUGHT_FORWARD = 12.40       # owed from the last bill
LAST_BILL = 9512.40
YOU_PAID = 9500.00                    # last bill - you paid = balance b/f
DEPOSIT = 900.00

# The usage trend chart: made-up units for the twelve months before this
# bill. The last bar is this bill's own units.
TREND_MONTHS = ["OCT-25", "NOV-25", "DEC-25", "JAN-26", "FEB-26", "MAR-26",
                "APR-26", "MAY-26", "JUN-26", "JUL-26", "AUG-26", "SEP-26"]
TREND_KWH = [214, 205, 226, 198, 190, 207, 221, 236, 244, 251, 240, 229]

FONT = "helv"                         # Helvetica, built into every PDF reader
BOLD = "hebo"                         # Helvetica Bold
PAGE_WIDTH, PAGE_HEIGHT = 595, 842    # A4
LEFT, RIGHT = 36, 559

BLACK = (0, 0, 0)
WHITE = (1, 1, 1)
RED = (0.62, 0.10, 0.10)
BLUE = (0.68, 0.85, 0.94)             # the label tabs
YELLOW = (1.0, 0.90, 0.17)            # the figures to look at first
GREY = (0.83, 0.83, 0.83)             # the subtotal rows
RULE = (0.75, 0.75, 0.75)
DEEP_BLUE = (0.05, 0.42, 0.66)        # the total box
PIE = [(0.95, 0.76, 0.06), (0.25, 0.66, 0.96), BLACK, (0.6, 0.6, 0.6)]


def money(amount):
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def the_bill():
    """The lines of the bill, worked out by modules/tariff.py."""
    bill = tariff.calculate_bill(
        KWH, FUEL_RATE, IPP_RATE, FX_PERCENT, BALANCE_BROUGHT_FORWARD
    )
    assert round(CURRENT_READING - PREVIOUS_READING, 2) == KWH
    assert round(LAST_BILL - YOU_PAID, 2) == BALANCE_BROUGHT_FORWARD
    return bill


def calculation_rows(bill):
    """The "How your bill is calculated" table, top to bottom.

    Each row is (label, line amount, total, style). A line amount sits in
    the middle column and a total in the right one, as on a JPS bill.
    style is "head", "section", "subtotal", "strong" or "".
    """
    variable = bill["fuel"] + bill["ipp"] + bill["fx"]
    other = -(bill["rebate"] + bill["subsidy"])
    return [
        ("HOW YOUR BILL IS CALCULATED", "", "TOTAL", "head"),
        ("BALANCE BROUGHT FORWARD", "", money(BALANCE_BROUGHT_FORWARD),
         "strong"),
        ("ENERGY", "", "", "section"),
        (f"Energy 1st (${config.TIER1_RATE:.3f} for up to "
         f"{config.TIER1_LIMIT_KWH} kWh)", money(bill["tier1"]), "", ""),
        (f"Energy Next (${config.TIER2_RATE:.3f} for after "
         f"{config.TIER1_LIMIT_KWH} kWh)", money(bill["tier2"]), "", ""),
        ("Customer Charge", money(bill["customer"]), "", ""),
        ("Subtotal - ENERGY", "", money(bill["energy_subtotal"]),
         "subtotal"),
        ("VARIABLE & MISC. CHARGES", "", "", "section"),
        (f"Fuel Charge (${FUEL_RATE:.3f} per kWh)", money(bill["fuel"]),
         "", ""),
        (f"IPP Variable Charge (${IPP_RATE:.3f} per kWh)",
         money(bill["ipp"]), "", ""),
        (f"FX Adjustment @ {FX_PERCENT:.3f}%", money(bill["fx"]), "", ""),
        ("Subtotal - VARIABLE & MISC. CHARGES", "", money(variable),
         "subtotal"),
        ("TOTAL TAXABLE CHARGES", "", money(bill["taxable"]), "strong"),
        (f"GCT @{config.GCT_RATE:.0%} on Taxable Charges", "",
         money(bill["gct"]), "strong"),
        ("OTHER", "", "", "section"),
        (f"GOJ Tax Rebate -{config.GCT_REBATE_RATE:.0%}",
         money(-bill["rebate"]), "", ""),
        (f"GOJ Subsidy -{config.GCT_SUBSIDY_RATE:.0%}",
         money(-bill["subsidy"]), "", ""),
        ("Subtotal - OTHER", "", money(other), "subtotal"),
    ]


class Sheet:
    """The page, with the few drawing steps the bill needs.

    Text is written in reading order, a row at a time, label first and
    amount after it. pypdf gives text back in the order it was written,
    so the bill reader sees each label next to its own figure.
    """

    def __init__(self, page, pymupdf):
        self.page = page
        self.pymupdf = pymupdf

    def box(self, x0, y0, x1, y1, fill, radius=None, line=None):
        self.page.draw_rect(
            self.pymupdf.Rect(x0, y0, x1, y1), color=line, fill=fill,
            width=0.5, radius=radius
        )

    def rule(self, x0, y0, x1, y1, colour=RULE, dashes=None):
        self.page.draw_line((x0, y0), (x1, y1), color=colour, width=0.6,
                            dashes=dashes)

    def write(self, x, y, text, size=8, bold=False, colour=BLACK,
              align="left"):
        """Write text with its baseline at y. x is the left edge, the
        middle or the right edge, by align."""
        font = BOLD if bold else FONT
        width = self.pymupdf.get_text_length(text, fontname=font,
                                             fontsize=size)
        if align == "centre":
            x = x - width / 2
        elif align == "right":
            x = x - width
        self.page.insert_text((x, y), text, fontname=font, fontsize=size,
                              color=colour)

    def tabs(self, top, columns, values):
        """A row of rounded label tabs with one value under each.

        columns is a list of (label, left, right, fill, text colour).
        All the labels are written first, then all the values, so they
        read as a heading line and a line of figures.
        """
        for label, x0, x1, fill, colour in columns:
            self.box(x0, top, x1, top + 18, fill, radius=0.2)
        for label, x0, x1, fill, colour in columns:
            self.write((x0 + x1) / 2, top + 11.5, label, size=6.6, bold=True,
                       colour=colour, align="centre")
        for (label, x0, x1, fill, colour), value in zip(columns, values):
            self.write((x0 + x1) / 2, top + 32, value, size=9,
                       align="centre")


def draw_header(sheet, bill):
    sheet.box(LEFT, 24, RIGHT, 54, RED)
    sheet.write(PAGE_WIDTH / 2, 37, "FICTIONAL SAMPLE BILL - for the "
                "SmartPower JA demo, not a real JPS bill", size=9.5,
                bold=True, colour=WHITE, align="centre")
    sheet.write(PAGE_WIDTH / 2, 48, "Every name, number and amount below is "
                "made up.", size=7.5, colour=WHITE, align="centre")

    sheet.write(LEFT, 84, "ELECTRICITY BILL", size=17, bold=True,
                colour=DEEP_BLUE)
    sheet.write(LEFT, 95, "Sample for a research prototype. No utility "
                "issued this bill.", size=7)
    # One line at a time, left to right, so each line reads across.
    sheet.write(LEFT, 112, "ACCOUNT#: 000000-000000", size=8.5)
    sheet.write(292, 112, "METER #: 0000000", size=8.5)
    sheet.write(410, 112, "Invoice Date 28-Oct-2026", size=8.5, bold=True)
    sheet.write(LEFT, 124, "CUSTOMER NAME: Jane P. Doe (fictional)",
                size=8.5)
    sheet.write(292, 124, "MULTIPLIER: 1", size=8.5)
    sheet.write(410, 124, "Invoice # 000000000", size=8.5, bold=True)
    sheet.write(LEFT, 136, "SERVICE ADDRESS: 1 Sample Lane, Kingston "
                "(fictional)", size=8.5)
    sheet.write(292, 136, "RATE: RT10", size=8.5)

    sheet.box(392, 144, RIGHT, 176, YELLOW, radius=0.15)
    sheet.rule(470, 146, 470, 174, colour=BLACK)
    sheet.write(400, 164, "PLEASE PAY", size=10.5, bold=True)
    sheet.write(476, 158, f"TOTAL: {money(bill['total_due'])}", size=9,
                bold=True)
    sheet.write(476, 170, "BY: 12-Nov-2026", size=9, bold=True)


def draw_meter_and_charges(sheet, bill):
    sheet.write(LEFT, 196, "METER READING INFORMATION", size=9, bold=True)
    sheet.rule(180, 193, RIGHT, 193)
    sheet.tabs(203, [
        ("BILLING PERIOD (31 Days)", 36, 150, BLUE, BLACK),
        ("READING TYPE", 155, 232, BLUE, BLACK),
        ("DATE READ", 237, 314, BLUE, BLACK),
        ("PREVIOUS", 319, 392, BLUE, BLACK),
        ("CURRENT", 397, 470, BLUE, BLACK),
        ("ENERGY USED (kWh)", 475, RIGHT, YELLOW, BLACK),
    ], [
        "26-Sep-2026 - 27-Oct-2026", "Actual", "27-Oct-2026",
        f"{PREVIOUS_READING:.2f}", f"{CURRENT_READING:.2f}", f"{KWH:.2f}",
    ])

    sheet.write(LEFT, 262, "CHARGES", size=9, bold=True)
    sheet.rule(84, 259, RIGHT, 259)
    width = (RIGHT - LEFT - 5 * 5) / 6
    lefts = [LEFT + i * (width + 5) for i in range(6)]
    labels = ["LAST BILL", "YOU PAID", "BALANCE B/F", "CURRENT CHARGES",
              "TOTAL CHARGES", "DEPOSIT"]
    fills = [BLUE, BLUE, BLUE, YELLOW, BLUE, BLACK]
    sheet.tabs(269, [
        (label, x, x + width, fill, WHITE if fill == BLACK else BLACK)
        for label, x, fill in zip(labels, lefts, fills)
    ], [
        money(LAST_BILL), money(YOU_PAID), money(BALANCE_BROUGHT_FORWARD),
        money(bill["current_charges"]), money(bill["total_due"]),
        money(DEPOSIT),
    ])


def draw_calculation(sheet, bill):
    """The table on the right, and the total under it."""
    x0, x1 = 262, RIGHT
    middle, right = 488, x1 - 4          # right edges of the two columns
    top, height = 322, 15.5
    rows = calculation_rows(bill)
    for index, (label, amount, total, style) in enumerate(rows):
        y = top + index * height
        if style == "head":
            sheet.box(x0, y, x1, y + height, YELLOW)
        elif style == "subtotal":
            sheet.box(x0, y, x1, y + height, GREY)
        if style in ("head", "subtotal", "strong", "section"):
            sheet.rule(x0, y, x1, y)
    bottom = top + len(rows) * height
    sheet.box(x0, top, x1, bottom, None, line=RULE)
    sheet.rule(432, top + height, 432, bottom, dashes="[2 2] 0")
    sheet.rule(494, top + height, 494, bottom, dashes="[2 2] 0")

    for index, (label, amount, total, style) in enumerate(rows):
        y = top + index * height + 10.8
        bold = style in ("head", "section", "subtotal", "strong")
        sheet.write(x0 + 4, y, label, size=7.6, bold=bold)
        if amount:
            sheet.write(middle, y, amount, size=7.6, bold=True,
                        align="right")
        if total:
            sheet.write(right, y, total, size=7.6, bold=True, align="right")

    sheet.box(432, bottom + 14, x1, bottom + 38, DEEP_BLUE, radius=0.15)
    sheet.write((432 + x1) / 2, bottom + 30,
                f"Total: {money(bill['total_due'])}", size=11, bold=True,
                colour=WHITE, align="centre")


def draw_charts(sheet, bill):
    """The usage trend and the split of the charges, on the left.

    Written last, so their small labels come after every figure the bill
    reader looks for.
    """
    page = sheet.page
    sheet.write(143, 334, "USAGE TREND CHART", size=8.5, bold=True,
                align="centre")
    x0, x1, base, tall = 62, 248, 440, 90
    units = TREND_KWH + [KWH]
    scale = tall / 300.0                 # the axis runs from 0 to 300 kWh
    for mark in (0, 100, 200, 300):
        y = base - mark * scale
        sheet.rule(x0, y, x1, y)
    step = (x1 - x0) / len(units)
    for index, kwh in enumerate(units):
        left = x0 + index * step + 2
        fill = PIE[0] if index == len(units) - 1 else BLACK
        sheet.box(left, base - kwh * scale, left + step - 4, base, fill)
    sheet.box(36, base - tall, 48, base, BLACK)
    for mark in (0, 100, 200, 300):
        sheet.write(59, base - mark * scale + 2, str(mark), size=5.5,
                    align="right")
    for index, name in enumerate(TREND_MONTHS + ["CURRENT"]):
        middle = x0 + index * step + step / 2
        # Turned to read upwards, as the months are on a JPS bill.
        page.insert_text((middle + 2, base + 30), name, fontname=FONT,
                         fontsize=5.2, rotate=90)
    page.insert_text((45, base - 36), "kWh", fontname=BOLD, fontsize=6.5,
                     color=WHITE, rotate=90)

    # The split of this bill's charges: the utility's own part, IPP, fuel
    # and tax.
    parts = [
        ("Utility", bill["energy_subtotal"] + bill["fx"]),
        ("IPP", bill["ipp"]),
        ("FUEL", bill["fuel"]),
        ("Taxes - GCT", bill["gct"]),
    ]
    whole = sum(float(amount) for name, amount in parts)
    centre = sheet.pymupdf.Point(100, 548)
    point = sheet.pymupdf.Point(100, 548 - 44)
    for (name, amount), colour in zip(parts, PIE):
        angle = -360.0 * float(amount) / whole       # clockwise
        point = page.draw_sector(centre, point, angle, color=WHITE,
                                 fill=colour, width=1.2)
    sheet.box(36, 504, 48, 592, BLACK)
    # Whole percentages that add up to 100: round down, then give the
    # points left over to the parts with the largest remainders.
    exact = [100 * float(amount) / whole for name, amount in parts]
    shares = [int(value) for value in exact]
    by_remainder = sorted(range(len(exact)),
                          key=lambda i: exact[i] - shares[i], reverse=True)
    for i in by_remainder[:100 - sum(shares)]:
        shares[i] = shares[i] + 1
    for index, ((name, amount), colour) in enumerate(zip(parts, PIE)):
        y = 524 + index * 17
        sheet.box(160, y - 7, 168, y + 1, colour)
        sheet.write(174, y, f"{name} - {shares[index]}%", size=8)
    page.insert_text((45, 586), "Current Charges", fontname=BOLD,
                     fontsize=6.5, color=WHITE, rotate=90)


def main():
    import pymupdf

    bill = the_bill()
    document = pymupdf.open()
    page = document.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
    sheet = Sheet(page, pymupdf)
    draw_header(sheet, bill)
    draw_meter_and_charges(sheet, bill)
    draw_calculation(sheet, bill)
    draw_charts(sheet, bill)
    sheet.rule(LEFT, 790, RIGHT, 790)
    sheet.write(PAGE_WIDTH / 2, 802, "Amounts worked out by "
                "modules/tariff.py in the SmartPower JA research prototype.",
                size=7.5, align="centre")
    sheet.write(PAGE_WIDTH / 2, 812, "Not a real customer, account, meter "
                "or bill.", size=7.5, bold=True, align="centre")
    document.set_metadata({
        "title": "Fictional sample bill (SmartPower JA demo)",
        "subject": "Not a real JPS bill"
    })
    document.save(str(config.SAMPLE_BILL_FILE), garbage=4, deflate=True)
    document.close()
    print(f"Wrote {config.SAMPLE_BILL_FILE}")


if __name__ == "__main__":
    main()
