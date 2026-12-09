# SmartPower JA

*Household Energy Advisor*

**Project F · Smart Caribbean Utilities · Amber National AI Lab, End-of-Year Project 2026**

Shows a household where its electricity goes, what it costs, and how to cut it.

> **Research Prototype: Simulated Utility Data.** Every household in this project is
> fictional. The tariff is from the JPS Rate Schedules 2023 (RT10 residential) and the JPS
> notice on reduced GCT of 1 May 2025: see `docs/data_notes.md`. The figures are estimates
> to compare appliances against each other, not bills.

---

## Screens

The app has five screens, chosen from the menu in the top bar. Pictures 1 to 7 and 9 are of the
running app, in its Island Daylight look (see [Look and feel](#look-and-feel)), taken on 9 December
with the local model off. The bill in pictures 2, 3, 4, 5 and 7 is the fictional
`data/demo/sample_bill.pdf`.

![Dashboard at the starting state: 100 kWh, no bill loaded](docs/images/01_dashboard.png)

1. Dashboard at the starting state (100 kWh, no bill): the estimated cost on the teal sun card, the chart, the top saving tip, the what-if and a table of every appliance's share.

![Appliances screen](docs/images/02_appliances.png)

2. Appliances: add or remove appliances (name, watts, hours per day, quantity); the quantity is changed on the Dashboard. The mango notice says where the units come from. The sample bill is loaded.

![Inside your bill with the sample bill loaded](docs/images/03_inside_your_bill.png)

3. Inside your bill after adding the fictional sample bill with "Add your bill": the teal card says what was read, then the bill-line table and the fixed tariff values (open).

![Dashboard with the sample bill loaded](docs/images/04_dashboard_with_bill.png)

4. Dashboard with the sample bill loaded: the bill's units are shared among the appliances.

![Saving tips](docs/images/05_saving_tips.png)

5. Saving tips matched to the household's biggest uses, each with the reason it was chosen.

![Ask the advisor answering a tips question](docs/images/06_advisor_tips.png)

6. Ask the advisor answering "How can I cut my air conditioner bill?" with no bill loaded. The model was off, so the app shows its saved answer (worded by the local model on 5 December and checked against the tips), with the tips used and their sources underneath.

![Ask the advisor explaining a bill line](docs/images/07_advisor_bill_line.png)

7. Ask the advisor explaining the fuel charge on the sample bill in retrieval-only mode: the bill-line cards give the formula and figures from Inside your bill.

![The fictional sample bill](docs/images/08_sample_bill.png)

8. The fictional sample bill itself, `data/demo/sample_bill.pdf`. It is laid out like a JPS residential bill, with a banner saying it is a fictional sample and no JPS logo.

![The floating chat window open](docs/images/09_chat_window.png)

9. The floating chat window, opened from the "Ask the advisor" button in the lower right of every screen. It shares its conversation with the Ask the advisor screen.

## What it does

1. **Appliances.** You enter appliances: name, watts, hours per day, quantity. Python
   calculates kWh per day and per month for each one.
2. **Inside your bill.** The household's kWh for the month sets the size of the bill on every
   screen. It starts at 100 kWh. You can type it in, or upload a PDF or text copy of a bill to
   fill it in with the bill's other values. The screen shows every bill line and its formula.
3. **Dashboard.** Shows the amount to pay and the current charges, charts which appliances use
   the most, and shows each appliance's share of the bill. The appliance list only decides
   each appliance's share. A "what if" slider changes the hours on one appliance and shows the
   change in the bill.
4. **Saving tips.** Tips are matched to the household's own biggest uses by explainable rules.
5. **Ask the advisor.** Answers typed questions from the 32 saving tips and from the Inside
   your bill tables (TF-IDF retrieval). A local Ollama model words the answer and the sources
   are shown underneath. It declines questions that are not about electricity. It checks every
   model answer before showing it: an answer that cites no source, names one that does not
   exist, or gives a number that is not in the sources is withheld, and the sources are shown
   as written. A bill answer can explain any bill line, its formula and any fixed tariff value.

The AI does not do arithmetic. Kilowatt-hours and shares come from `modules/energy.py`, and
every J$ figure from `modules/tariff.py`. The model only words figures that are already in the
sources it is given.

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
streamlit run app.py          # run from inside this folder; opens on port 8501
```

A running server does not pick up code changes: stop it and start it again.

### Optional: the local model

The app runs without it, in retrieval-only mode. To turn on the generated wording:

```bash
ollama pull llama3.2:3b     # check the exact name with `ollama list`
ollama serve                # API on http://localhost:11434
```

Set `OLLAMA_MODEL` in `config.py` to whatever `ollama list` shows. If the model is too
slow on the demo laptop, use a smaller one. The top bar shows whether it is reachable
("Local model ready" or "Local model off"; point at it for the model name); the round arrow beside it
checks again.

With the model off, the three example questions on the Ask the advisor screen show saved
answers (`models/demo_explanations.json`) with a caption saying so. A saved answer is used
only for the same question, tips and household figures, and is checked again before it is
shown. They match the starting state (100 kWh, no bill): after a bill is loaded or the kWh is
changed, the examples show the retrieved tips instead. Run `python tests/save_demo_explanations.py`
to save them again. Other questions, and all bill questions, show the retrieved entries
without wording ("The local model is not available. Showing the retrieved tips instead.").

## Tests and evaluation

```bash
python -m pytest -q                # calculations, rules, retrieval, answer checks
python tests/check_fresh_clone.py  # opens every screen with the model off; ends PASS or FAIL
python tests/run_evaluation.py     # rewrites docs/evaluation_results.md
python tests/check_citations.py    # needs Ollama running; checks every model answer
python tests/save_demo_explanations.py   # needs Ollama running; saves the demo answers to models/
python tests/make_sample_bill.py   # needs pymupdf; writes data/demo/sample_bill.pdf again
```

Measured on 5 December 2026:

| Check | Result |
|---|---|
| `python -m pytest -q` | 156 of 156 pass |
| `python tests/check_fresh_clone.py` | all five screens open with 0 errors, saved answer shown, PASS |
| Tip matching, 10 held-out households, 3 tips shown each | baseline precision 0.50, recall 0.50; rules engine precision 0.63, recall 0.63 |
| Retrieval, 7 on-topic questions | expected tip ranked first for 6 of 7, in the top three for 7 of 7 |
| Retrieval, 3 off-topic questions | declined 3 of 3 |
| Tricky questions, retrieval alone | off-topic declined: threshold only 0 of 8; threshold plus topic gate 6 of 8. On-topic answered 4 of 5 |
| `python tests/check_citations.py`, `llama3.2:3b`, one run | main questions: 7 answered and shown, 3 declined, 0 flags. Tricky: 4 answered, 7 declined by retrieval, 2 by the model's topic check (8 of 8 off-topic declined, 4 of 5 on-topic shown), 0 flags |

`docs/evaluation_results.md` is generated. Never type a result into the slides by hand:
re-run the script so the numbers always match the code. `docs/evaluation.md` explains the
method and every false alarm. `check_citations.py` does not cover the bill questions.

## Look and feel

The app uses the **Island Daylight** look: a warm sand background, white cards, sea teal
(#0F5C63) for actions, mango (#F59E2B) for highlights and hibiscus (#D9466F) for the largest
user. Headings are in Bricolage Grotesque and text in Inter, loaded from Google Fonts; with
no internet the computer's own sans-serif font is used and nothing else changes.

- **Colours and fonts** are set in `.streamlit/config.toml`.
- **Sizes** are in `screens/design_settings.py`: one number per size, with plain names
  (page title, menu text, chart bar thickness and so on), and `EVERYTHING_BIGGER` to make the
  whole app larger or smaller at once (1.1 is 10% larger). Restart Streamlit after a change.
- **Heading font** is `HEADING_FONT` in `screens/design_settings.py` (Bricolage Grotesque by
  default). Any Google Fonts name works; the file lists serif choices close to Times New Roman.
- **Everything else** is in `screens/look.py`: the card style, the page frame, the top bar,
  the splash screen, the sun card and the chart colours. It changes how the app looks, never
  what it calculates.
- **Page frame.** As in the design, the white top bar runs across the full width of the
  window and the content sits 40px from each edge (16px on a phone), with no empty band
  around it. The footer runs the full width too.
- **Top bar.** The logo, the five screens and the local model's status ("Local model ready" or
  "Local model off", with a round arrow to check again) sit in one white bar at the top. There
  is no sidebar, and Streamlit's own header and Deploy bar are hidden. On a phone the menu wraps onto more lines.
- **Splash screen.** On the first page of a visit, a splash with a slowly turning sun, the
  app's name and a loading bar shows for about two seconds while the data and the model
  status load, then fades away by itself. It never blocks a click.
- **Dashboard layout.** Amount to pay is a teal card with a slowly turning, softly glowing
  sun. Under the cards, the chart sits on the left and, on the right, the household's top
  saving tip (the same rules as the Saving tips screen) and the what-if. On a phone the right
  column drops under the chart.
- **Tables as rounded rows.** The Dashboard's appliance table, the Appliances list and the
  bill lines on Inside your bill are drawn as rounded rows in a white card, with icons for
  the appliances. On the Dashboard each row has its own Quantity box (+ and −, or type a
  whole number), saved as soon as it changes; on Appliances each row has a tick box for
  removal, with the sort chips and "Remove selected" at the top right of the card. The
  Dashboard's kWh, Cost and Share chips show or hide those columns.
- **Appliances.** Four figure cards, a mango notice saying where the units come from, "Add an
  appliance" in a white card with a mango Add button, and the list of appliances.
- **Inside your bill.** "Add your bill" is at the top right, as on the Dashboard. A teal card
  shows what was read from a bill, with "Remove this bill" at its right end. The values that change
  every bill are a grid of labelled boxes (the name each has in the formulas is in its help
  text), and the subtotals and totals stand out in the bill lines.
- **Saving tips.** Mango, pink and white figure cards; each matched tip is a card with its
  category chip, its ID and a headline saying the appliance's share and monthly cost.
- **Ask the advisor.** The question box, the model switch and the example questions (as
  chips) share one white card. The question shows as a teal chat bubble and a worded answer
  as a white bubble beside the sun; the tips used are cards underneath.
- **Bill privacy note.** The note on how a bill is read and kept is folded into "How your
  bill is read and kept", one click under the uploader.
- **Add your bill.** A teal button with a mango plus opens the uploader, a dashed mango box.
- **Chart.** The Dashboard bars are hibiscus for the largest user, mango for the next and
  teal for the rest.
- **Floating chat.** The "Ask the advisor" button in the lower right of every screen opens a
  chat window that shares its conversation with the Ask the advisor screen
  (`screens/chat_widget.py`). It has a teal head with the logo, the conversation as chat
  bubbles with the tip IDs as chips, two suggested questions, and a round mango send button.
- **Animations** are subtle: cards fade up as a screen opens, chart bars grow in from the
  left, the "Local model ready" dot pulses, cards lift a little under the mouse and the chat
  button floats gently. All of them are switched off for anyone whose device is set to
  reduce motion.

## Layout

```
app.py                  Streamlit screen routing only
config.py               tariff, model, file paths, thresholds
.streamlit/config.toml  theme: Island Daylight colours and fonts
modules/
  energy.py             kWh, shares, what-if (pure functions)
  tariff.py             the bill, line by line (pure functions)
  bill_reader.py        reads the Inside your bill values from an uploaded bill
  bill_store.py         keeps the read values so a browser refresh does not lose them
  bill_lines.py         the Inside your bill tables as text, and as entries the advisor can search
  tips.py               rules engine + the no-AI baseline
  retrieval.py          TF-IDF over the tips and over the bill entries, decline threshold, topic gate
  advisor.py            Ollama call, prompt, fallback, topic check, answer checks
  saved.py              saved model answers for the demo, used only when they still fit
  words.py              content words and light stemming, shared by the checks
  storage.py            JSON load/save (from SmartBudget JA)
screens/                one file per screen, plus look.py (the Island Daylight styles,
                        top bar and splash), design_settings.py (every size, by name)
                        and chat_widget.py (the floating chat)
data/demo/              tips, the demo household, the test sets, a fictional sample bill
data/user/              last_bill.json, only while a bill is loaded (ignored by git)
models/                 saved model answers for the demo (demo_explanations.json)
tests/                  unit tests and the evaluation scripts
docs/                   data notes, evaluation, research log, screenshots (images/)
```

## Data and sources

All data is in `data/demo/` and documented in `docs/data_notes.md`, which lists every
assumption and source. Nothing there is real customer data: no names, addresses, account
numbers or meter readings.

**Privacy rule: no real bill is saved in this project.** The only bill in it is the fictional
`data/demo/sample_bill.pdf`. No real bill, and no figure that identifies a customer, is in
the tests, the data files or the screenshots.

### Reading a bill

The Inside your bill screen, and the top of the Dashboard, can read values from a PDF or text
copy of the user's own bill (`modules/bill_reader.py`). The file is read in memory and only
these values are kept: units used (kWh), fuel rate, IPP rate, foreign exchange %, balance
brought forward, interest on deposit, the days and dates of the billing period, and whether
the bill was late or on time. Everything else on the bill, including the name, account
number, address and meter number, is discarded with the file, which is never saved. The kept
values are written to `data/user/last_bill.json` on the computer running the app, so they
survive a browser refresh. "Remove this bill" deletes that file and puts the inputs back to
what they held before. A value that is not clear is left out for the user to type in.
Scanned or photographed bills have no text layer and cannot be read.

The label wording comes from the sample bill in JPS's "Understanding your bill" guide
(<https://www.jpsco.com/wp-content/uploads/2026/03/jps_understanding-your-bill-flipbook-version.pdf>,
read 28 November 2026).

The reader and the calculation were checked against real JPS bills from one customer. Nine
bills (November 2025 to October 2026) match to the cent on current charges and total due in
`tests/test_tariff.py`, which holds only the figures. Five bills (invoices of November 2025, December
2025, February 2026, March 2026 and April 2026) were uploaded as PDFs in a live browser
on 4 December 2026, and the app's current charges and total due equalled the printed ones to
the cent on all five. They cover a bill paid on time, one neither late nor on time, a late
bill, interest on deposit and a credit brought forward. None of those bills is saved in the
project. Scanned bills, other layouts and a combined "Fuel & IPP" line on a real bill are
untried.

### How the units and the price fit together

The kWh on Inside your bill sets the size of the bill on every screen. The appliance list
(watts x hours per day x quantity x 30 days) only decides each appliance's share of those
units. Each appliance gets the units x its share of the list's own total, and its cost is its
share of the bill's current charges, in whole cents that add up exactly. The appliance list's
own total is still shown for comparison, with a warning when it is 1.5 times the units or
more, or two-thirds or less. Rated watts overstate real use: the demo household's list adds
up to several times the starting 100 kWh, so it is not priced directly. Only if the kWh input is 0 do the other
screens price the list's own estimate.

At the starting state (100 kWh, fuel 33.008, IPP 13.84, foreign exchange 1.63%) the current
charges and the amount to pay are both J$5,958.44.

## Limits

- Appliance power comes from rated watts. Real appliances cycle (a fridge compressor does
  not run every minute of 24 hours), so steady-state estimates overstate some appliances.
- A month is counted as a flat 30 days. This is used for each appliance's share. The
  household's total kWh is the bill's own, for however many days its period has.
- The fuel, IPP and foreign exchange rates change every month. The app starts with the
  group's maximum values until the user enters the figures from their own bill.
- The late fee and the early-payment incentive (J$250 each) are not in the JPS rate schedule.
  They are confirmed by an Office of Utilities Regulation document of 23 March 2018, which
  describes JPS's programme for residential customers, and both amounts are printed on the
  real bills above (`docs/data_notes.md`, section 2).
- The amount GCT is charged on is not confirmed by a rate document. It follows JPS's
  published sample bill and the real bills. The late fee is a taxable line, and the GCT,
  rebate and subsidy are all worked on it, as the real bills show. JPS's sample bill does
  not work the rebate and subsidy on it, so with the sample's inputs the app is J$25.00
  below the sample's printed total.
- The J$ figures are the app's own calculation from the values read. On the real bills
  checked they equal the printed totals, but other layouts have not been tried.
- The tips library is small (32 tips) and worded by the group. Every tip names a Jamaica Public
  Service advice page as its source, and 9 add a detail of the group's own: see
  `docs/data_notes.md`, section 6a. It is a demonstration of matching, not an authoritative
  energy-efficiency guide.
- The advisor's guards match words and numbers, not meaning. They stop a made-up tip or
  figure, but not an answer that reverses a tip in the tip's own words, and a question that
  shares a library word ("How do I wash my car?") can still get through when the model is
  off. For bill questions the guards catch wrong figures, not wrong words: on an informal run
  of 10 bill questions, 9 were answered and 7 of those were sound when read by hand; 2 passed
  every check with wrong wording. For that reason a bill answer carries the caption "The
  wording above is the local model's. The formula and figures in the boxes below are the
  app's own, as on Inside your bill: if the two differ, the boxes are right." Measured results and every false alarm counted: `docs/evaluation.md`.
- Simulated data shows that the software works. It cannot show that the advice would save
  a given amount in a real home.

## Reused from SmartBudget JA

`modules/storage.py` is adapted from `services/storage_service.py`: the atomic save and the
refusal to overwrite an unreadable data file. The screen layout and `st.session_state`
pattern follow the same project. The finance calculations, the keyword knowledge search and
all of its data were replaced, not carried over.
