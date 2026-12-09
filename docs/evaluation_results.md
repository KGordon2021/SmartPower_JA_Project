# Evaluation results

This file is written by `tests/run_evaluation.py`, last run on 9 December 2026. It should not be edited by hand: re-run the script after any change to the tips, the rules, the thresholds or the prompts, so that every figure here matches the code. What the figures mean, and what they do not show, is discussed in `docs/evaluation.md`.

The test uses **10 held-out households**, a library of **32 tips**, and **3 tips shown per household**. The baseline uses no AI at all: it shows every household the same three tips (TIP-AC-01, TIP-FRIDGE-01, TIP-LIGHT-01).

## 1. Tip matching: rules engine against the baseline

### Overall score

Matching tips to each household's own appliances beats the baseline. The rules engine reaches a recall of 0.63, against 0.50 for the same three tips shown to everyone. Precision and recall are equal because both methods always show three tips and every household's expected answer lists three.

| Method | Precision | Recall |
|---|---|---|
| Baseline (same three tips for everyone) | 0.50 | 0.50 |
| Rules engine (share-based) | **0.63** | **0.63** |

### Household by household

The table below shows, for each household, the tips a sensible advisor would give (written by hand before the rules were run), the tips the rules engine actually showed, and how many of the expected tips each method found.

| Household | Expected tips | Rules engine showed | Baseline hits | Rules hits |
|---|---|---|---|---|
| H1 Small apartment | TIP-FRIDGE-01, TIP-FAN-01, TIP-TV-01 | TIP-FRIDGE-02, TIP-FRIDGE-01, TIP-FAN-01 | 1 of 3 | 2 of 3 |
| H2 Family with heavy air conditioning | TIP-AC-01, TIP-AC-02, TIP-FRIDGE-01 | TIP-AC-01, TIP-AC-02, TIP-FRIDGE-01 | 2 of 3 | 3 of 3 |
| H3 Electric water heater home | TIP-WH-01, TIP-WH-02, TIP-AC-01 | TIP-WH-02, TIP-WH-01, TIP-AC-01 | 1 of 3 | 3 of 3 |
| H4 Large family with a dryer | TIP-AC-01, TIP-FRIDGE-02, TIP-DRY-01 | TIP-AC-01, TIP-AC-02, TIP-FRIDGE-02 | 1 of 3 | 2 of 3 |
| H5 Home with a pool pump | TIP-PUMP-01, TIP-AC-01, TIP-FRIDGE-01 | TIP-PUMP-01, TIP-AC-01, TIP-AC-02 | 2 of 3 | 2 of 3 |
| H6 Shop house with heavy lighting | TIP-LIGHT-01, TIP-FRIDGE-01, TIP-FAN-01 | TIP-LIGHT-01, TIP-FRIDGE-02, TIP-FRIDGE-01 | 2 of 3 | 2 of 3 |
| H7 Studio, minimal appliances | TIP-FRIDGE-01, TIP-FAN-01, TIP-TV-01 | TIP-FRIDGE-02, TIP-FRIDGE-01, TIP-FAN-01 | 1 of 3 | 2 of 3 |
| H8 Washing and ironing household | TIP-AC-01, TIP-FRIDGE-01, TIP-WASH-01 | TIP-AC-01, TIP-AC-02, TIP-FRIDGE-02 | 2 of 3 | 1 of 3 |
| H9 Water heater and dryer | TIP-WH-01, TIP-DRY-01, TIP-FRIDGE-01 | TIP-WH-02, TIP-WH-01, TIP-FRIDGE-02 | 1 of 3 | 1 of 3 |
| H10 Air conditioning plus fans | TIP-AC-01, TIP-FAN-01, TIP-FRIDGE-01 | TIP-AC-01, TIP-AC-02, TIP-FRIDGE-02 | 2 of 3 | 1 of 3 |

In all 10 households the rules engine spent two or more of its three slots on the same appliance. This is the main weakness the results expose; `docs/evaluation.md` discusses it.

## 2. Retrieval (TF-IDF) on the main test questions

The advisor searches the tips library with TF-IDF and declines any question whose best match scores below **0.15**. On the 7 on-topic questions, the correct tip was ranked first for **6 of 7** and appeared in the top three for **7 of 7**. All **3 of 3** off-topic questions, which must be declined, were declined.

The one question where the expected tip was not first is "My refrigerator seems to run all the time, what can I do?": TIP-FRIDGE-02 ranked first, ahead of TIP-FRIDGE-01.

| Question | Expected tip | Ranked first |
|---|---|---|
| How can I cut my air conditioner bill? | TIP-AC-01 | TIP-AC-01 |
| My refrigerator seems to run all the time, what can I do? | TIP-FRIDGE-01 | TIP-FRIDGE-02 |
| Is a solar water heater worth it? | TIP-WH-02 | TIP-WH-02 |
| What kind of light bulbs should I buy? | TIP-LIGHT-01 | TIP-LIGHT-01 |
| How should I wash clothes to save electricity? | TIP-WASH-01 | TIP-WASH-01 |
| Does the television use power when it is on standby? | TIP-TV-01 | TIP-TV-01 |
| How many hours should the pool pump run? | TIP-PUMP-01 | TIP-PUMP-01 |

## 3. Tricky questions (held out), retrieval alone

The questions in `test_questions_tricky.json` are a stress test. The off-topic ones share an everyday word with a tip, and the on-topic ones are worded differently from the tips. They were never used to tune the threshold, the topic words or the prompts. Each question is run twice: with the score threshold alone (the old rule) and with the threshold plus the topic gate (the rule the app uses). The model's own topic check is not part of this test; see section 4.

With the threshold alone, 0 of the 8 off-topic questions were declined. The topic gate raises that to **6 of 8**, while on-topic questions answered stay at **4 of 5**.

| Rule | Off-topic declined | On-topic answered |
|---|---|---|
| Threshold only (the old rule) | 0 of 8 | 4 of 5 |
| Threshold plus topic gate (the app) | **6 of 8** | **4 of 5** |

The off-topic questions that still got through the gate were "How do I wash my car?" (on "wash") and "What should I cook for dinner on Sunday?" (on "cook"). The on-topic question that was declined was "Does leaving my phone charger plugged in waste current?".

The full results follow. Shared words are shown after the light stemming in `modules/words.py`, so "machine" appears as "machin".

| Question | Should | Threshold only | With topic gate | Words shared with the top tip | Of those, on topic |
|---|---|---|---|---|---|
| What time does the bank open each day? | decline | answered (TIP-LIGHT-02) | declined | day, open | - |
| How do I wash my car? | decline | answered (TIP-WASH-01) | answered (TIP-WASH-01) | wash | wash |
| Which mobile app is best for learning Spanish? | decline | answered (TIP-GEN-05) | declined | app, mobil | - |
| How many hours should my child sleep each night? | decline | answered (TIP-LIGHT-03) | declined | night | - |
| Is it safe to leave food out in the sun? | decline | answered (TIP-FRIDGE-01) | declined | leav, sun | - |
| What should I cook for dinner on Sunday? | decline | answered (TIP-COOK-01) | answered (TIP-COOK-01) | cook | cook |
| How do I open a window that is stuck? | decline | answered (TIP-AC-05) | declined | window | - |
| Who should I call for annual maintenance on my car? | decline | answered (TIP-GEN-04) | declined | annual, maintenanc | - |
| My light bill is too high, what can I do? | answer | answered (TIP-LIGHT-01) | answered (TIP-LIGHT-01) | light | light |
| How do I reduce my JPS bill? | answer | answered (TIP-GEN-05) | answered (TIP-GEN-05) | jps | jps |
| Is it cheaper to use a fan than the AC? | answer | answered (TIP-FAN-01) | answered (TIP-FAN-01) | fan | fan |
| Does leaving my phone charger plugged in waste current? | answer | declined | declined | - | - |
| What temperature should my fridge be? | answer | answered (TIP-FRIDGE-01) | answered (TIP-FRIDGE-01) | fridg | fridg |

## 4. Model answers: citations, numbers, wording, topic check

The model's answers are not scored here, because they need Ollama running. Run `python tests/check_citations.py` on the machine where Ollama is running: it puts both question files through the same code as the app and prints every answer with its flags. Its results are written up by hand in `docs/evaluation.md`. The target is zero invented tip IDs, and no answer shown with an unsupported number or without a citation.

