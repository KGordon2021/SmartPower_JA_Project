"""The Inside your bill tables as entries the advisor can explain."""

import config
from modules import advisor, bill_lines, retrieval, tariff

# The bill invoiced 26-Nov-2025: 175.61 kWh, paid on time, J$428.20 credit.
VALUES = {
    "kwh": 175.61, "fuel_rate": 27.649, "ipp_rate": 9.28,
    "fx_percent": 3.336, "balance_brought_forward": -428.2,
    "deposit_interest": 0.0, "late": False, "on_time": True
}
BILL = tariff.calculate_bill(
    VALUES["kwh"], VALUES["fuel_rate"], VALUES["ipp_rate"],
    VALUES["fx_percent"], VALUES["balance_brought_forward"],
    VALUES["late"], VALUES["on_time"], VALUES["deposit_interest"]
)
ENTRIES = bill_lines.passages(VALUES, BILL)
INDEX = retrieval.BillIndex(ENTRIES)


def found(question):
    results = INDEX.search(question, config.BILL_DECLINE_THRESHOLD)
    return [entry["id"] for _, entry in results]


def by_id(entry_id):
    return next(entry for entry in ENTRIES if entry["id"] == entry_id)


def test_there_is_an_entry_for_every_line_and_every_fixed_value():
    lines = bill_lines.line_formulas()
    values = bill_lines.fixed_values()
    assert len(ENTRIES) == len(lines) + len(values) == 27
    assert len({entry["id"] for entry in ENTRIES}) == 27
    # Every line the calculator returns is explained, and nothing else.
    assert {name for name, _ in lines} == set(BILL)
    for entry in ENTRIES:
        assert bill_lines.is_bill_entry(entry)
        assert advisor.invented_ids(entry["id"], [(1.0, entry)]) == []


def test_an_entry_holds_the_formula_and_the_bills_own_figures():
    fuel = by_id("TIP-BILL-06")["text"]
    assert "Formula: fuel = kWh x fuel_rate" in fuel
    assert "175.61 kWh x 27.649, which gives J$4,855.44" in fuel
    total = by_id("TIP-BILL-16")["text"]
    assert "J$9,286.78 - a credit brought forward of J$428.20" in total
    assert "which gives J$8,858.58" in total
    assert "J$23.860 per kWh" in by_id("TIP-TARIFF-03")["text"]


def test_questions_about_a_bill_line_find_it():
    assert found("How is GCT calculated?")[0] == "TIP-BILL-10"
    assert found("What is the fuel charge on my bill?")[0] == "TIP-BILL-06"
    assert found("What is the IPP charge?")[0] == "TIP-BILL-07"
    assert found("What is the customer charge?")[0] == "TIP-BILL-03"
    assert found("Why did I get a late fee?")[0] == "TIP-BILL-08"
    assert found("How is the total due worked out?")[0] == "TIP-BILL-16"
    # Digits are not words to the search, so both tier rates come back
    # and the model is given both.
    assert {"TIP-TARIFF-02", "TIP-TARIFF-03"} <= set(
        found("What is the tier 2 rate?")
    )
    assert found("What is the GCT relief limit?")[0] == "TIP-TARIFF-08"


def test_everyday_words_alone_do_not_find_a_bill_line():
    for question in (
        "How much fuel does my car use?",
        "How much income tax do I have to pay this year?",
        "What is the exchange rate for US dollars today?",
        "How much interest does my bank deposit earn?",
        "Who is the current prime minister?",
        "How do I charge my phone faster?",
        "How do I pay my phone bill?",
    ):
        assert found(question) == [], question


def test_merge_keeps_the_best_of_both_indexes():
    tips = [(0.30, {"id": "TIP-AC-01"}), (0.20, {"id": "TIP-AC-02"})]
    bill = [(0.40, {"id": "TIP-BILL-10"}), (0.16, {"id": "TIP-TARIFF-05"})]
    merged = retrieval.merge(tips, bill, limit=3)
    assert [entry["id"] for _, entry in merged] == [
        "TIP-BILL-10", "TIP-AC-01", "TIP-AC-02"
    ]
    assert retrieval.merge(tips, []) == tips


def test_a_line_name_with_a_digit_is_not_a_figure():
    sources = by_id("TIP-BILL-04")["text"]
    answer = "energy_subtotal = tier1 + tier2 + customer [TIP-BILL-04]"
    assert advisor.unsupported_numbers(answer, sources) == []
    # A figure that is not in the entry is still caught.
    assert advisor.unsupported_numbers("It is J$999.99.", sources) == [
        "999.99"
    ]


def test_the_bill_rules_are_added_only_for_a_bill_entry():
    tip = {"id": "TIP-AC-01", "text": "Set the thermostat.", "source": "s",
           "category": "Cooling"}
    assert advisor.BILL_RULES not in advisor.build_prompt("q", [(0.5, tip)])
    with_bill = advisor.build_prompt("q", [(0.5, by_id("TIP-BILL-10"))])
    assert advisor.BILL_RULES in with_bill
    assert "word for word" in with_bill


def test_a_bill_question_is_not_sent_to_the_model_topic_check(monkeypatch):
    def no_topic_check(*args, **kwargs):
        raise AssertionError("the topic check must not be asked")

    monkeypatch.setattr(advisor, "is_on_topic", no_topic_check)
    monkeypatch.setattr(
        advisor, "explain",
        lambda *args, **kwargs: ("GCT is 7% of each line [TIP-BILL-10].", None)
    )
    result = advisor.advise(
        "How is the total due worked out?",
        [(0.4, by_id("TIP-BILL-10"))], "url", "model", 5
    )
    assert result["declined_by"] is None
    assert result["checks"]["withheld_because"] == []
