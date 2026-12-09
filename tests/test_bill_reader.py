"""Reading a bill. If these fail, an uploaded bill fills in wrong values.

Every bill here is FICTIONAL: the figures of the public sample bill in
JPS's "Understanding your bill" guide, under the name "Jane P. Doe
(fictional)". No real customer's bill has been tested.
"""

import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import bill_reader, tariff
from modules.bill_reader import BillReadError

# The sample bill, laid out as in the guide: labels and values on one line.
SAMPLE = """\
ACCOUNT#: 123456-555555      METER #: 2736878   Invoice Date 27-Aug-2025
CUSTOMER NAME: Jane P. Doe (fictional)   MULTIPLIER: 1      Invoice # 220411590
SERVICE ADDRESS: 319 Nansen DR, Greenwood   RATE: RT10
PLEASE PAY  TOTAL: $11,138.63  BY: 11-Sep-2025
METER READING INFORMATION
BILLING PERIOD (31 Days) | READING TYPE | DATE READ | PREVIOUS | CURRENT | ENERGY USED (kWh)
26-Jul-2025 - 26-Aug-2025 | Actual | 26-Aug-2025 | 5913.51 | 6118.55 | 205.04
CHARGES
LAST BILL | YOU PAID | BALANCE B/F | CURRENT CHARGES | TOTAL CHARGES | DEPOSIT
$12,292.99 | $12,295.00 | -$2.01 | $11,140.64 | $11,138.63 | $900.00
EXCHANGE RATE DETAILS  Base Exchange Rate 155.00  Billing Exchange Rate 161.25
HOW YOUR BILL IS CALCULATED                              TOTAL
BALANCE BROUGHT FORWARD                                  -$2.01
ENERGY
Energy 1st ($8.310 for up to 100 kWh)        $831.00
Energy Next ($23.860 for after 100 kWh)      $2,506.25
Customer Charge                              $603.54
Subtotal - ENERGY                                        $3,940.79
VARIABLE & MISC. CHARGES
Fuel Charge ($23.560 per kWh)                $4,830.74
IPP Variable Charge ($11.270 per kWh)        $2,310.80
FX Adjustment @ 3.225%                       $127.09
Late Payment Fee (T)                         $250.00
Subtotal - VARIABLE & MISC. CHARGES                      $7,518.63
TOTAL TAXABLE CHARGES                                    $11,459.42
GCT @7% on Taxable Charges                               $802.17
OTHER
GOJ Tax Rebate -7%                           -$784.67
GOJ Subsidy -3%                              -$336.28
Subtotal - OTHER                                         -$1,120.95
Total: $11,138.63
"""

EXPECTED = {
    "kwh": 205.04,
    "fuel_rate": 23.56,
    "ipp_rate": 11.27,
    "fx_percent": 3.225,
    "balance_brought_forward": -2.01,
    "days_in_month": 31,
    "late": True,
    "period_start": "2025-07-26",
    "period_end": "2025-08-26",
}

# Nothing on the bill that identifies the customer may come back.
PERSONAL = ["Jane", "Doe", "123456", "555555", "2736878", "Nansen",
            "Greenwood", "220411590"]

# The same bill as blocks, so it can be laid out the other ways PDF text
# extraction can produce: "pairs" is a header line of label-value pairs,
# "table" a row of labels over a row of values, "lines" one label and
# amount per line, and "text" a heading.
BLOCKS = [
    ("pairs", [("ACCOUNT#:", "123456-555555"), ("METER #:", "2736878"),
               ("Invoice Date", "27-Aug-2025")]),
    ("pairs", [("CUSTOMER NAME:", "Jane P. Doe (fictional)"),
               ("MULTIPLIER:", "1"), ("Invoice #", "220411590")]),
    ("pairs", [("SERVICE ADDRESS:", "319 Nansen DR, Greenwood"),
               ("RATE:", "RT10")]),
    ("pairs", [("PLEASE PAY TOTAL:", "$11,138.63"), ("BY:", "11-Sep-2025")]),
    ("text", "METER READING INFORMATION"),
    ("table", ["BILLING PERIOD (31 Days)", "READING TYPE", "DATE READ",
               "PREVIOUS", "CURRENT", "ENERGY USED (kWh)"],
              ["26-Jul-2025 - 26-Aug-2025", "Actual", "26-Aug-2025",
               "5913.51", "6118.55", "205.04"]),
    ("text", "CHARGES"),
    ("table", ["LAST BILL", "YOU PAID", "BALANCE B/F", "CURRENT CHARGES",
               "TOTAL CHARGES", "DEPOSIT"],
              ["$12,292.99", "$12,295.00", "-$2.01", "$11,140.64",
               "$11,138.63", "$900.00"]),
    ("table", ["EXCHANGE RATE DETAILS", "Base Exchange Rate",
               "Billing Exchange Rate"], ["155.00", "161.25"]),
    ("lines", [("HOW YOUR BILL IS CALCULATED", "TOTAL"),
               ("BALANCE BROUGHT FORWARD", "-$2.01")]),
    ("text", "ENERGY"),
    ("lines", [("Energy 1st ($8.310 for up to 100 kWh)", "$831.00"),
               ("Energy Next ($23.860 for after 100 kWh)", "$2,506.25"),
               ("Customer Charge", "$603.54"),
               ("Subtotal - ENERGY", "$3,940.79")]),
    ("text", "VARIABLE & MISC. CHARGES"),
    ("lines", [("Fuel Charge ($23.560 per kWh)", "$4,830.74"),
               ("IPP Variable Charge ($11.270 per kWh)", "$2,310.80"),
               ("FX Adjustment @ 3.225%", "$127.09"),
               ("Late Payment Fee (T)", "$250.00"),
               ("Subtotal - VARIABLE & MISC. CHARGES", "$7,518.63"),
               ("TOTAL TAXABLE CHARGES", "$11,459.42"),
               ("GCT @7% on Taxable Charges", "$802.17")]),
    ("text", "OTHER"),
    ("lines", [("GOJ Tax Rebate -7%", "-$784.67"),
               ("GOJ Subsidy -3%", "-$336.28"),
               ("Subtotal - OTHER", "-$1,120.95"),
               ("Total:", "$11,138.63")]),
]


def with_line(start, new_line, text=SAMPLE):
    """The bill with the line that starts with `start` replaced by
    new_line, or removed when new_line is None."""
    lines = []
    for line in text.splitlines():
        if not line.startswith(start):
            lines.append(line)
        elif new_line is not None:
            lines.append(new_line)
    return "\n".join(lines) + "\n"


def laid_out(cells_on_own_lines):
    """The bill with each block's labels on one line and values below it,
    or (cells_on_own_lines) with every label and value on its own line."""
    lines = []
    for kind, *content in BLOCKS:
        if kind == "text":
            lines.append(content[0])
        elif kind == "lines":
            for label, amount in content[0]:
                if cells_on_own_lines:
                    lines.extend([label, amount])
                else:
                    lines.append(f"{label}   {amount}")
        else:
            if kind == "pairs":
                labels = [label for label, _ in content[0]]
                values = [value for _, value in content[0]]
            else:
                labels, values = content
            if cells_on_own_lines:
                lines.extend(labels)
            else:
                lines.append("  ".join(labels))
            lines.extend(values)
    return "\n".join(lines) + "\n"


def text_pdf(lines, user_password=None):
    """A one-page PDF with a text layer, built with pypdf alone."""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Courier"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    shown = " ".join(
        "(" + line.replace("\\", "\\\\").replace("(", "\\(")
        .replace(")", "\\)") + ") Tj T*"
        for line in lines
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 7 Tf 9 TL 20 770 Td {shown} ET".encode("latin-1"))
    page.replace_contents(stream)
    if user_password is not None:
        # RC4 needs no extra package, unlike AES.
        writer.encrypt(user_password=user_password, owner_password="owner",
                       algorithm="RC4-128")
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_the_sample_bill_with_labels_and_values_on_one_line():
    assert bill_reader.read_bill(SAMPLE) == EXPECTED
    assert not bill_reader.fuel_and_ipp_combined(SAMPLE)


def test_labels_on_one_line_and_values_on_the_lines_below():
    assert bill_reader.read_bill(laid_out(False)) == EXPECTED


def test_every_cell_on_its_own_line():
    found = bill_reader.read_bill(laid_out(True))
    # The late fee's amount is now on the line after its label, and only
    # an amount on the same line counts, so late is left out.
    assert "late" not in found
    assert found == {k: v for k, v in EXPECTED.items() if k != "late"}


def test_the_figures_read_give_the_printed_bill_lines():
    found = bill_reader.read_bill(SAMPLE)
    bill = tariff.calculate_bill(
        found["kwh"], found["fuel_rate"], found["ipp_rate"],
        found["fx_percent"]
    )
    assert bill["tier1"] == 831.00
    assert bill["tier2"] == 2506.25
    assert bill["fuel"] == 4830.74
    assert bill["ipp"] == 2310.80
    assert bill["fx"] == 127.09


def test_missing_fields_are_left_out():
    text = SAMPLE
    for start in ("Fuel Charge", "FX Adjustment", "BALANCE BROUGHT",
                  "LAST BILL"):
        text = with_line(start, None, text)
    found = bill_reader.read_bill(text)
    for name in ("fuel_rate", "fx_percent", "balance_brought_forward"):
        assert name not in found
    assert found["kwh"] == 205.04
    assert found["ipp_rate"] == 11.27


def test_units_written_right_after_their_label():
    text = "ENERGY USED (kWh): 205.04\nCHARGES"
    assert bill_reader.read_bill(text) == {"kwh": 205.04}


def test_units_that_do_not_agree_with_the_readings_are_left_out():
    # 6118.55 - 5913.51 is 205.04, not 199.00: a misread, so no kWh.
    text = SAMPLE.replace("| 205.04", "| 199.00")
    assert "kwh" not in bill_reader.read_bill(text)


def test_one_combined_fuel_and_ipp_rate():
    text = with_line("IPP Variable Charge", None, with_line(
        "Fuel Charge", "Fuel & IPP Charge ($34.830 per kWh)    $7,141.54"
    ))
    found = bill_reader.read_bill(text)
    assert found["fuel_rate"] == 34.83
    assert found["ipp_rate"] == 0.0
    assert bill_reader.fuel_and_ipp_combined(text)
    # The bill comes to the same: 205.04 x 34.83 = 23.56 + 11.27 per kWh.
    combined = tariff.calculate_bill(205.04, 34.83, 0.0, 3.225)
    separate = tariff.calculate_bill(205.04, 23.56, 11.27, 3.225)
    assert combined["current_charges"] == pytest.approx(
        separate["current_charges"], abs=0.02
    )


def test_a_credit_and_an_amount_owed():
    assert bill_reader.read_bill(SAMPLE)["balance_brought_forward"] == -2.01
    owed = with_line("BALANCE BROUGHT", "BALANCE BROUGHT FORWARD    $150.00")
    assert bill_reader.read_bill(owed)["balance_brought_forward"] == 150.00
    # The amount on the line below a label with nothing after it.
    below = with_line("BALANCE BROUGHT", "BALANCE BROUGHT FORWARD\n-$2.01")
    assert bill_reader.read_bill(below)["balance_brought_forward"] == -2.01


def test_the_balance_from_the_charges_table_when_not_listed_below():
    text = with_line("BALANCE BROUGHT", None)
    assert bill_reader.read_bill(text)["balance_brought_forward"] == -2.01


def test_no_late_fee():
    found = bill_reader.read_bill(with_line("Late Payment Fee", None))
    assert "late" not in found and "on_time" not in found


def test_a_zero_fee_or_a_sentence_about_the_fee_is_not_late():
    zero = with_line("Late Payment Fee", "Late Payment Fee (T)    $0.00")
    assert "late" not in bill_reader.read_bill(zero)
    note = "A Late Payment Fee of $250.00 applies after the due date."
    assert bill_reader.read_bill(note) == {}


def test_an_early_payment_line_means_on_time_unless_late():
    early = "Early Payment Incentive          -$250.00"
    assert bill_reader.read_bill(early) == {"on_time": True}
    both = SAMPLE + early + "\n"
    found = bill_reader.read_bill(both)
    assert found["late"] is True and "on_time" not in found


@pytest.mark.parametrize("period", [
    "26-Jul-2025 - 26-Aug-2025",
    "26-Jul-2025 – 26-Aug-2025",          # an en dash
    "26-Jul-2025 to 26-Aug-2025",
    "26/07/2025 - 26/08/2025",
    "26-July-2025 -\n26-August-2025",          # split over two lines
])
def test_billing_period_formats(period):
    found = bill_reader.read_bill(f"Billing period {period}")
    assert found == {
        "period_start": "2025-07-26",
        "period_end": "2025-08-26",
        "days_in_month": 31,                    # end minus start
    }


@pytest.mark.parametrize("period", [
    "26-Aug-2025 - 26-Jul-2025",               # ends before it starts
    "26-Jul-2025 - 26-Jul-2025",               # 0 days
    "01-Jan-2025 - 01-Apr-2025",               # 90 days
    "31-Feb-2025 - 26-Mar-2025",               # no such day
])
def test_an_impossible_period_is_ignored(period):
    assert bill_reader.read_bill(period) == {}


def test_impossible_values_are_left_out():
    text = ("FX Adjustment @ 150%\n"
            "Fuel Charge (-$1.000 per kWh)\n"
            "BILLING PERIOD (90 Days)\n")
    assert bill_reader.read_bill(text) == {}
    assert bill_reader.read_bill("FX Adjustment @ -1.5%") == {
        "fx_percent": -1.5
    }
    assert bill_reader.read_bill("F/E Adjust @ 2.1%") == {"fx_percent": 2.1}


@pytest.mark.parametrize("text", [
    "", "Hello world 123 $5.00", "%PDF-1.7 garbage \x00\x01", "ENERGY USED"
])
def test_text_that_is_not_a_bill_gives_nothing(text):
    assert bill_reader.read_bill(text) == {}


def test_only_the_listed_values_come_back_and_nothing_personal():
    for text in (SAMPLE, laid_out(False), laid_out(True)):
        found = bill_reader.read_bill(text)
        assert set(found) <= set(bill_reader.READ_KEYS)
        for value in found.values():
            assert isinstance(value, (int, float, str))
            for personal in PERSONAL:
                assert personal not in str(value)


def test_a_text_file_is_read_as_utf8():
    data = SAMPLE.encode("utf-8")
    assert bill_reader.extract_text("my bill.TXT", data) == SAMPLE
    # A byte that is not UTF-8 is replaced, not an error.
    assert "�" in bill_reader.extract_text("bill.txt", b"kWh \xff 205")


@pytest.mark.parametrize("name", ["bill.docx", "bill.png", "bill", "pdf"])
def test_other_file_types_are_refused(name):
    with pytest.raises(BillReadError):
        bill_reader.extract_text(name, b"anything")


def test_a_pdf_round_trip():
    data = text_pdf(SAMPLE.splitlines())
    text = bill_reader.extract_text("bill.pdf", data)
    assert bill_reader.read_bill(text) == EXPECTED


def test_a_pdf_locked_only_against_editing_is_read():
    data = text_pdf(SAMPLE.splitlines(), user_password="")
    text = bill_reader.extract_text("bill.pdf", data)
    assert bill_reader.read_bill(text) == EXPECTED


def test_a_pdf_that_cannot_be_read_raises_a_plain_error():
    from pypdf import PdfWriter

    with pytest.raises(BillReadError, match="password"):
        bill_reader.extract_text(
            "bill.pdf", text_pdf(["kWh 205"], user_password="secret")
        )
    with pytest.raises(BillReadError, match="could not be read"):
        bill_reader.extract_text("bill.pdf", b"not a pdf at all")

    # A page with no text layer, as a scanned or photographed bill has.
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buffer = io.BytesIO()
    writer.write(buffer)
    with pytest.raises(BillReadError, match="Scanned or photographed"):
        bill_reader.extract_text("scan.pdf", buffer.getvalue())


def test_a_pdf_without_pypdf_installed_raises_a_plain_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "pypdf", None)     # import now fails
    with pytest.raises(BillReadError, match="pypdf"):
        bill_reader.extract_text("bill.pdf", b"%PDF-1.7")


def test_the_demo_sample_bill_reads_back():
    data = config.SAMPLE_BILL_FILE.read_bytes()
    text = bill_reader.extract_text(config.SAMPLE_BILL_FILE.name, data)
    assert "FICTIONAL SAMPLE BILL" in text
    found = bill_reader.read_bill(text)
    assert found == {
        "kwh": 232.68,
        "fuel_rate": 23.56,
        "ipp_rate": 11.27,
        "fx_percent": 3.225,
        "balance_brought_forward": 12.40,
        "days_in_month": 31,
        "period_start": "2026-09-26",
        "period_end": "2026-10-27",
    }
    # Its printed lines are modules/tariff.py's lines for those figures.
    bill = tariff.calculate_bill(
        found["kwh"], found["fuel_rate"], found["ipp_rate"],
        found["fx_percent"], found["balance_brought_forward"]
    )
    for line in ("tier1", "tier2", "fuel", "ipp", "fx", "gct", "total_due"):
        assert f"${bill[line]:,.2f}" in text


def test_interest_on_deposit_is_read_as_a_credit():
    # Wording from a bill checked on 30 November 2026; the amounts here
    # are made up. It is printed negative and kept as a positive credit.
    text = SAMPLE + "\nInterest on Deposit Applied -$45.10\n"
    assert bill_reader.read_bill(text)["deposit_interest"] == 45.10


def test_a_bill_without_interest_on_deposit_leaves_it_out():
    assert "deposit_interest" not in bill_reader.read_bill(SAMPLE)
