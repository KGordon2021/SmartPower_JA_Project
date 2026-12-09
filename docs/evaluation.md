# Evaluation of SmartPower JA

## Summary

This report sets out how well SmartPower JA works, what was measured, what the numbers mean and what was not measured. All figures were measured on 5 December 2026. The tip-matching and retrieval figures are produced by `tests/run_evaluation.py`, which writes them to `docs/evaluation_results.md`; that file is never edited by hand. The figures on the model's answers come from `tests/check_citations.py`. Both scripts should be re-run after any change to the tips, the rules, the thresholds or the prompts.

In short, matching tips to a household's own appliances beats generic advice (0.63 against 0.50), retrieval finds the right tip and declines off-topic questions in almost every test case, and the model's answers produced no invented citations in the recorded run. The checks do, however, let through answers whose meaning is wrong, and section 4 is candid about that and the other limits.

## 1. What is measured, and against what

The project brief requires a comparison against a simple baseline. The AI makes three measurable claims, so there are three evaluations. A fourth part covers the bill calculation and the questions about bill lines.

### 1.1 Claim 1: matching tips to a household beats generic advice

The method under test is a rules engine. A tip fires when the appliance it names is a large enough share of the household's total use. The baseline shows the same three tips to every household, whatever appliances it has. The test set is 10 fictional households in `data/demo/test_households.json`. They are held out, meaning they were never used to tune the rules or the thresholds. For each household, the tips a sensible advisor would give were **written by hand before the rules were run**, and these form the ground truth. The metric is precision and recall over the 3 tips shown.

The baseline is deliberately a **strong** one. It consists of the three most broadly useful tips in the library (TIP-AC-01, TIP-FRIDGE-01 and TIP-LIGHT-01), which is what a printed leaflet would offer. Beating a weak baseline would prove nothing. Writing the ground truth by hand also matters: if the expected tips had been produced by running the rules engine, the score would be 1.00 by construction and would measure nothing.

### 1.2 Claim 2: retrieval finds the right tip and declines when it should

The advisor searches the tips with TF-IDF and applies a cosine-similarity cut-off (`DECLINE_THRESHOLD`, 0.15). A match must then pass a **topic gate**: it only counts if the words it shares with the question include at least one on-topic word. The on-topic words are every word in the library's appliance keywords, its category names (except "General") and a short fixed list in `config.TOPIC_WORDS`. A match that rests only on a word such as "year", "day" or "hours" is rejected.

The main test set is 10 questions in `data/demo/test_questions.json`: 7 on-topic questions with a known correct tip, and 3 off-topic questions that **must** be declined. The 3 off-topic questions (such as "how much income tax do I pay") share no word with any tip, so they are an easy test. The harder test is a held-out set, `data/demo/test_questions_tricky.json`. It contains 8 off-topic questions that share a word with a tip ("open", "sun", "annual maintenance") and 5 on-topic questions worded differently from the tips ("light bill", "JPS bill"). These tricky questions were written after the topic gate, its word list, the threshold and the prompts were fixed, and were never used to tune them.

Four measures are reported: the correct tip ranked first, the correct tip in the top three, off-topic questions declined, and on-topic tricky questions answered.

### 1.3 Claim 3: the model's answers are checked before they are shown

The prompt tells the local model (`llama3.2:3b`) to use only the sources it is given, to cite them and to invent no numbers. Nothing forces it to obey, so `advisor.check_answer()` tests every answer and the screen acts on the result, as shown below.

| Check | Fails when | What the screen does |
|---|---|---|
| Citation required | The answer cites none of the retrieved IDs | Withholds the wording and shows the sources as written |
| Invented IDs | The answer names an ID that was not retrieved | Withholds the wording |
| Unsupported numbers | A number in the answer is not in the sources' text, the household context or the question. ID digits and list markers are ignored; J\$ amounts, commas, decimals, percentages and ranges are read | Withholds the wording |
| Wording support | In a sentence, fewer than 35% (`WORDING_SUPPORT_CUTOFF`) of the content words are in the sources, the household context or the question | Shows the answer with a caution to rely on the sources |
| Model topic check | Before any answer is worded, the model is asked one yes/no question: is this about electricity at home, the bill or a household appliance? | A "no" gives the same decline as retrieval. A failed call or an unclear reply does not block, and the retrieval result stands |

If an answer fails a hard check, the model is asked once more (`ANSWER_ATTEMPTS`), and the second answer is used only if it passes. A question that has passed retrieval and contains "electricity", "kWh", "JPS" or a similar word skips the model's topic check (`config.CLEAR_TOPIC_WORDS`).

`tests/check_citations.py` puts every question in both question files to the advisor through `advisor.advise()`, the same code the screen calls, with the demo household's three largest uses as context. **The targets are zero invented IDs, and no answer shown without a citation or with an unsupported number.** The script must be run on the machine where Ollama is running, and it does not cover the bill questions. The wording check is lexical and deliberately loose: it cannot tell a faithful paraphrase from a plausible addition.

![Ask the advisor answering a saving question with the tips it used and their sources](images/06_advisor_tips_live_model.png)

*Figure 1. Ask the advisor, "How can I cut my air conditioner bill?", with the live model. The picture was taken on 5 December, before the Island Daylight redesign changed the look. The answer cites TIP-AC-01, TIP-AC-04 and TIP-AC-02, and the three tips and their sources are shown beneath it.*

### 1.4 The bill calculation and the bill-line questions

The advisor can also explain every line and formula on the Inside your bill screen and every fixed tariff value. These are 27 entries built by `modules/bill_lines.py` (17 bill lines and 10 fixed values). They are searched in a separate index, so no score in the tips library changes. The model does no arithmetic: every figure it may state is already in the entry, and the number check withholds any answer that contains another figure.

## 2. Results

### 2.1 Tip matching on the 10 held-out households

| Method | Precision | Recall |
|---|---|---|
| Baseline: same three tips for everyone | 0.50 | 0.50 |
| Rules engine: matched to the household | **0.63** | **0.63** |

The rules engine beats the baseline by 13 percentage points. Put plainly, showing every household the same three tips gets half of them right, while matching tips to the household's own biggest appliances gets about two thirds right. Precision and recall are equal because both methods always show exactly 3 tips and the ground truth always lists exactly 3. The household-by-household results are in section 1 of `docs/evaluation_results.md`.

### 2.2 Retrieval on the main test questions

| Measure (32 tips in the library) | Result |
|---|---|
| Correct tip ranked first | 6 of 7 |
| Correct tip in the top three | 7 of 7 |
| Off-topic questions declined | 3 of 3 |

The one question where the expected tip was not ranked first was "My refrigerator seems to run all the time, what can I do?". TIP-FRIDGE-02 came first, and the expected TIP-FRIDGE-01 was in the top three.

### 2.3 Tricky questions, retrieval alone

| Rule | Off-topic declined | On-topic answered |
|---|---|---|
| Threshold only | 0 of 8 | 4 of 5 |
| Threshold plus topic gate (the app) | **6 of 8** | **4 of 5** |

With the threshold alone, all 8 off-topic questions were answered, each on a shared word. The topic gate stopped 6 of them. It let through "How do I wash my car?" (on "wash", from the keyword "washing machine") and "What should I cook for dinner on Sunday?" (on "cook", from the category "Cooking"). The on-topic question that went unanswered, "Does leaving my phone charger plugged in waste current?", is declined by retrieval. Question-by-question results are in section 3 of `docs/evaluation_results.md`.

### 2.4 The model's answers

These results come from one run of `tests/check_citations.py` with `llama3.2:3b`.

| Outcome | Main questions | Tricky questions |
|---|---|---|
| Answered and shown | 7 | 4 |
| Declined by retrieval | 3 | 7 |
| Declined by the model's topic check | 0 | 2 |
| Answers withheld | 0 | 0 |
| Answers with no citation | 0 | 0 |
| **Invented IDs** | **0** | **0** |
| Answers with unsupported numbers | 0 | 0 |
| Answers with weak sentences | 0 | 0 |
| Off-topic questions declined, end to end | 3 of 3 | 8 of 8 |
| On-topic questions with an answer shown | 7 of 7 | 4 of 5 |

The two tricky off-topic questions that the gate let through ("How do I wash my car?" and "What should I cook for dinner on Sunday?") were both declined by the model's topic check. Because this is a single run, the zeros are not a rate; the model words its answers differently from run to run.

### 2.5 What the checks did not catch

The script reported no flags, but reading the saved answers by hand shows that this is not the same as every answer being right. Three answers were wrong in meaning and still passed.

For "Is it cheaper to use a fan than the AC?", the model answered "Using a fan is not a significant cost-effective alternative to an AC". TIP-FAN-01 says the opposite: a fan uses a small fraction of the power of a cooling unit. The answer did not cite TIP-FAN-01, and it was shown with no caution. For "How should I wash clothes to save electricity?", the advice to "run only full loads in the washing machine" was placed next to TIP-AC-03, a thermostat tip, when it belongs to TIP-WASH-01; because the ID had been retrieved, the check passed it. Finally, "Is a solar water heater worth it?" was answered with the electric water heater tips and never mentioned solar, although TIP-WH-02 is the solar tip.

The checks read words, numbers and IDs, not meaning. A sentence that reverses a tip, or credits it to the wrong ID, passes.

### 2.6 Bill-line questions

This was an informal test: 10 questions put to the advisor in the starting state (100 kWh, no bill loaded), with `llama3.2:3b`, in a single run. It was not a saved script and cannot be repeated from the project.

| Result | Count |
|---|---|
| Answered and shown | 9 |
| Withheld by the checks | 0 |
| Declined by retrieval | 1 |

The declined question was "How is the total due worked out?", which scored 0.149 against the threshold of 0.15 then in use. The bill threshold was later lowered to 0.10 (`config.BILL_DECLINE_THRESHOLD`), and the question now matches.

The 9 answers shown were read by hand. **Seven were sound, and two passed every check with wrong wording.** One described the current-charges formula as "start with the total from the previous bill, subtract the rebate, add any incentives"; the other said the subsidy was worked on lines "including GCT". An earlier informal run of 8 questions on the figures of a real bill gave 5 sound answers, 1 correctly withheld for having no citation, and 2 with wrong wording (one called the 250 kWh relief limit "J\$250 per kWh").

This is the honest limit of the small model, and it is why the screen says under every bill answer: "The wording above is the local model's. The formula and figures in the boxes below are the app's own, as on Inside your bill: if the two differ, the boxes are right."

![Ask the advisor explaining the fuel charge with the bill lines it used](images/07_advisor_bill_line_live_model.png)

*Figure 2. Ask the advisor, "Explain the fuel charge on my bill and its formula", with the fictional sample bill loaded and the live model. The picture was taken on 5 December, before the Island Daylight redesign. The answer cites TIP-BILL-06 (232.68 kWh x 23.560 gives J\$5,481.94), and the boxes below the wording show the app's own figures.*

### 2.7 The bill calculation against real bills

`modules/tariff.py` was checked against **five real JPS bills from one customer**, uploaded as PDFs in a live browser on 4 December 2026 (invoices of 26 November 2025, 31 December 2025, 24 February 2026, 26 March 2026 and 26 April 2026). On all five, the app's current charges and total due equal the printed figures to the cent. Between them the five cover a bill paid on time (with the early payment incentive), one neither late nor on time, a late bill (with a late fee and an unpaid balance carried forward), interest on deposit, and a credit brought forward. The five bills were also fed through the upload handler in every possible order (600 uploads) with no mismatches. In addition, `config.py` records that nine real bills from the same customer, from November 2025 to October 2026, match to the cent in `tests/test_tariff.py`.

No customer name, account number or bill image is kept in the project, and none of the five PDFs is saved in it.

The check found one bug, fixed on 4 December. A bill with neither a late-fee line nor an early-payment line used to leave the late and on-time switches as the previous bill had set them. Reading a bill now sets both switches from that bill.

![Inside your bill with the sample bill loaded, the bill lines table and the fixed tariff values open](images/03_inside_your_bill.png)

*Figure 3. Inside your bill with the fictional `data/demo/sample_bill.pdf` loaded (232.68 kWh, 26 September to 27 October 2026). No real bill appears in any screenshot.*

### 2.8 Software checks

| Check | Result |
|---|---|
| `python -m pytest -q` | **156 of 156 pass** |
| `python tests/check_fresh_clone.py` | All five screens open with 0 errors and the saved answer is shown: **PASS** |

By file, the 156 tests are: test_advisor_checks 28, test_bill_lines 8, test_bill_reader 40, test_bill_store 6, test_energy 20, test_retrieval 3, test_saved_explanations 11, test_tariff 35 and test_tips 5.

### 2.9 Behaviour with the model unreachable

On 5 December the real app was started headlessly with the model address pointed at a closed port. The top bar showed "Local model off". (Before the Island Daylight redesign, the sidebar said "Local model off. The app runs in retrieval-only mode.") The three example questions showed their saved answers at once. A bill question, or any other tips question, showed "The local model is not available. Showing the retrieved tips instead." after about 4 to 8 seconds, together with the relevant entries or tips. An off-topic question was declined. When a model that was running at start-up was then stopped, the app gave the saved answer after the failed attempt and switched the status to off. Bill questions have no saved answers, so with the model off they show the entries without wording.

## 3. What the numbers expose

The clearest weakness is that **the rules engine stacks tips on one appliance**. In `docs/evaluation_results.md`, the engine spent two of its three slots on the same appliance in all 10 households. In H4, H8 and H10, the second air conditioner tip (TIP-AC-02) took a slot that the hand-written answer gave to a different appliance.

The most promising improvement, which has not been tried, is to show one tip per appliance across the top three appliances, instead of the three highest-scoring tips overall. If it is tried, both sets of numbers should be reported, including if it does not help.

## 4. Limitations

### 4.1 The model's answers

The checks catch wrong figures, not wrong words. The model answers above include a reversed tip (the fan), a wrong citation (full loads under TIP-AC-03) and an answer that skips the question (solar), and none was flagged. The bill-line questions were an informal one-off run of 10 questions, read by hand, in which 2 of the 9 answers shown had wrong wording that passed every check.

Everything about the model's answers comes from one model, `llama3.2:3b`, and a single run of `tests/check_citations.py`. The counts will move by one or two on a repeat, and the zeros are not a rate. A model that is unreachable, or that stops, has been tested; a model that hangs has not, and it would make the app wait out the 60-second `OLLAMA_TIMEOUT`.

### 4.2 Bills

The bill reader needs the text layer of a PDF, so photographed and scanned bills cannot be read. Other bill layouts, and a combined "Fuel & IPP" line on a real bill, were not tried. The five real bills come from one customer: they cover several billing situations, but not other customers, tariffs or layouts.

### 4.3 Search and declining

The search ignores digits, so "tier 2 rate" returns both tier rates, and a question made only of everyday words ("What is the late fee on my credit card?") still matches the late-fee line. The decline rule is word-based: any question that shares a library word passes the topic gate, as 2 of the 8 tricky off-topic questions did ("wash" and "cook"). The model's topic check caught both in the 5 December run, but with the model off the gate is all there is, so "How do I wash my car?" gets the washing machine tip. Retrieval also declines "Does leaving my phone charger plugged in waste current?", because it does not join "charger" to "chargers".

### 4.4 Test data and ground truth

The 10 households are fictional and were written by this group. The score shows that the matching logic works on cases we designed, not how it would do on real households, which would need real appliance surveys. The ground truth is our own judgement rather than a verified standard, and another advisor might reasonably choose different tips. The 13 tricky questions were also written by the group; they show the kind of question that gets through, not a rate to quote for real users.

The score also depends on the shape of the library. Only 15 of the 32 tips can fire on a rule; the other 17 are library-only or general. A trial that made more tips matchable scored below the baseline (see `docs/data_notes.md`, section 6a), so the 0.63 is an optimistic figure that holds for a library with one or two matchable tips per appliance.

### 4.5 Real-world savings

Nothing here measures whether following a tip saves money. That would need before-and-after meter readings from real homes, which is outside the scope of a prototype, and this should be said plainly at the symposium.
