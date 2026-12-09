"""Settings for the SmartPower JA.

Every tunable number lives here so the group can change one file
instead of hunting through the screens.
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEMO_DIR = BASE_DIR / "data" / "demo"
MODELS_DIR = BASE_DIR / "models"

HOUSEHOLD_FILE = DEMO_DIR / "household.json"
TIPS_FILE = DEMO_DIR / "tips.json"
TEST_HOUSEHOLDS_FILE = DEMO_DIR / "test_households.json"
TEST_QUESTIONS_FILE = DEMO_DIR / "test_questions.json"
# A held-out stress test: off-topic questions that share a word with a tip,
# and on-topic questions worded differently from the tips. Never used to
# tune anything. See docs/evaluation.md.
TEST_QUESTIONS_TRICKY_FILE = DEMO_DIR / "test_questions_tricky.json"
# Model answers saved ahead of the demo, so it does not need Ollama running.
# Written by tests/save_demo_explanations.py, read by modules/saved.py.
SAVED_EXPLANATIONS_FILE = MODELS_DIR / "demo_explanations.json"

# --- Tariff -----------------------------------------------------------
# Every screen that shows a J$ figure uses the values below, through
# modules/tariff.py. Checked against the two documents on 2026-11-27:
#
# 1. JPS Rate Schedules 2023, Schedule I: Rate 10 - Residential Service.
#    Approved by the Office of Utilities Regulation, effective
#    2023 August 09 (PDF dated 2023-09-28). Gives the customer charge
#    (603.54) and the energy charge (8.31 for 0 - 100 kWh, 23.86 above).
# 2. JPS notice "Reduced GCT Rate on Energy Charges for Residential
#    Customers Now in Effect", 1 May 2025. Gives the 7% GCT, and the 3%
#    subsidy and 7% rebate for post-paid customers using 250 kWh or less.
#
# Neither document gives EARLY_INCENTIVE, LATE_FEE, or the amount the GCT,
# rebate and subsidy are worked out on (the notice says "energy charges").
#
# 3. The sample bill in JPS's "Understanding your bill" guide
#    (BILL_GUIDE_LINK below, read 2026-11-28). It prints "Late Payment Fee (T)" of 250.00
#    inside the taxable charges, and "GCT @7% on Taxable Charges" on
#    energy, customer charge, fuel, IPP, foreign exchange and the late
#    fee. Its rebate and subsidy are 7% and 3% of those charges without
#    the late fee. This is one illustrative bill, not a rate document.
#
# 4. Nine real bills from one customer (invoices of November 2025 to
#    October 2026, checked 2026-12-04). The four late ones work the rebate
#    and subsidy on the late fee as well, unlike the sample in 3, and
#    modules/tariff.py follows the real bills: all nine come out to the
#    cent (tests/test_tariff.py). With the sample's inputs the app is
#    therefore J$25.00 below the sample's printed total.
#
# 5. Office of Utilities Regulation consultation document
#    2018/WAS/005/Con.001, 23 March 2018 (OUR_EPI_LPF_LINK below, read
#    2026-12-05). It confirms EARLY_INCENTIVE and LATE_FEE: the JPS
#    programme for residential (Rate 10) customers gives "an incentive of
#    $250" for paying in full on or before the due date and "an
#    equivalent penalty" after it, approved by the OUR in 2013. The
#    sample bill in 3 is a late bill, so it shows no incentive; the real
#    bills in 4 that were paid on time print "Early Payment Incentive"
#    of 250.00.
#
# Still NOT confirmed by any published document: the rebate and subsidy
# being worked on the late fee (4 only), and the starting fuel, IPP and
# foreign exchange values below.
TARIFF_SOURCE = (
    "JPS Rate Schedules 2023, RT10 residential postpaid (energy tiers and "
    "customer charge); JPS notice on reduced GCT, 1 May 2025 (250 kWh "
    "relief limit). Fuel, IPP and foreign exchange rates come from the "
    "customer's own bill. Estimates are a guide, not a bill."
)
TARIFF_SOURCE_SHORT = (
    "Tariff: JPS Rate Schedules 2023 (RT10 residential). Estimate only."
)
TARIFF_DOCUMENTS = [
    {
        "title": "JPS Rate Schedules 2023",
        "publisher": "Jamaica Public Service Company Limited; approved "
                     "by the Office of Utilities Regulation",
        "date": "Effective 9 August 2023",
        "link": "https://www.jpsco.com/wp-content/uploads/2023/10/"
                "JPS-RATE-SCHEDULE-2023-O-Full-Page-25.6x35cm.pdf"
    },
    {
        "title": "Reduced GCT Rate on Energy Charges for Residential "
                 "Customers Now in Effect",
        "publisher": "Jamaica Public Service Company Limited",
        "date": "1 May 2025",
        "link": "https://www.jpsco.com/reduced-gct-rate-on-energy-"
                "charges-for-residential-customers-now-in-effect/"
    }
]

TIER1_LIMIT_KWH = 100          # size of the first, cheaper block of units
TIER1_RATE = 8.310             # J$ per kWh for the first 100 kWh
TIER2_RATE = 23.860            # J$ per kWh for every kWh above 100
CUSTOMER_CHARGE = 603.54       # J$ fixed monthly charge
GCT_RATE = 0.07                # General Consumption Tax
GCT_REBATE_RATE = 0.07         # rebate, only at or below the relief limit
GCT_SUBSIDY_RATE = 0.03        # subsidy, only at or below the relief limit
GCT_RELIEF_LIMIT_KWH = 250     # usage at or below this gets both
EARLY_INCENTIVE = 250.00       # J$ taken off when the bill is paid on time
LATE_FEE = 250.00              # J$ added when late; a taxable line

# Starting values for the inputs that change every bill. These are the
# maximum values supplied by the project team, not from the documents
# above. The user replaces them on the Inside your bill screen.
DEFAULT_FUEL_RATE = 33.008     # J$ per kWh
DEFAULT_IPP_RATE = 13.84       # J$ per kWh
# Units the Inside your bill screen starts with. Every other screen
# shares this kWh among the appliances until a bill is uploaded or a
# figure is typed in (screens/tariff.py, billed_kwh). 100 is the whole of
# the first, cheaper block (TIER1_LIMIT_KWH), so the starting bill has no
# tier2 charge. It was 101 until 2026-12-05, when the other screens
# priced the appliance list's own total instead.
DEFAULT_KWH = 100.0            # kWh
DEFAULT_FX_PERCENT = 1.63      # %

# The days_in_month input accepts this range, and a billing period read
# from an uploaded bill is ignored if it falls outside it.
BILLING_DAYS_MIN = 1
BILLING_DAYS_MAX = 62

# --- Bill upload ------------------------------------------------------
# Inside your bill can read its values from the user's own bill
# (modules/bill_reader.py). The label wording comes from the sample bill
# in JPS's "Understanding your bill" guide, read on 28 November 2026, and
# from real bills. The reader has been checked against five real bills
# from one customer (docs/data_notes.md, section 8); other layouts and
# scanned bills are untried.
BILL_GUIDE_LINK = (
    "https://www.jpsco.com/wp-content/uploads/2026/03/"
    "jps_understanding-your-bill-flipbook-version.pdf"
)
# The Office of Utilities Regulation document that gives the J$250 early
# payment incentive and late payment fee (item 5 in the tariff notes).
OUR_EPI_LPF_LINK = (
    "https://our.org.jm/wp-content/uploads/2021/04/"
    "consultation_document__opt-out_of_epi_lpf_for_vulnerable_"
    "utility_customers_public_version.pdf"
)
# A bill PDF is well under 1 MB. The limit stops a large file from being
# held in memory at all.
BILL_MAX_UPLOAD_MB = 5
# A bill is one or two pages. Reading stops after this many, so a long
# PDF cannot stall the app.
BILL_MAX_PAGES = 4
# Previous reading, current reading and units used are only accepted
# together when current - previous = used, give or take this much.
BILL_READING_TOLERANCE_KWH = 0.05
# The fictional bill used in the demo and in tests/test_bill_reader.py.
# Made by tests/make_sample_bill.py.
SAMPLE_BILL_FILE = DEMO_DIR / "sample_bill.pdf"
# The values read from the uploaded bill, kept so a browser refresh does
# not lose them (modules/bill_store.py). Only the values, never the file.
# "Remove this bill" deletes it. data/user/ is ignored by git.
SAVED_BILL_FILE = BASE_DIR / "data" / "user" / "last_bill.json"

# --- AI ---------------------------------------------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:3b"
OLLAMA_TIMEOUT = 60
# How many times the model is asked to word one answer. A second try is
# made only when the first fails a hard check (no citation, an invented
# tip ID or an unsupported number). See advise() in modules/advisor.py.
ANSWER_ATTEMPTS = 2

# The one-click questions on the Ask the advisor screen. The same list is
# the one tests/save_demo_explanations.py saves answers for.
EXAMPLE_QUESTIONS = [
    "How can I cut my air conditioner bill?",
    "What kind of light bulbs should I buy?",
    "Does the television use power when it is on standby?"
]

# Cosine-similarity score below which the advisor declines to answer.
# Tuned on data/demo/test_questions.json. See docs/evaluation.md.
DECLINE_THRESHOLD = 0.15

# The same score for the Inside your bill entries (modules/bill_lines.py),
# which the advisor searches in an index of their own. Lower than the
# tips' threshold because an entry is long (meaning, formula and worked
# figures), which dilutes a short question's score: "How is the total due
# worked out?" scored 0.149 on 2026-12-05. The gate on those entries is
# stricter than the tips' (BillIndex), and none of the 23 test questions
# or the 7 off-topic checks in tests/test_bill_lines.py matches at 0.10.
BILL_DECLINE_THRESHOLD = 0.10

# The topic gate (modules/retrieval.py). A tip only counts as a match if
# the words it shares with the question include an on-topic word. The
# on-topic words are the appliance keywords and category names in the
# tips library, plus this short fixed list of general electricity words.
# Written before the tricky test questions were scored; not changed since.
TOPIC_WORDS = [
    "electricity", "electric", "electrical", "power", "energy", "bill",
    "kwh", "kilowatt", "watt", "meter", "appliance", "jps", "current",
    "light bill", "electric bill", "power bill", "energy bill", "bill", "electricity bill", "utility bill", "utility company"
]

# Words that name the topic outright. A question that passed retrieval and
# contains one of these is answered without asking the model's yes/no
# topic check (modules/advisor.py): llama3.2:3b said "no" to "How do I
# reduce my JPS bill?" every time, even when the check explained what JPS
# is. Kept to words with one meaning here: "bill", "power", "current",
# "meter" and "energy" are left out because off-topic questions use them.
# Added 2026-11-29, after that tricky test question was seen to fail, so
# the question is no longer a held-out test of this rule.
CLEAR_TOPIC_WORDS = [
    "electricity", "electric", "electrical", "kwh", "kilowatt", "jps"
]

# The wording check (modules/advisor.py). A sentence of a model answer is
# flagged when fewer than this share of its content words appear in the
# tips it was given, the household context or the question. A flag only
# adds a caution under the answer; it does not withhold it.
# Chosen on 28 November 2026 from 42 real llama3.2:3b answers to the 7
# on-topic questions in test_questions.json (21 with the earlier prompt,
# 21 with the current one that insists on a citation). No
# sentence scored between 0.33 and 0.40, so 0.35 and 0.40 flag the same
# sentences; 0.35 keeps more room below an honest paraphrase that scored
# 0.40. Honest paraphrases also scored 0.45 to 0.57, so a higher cut-off
# would flag them. Written before the tricky questions were run.
WORDING_SUPPORT_CUTOFF = 0.35

# --- Baseline ---------------------------------------------------------
# The no-AI comparison: the three tips that are most often useful,
# shown to every household regardless of its appliances.
BASELINE_TIP_IDS = ["TIP-AC-01", "TIP-FRIDGE-01", "TIP-LIGHT-01"]

DATA_BANNER = "Research Prototype: Simulated Utility Data"
