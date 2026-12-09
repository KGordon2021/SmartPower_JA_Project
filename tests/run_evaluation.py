"""Run the whole evaluation and write docs/evaluation_results.md.

    python tests/run_evaluation.py

Everything in the results file is produced by this script. Do not type a
number into the write-up by hand: re-run this instead, so the figures in
the slides always match the code.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import energy, tips


def score(predicted_ids, expected_ids):
    predicted = set(predicted_ids)
    expected = set(expected_ids)
    hits = len(predicted & expected)
    precision = hits / len(predicted) if predicted else 0.0
    recall = hits / len(expected) if expected else 0.0
    return hits, precision, recall


def evaluate_tip_matching(all_tips, households):
    rows = []
    for household in households:
        breakdown = energy.breakdown(household["appliances"])
        expected = household["expected_tip_ids"]

        baseline_ids = tips.tip_ids(
            tips.baseline_tips(all_tips, config.BASELINE_TIP_IDS)
        )
        rules_ids = tips.tip_ids(tips.match_tips(breakdown, all_tips, limit=3))

        b_hits, b_precision, b_recall = score(baseline_ids, expected)
        r_hits, r_precision, r_recall = score(rules_ids, expected)

        rows.append({
            "id": household["id"],
            "name": household["name"],
            "expected": expected,
            "baseline_ids": baseline_ids,
            "rules_ids": rules_ids,
            "baseline": (b_hits, b_precision, b_recall),
            "rules": (r_hits, r_precision, r_recall),
        })
    return rows


def mean(values):
    return sum(values) / len(values) if values else 0.0


def evaluate_retrieval(all_tips, questions):
    try:
        from modules.retrieval import TipIndex
    except ImportError:
        return None

    index = TipIndex(all_tips)
    on_topic = [q for q in questions if not q["should_decline"]]
    off_topic = [q for q in questions if q["should_decline"]]

    top1 = 0
    top3 = 0
    detail = []
    for item in on_topic:
        results = index.search(item["question"], config.DECLINE_THRESHOLD)
        found = [tip["id"] for _, tip in results]
        best = found[0] if found else "(declined)"
        if found and found[0] == item["expected_tip_id"]:
            top1 += 1
        if item["expected_tip_id"] in found:
            top3 += 1
        detail.append((item["question"], item["expected_tip_id"], best, found))

    declined = 0
    for item in off_topic:
        results = index.search(item["question"], config.DECLINE_THRESHOLD)
        if not results:
            declined += 1

    return {
        "on_topic": len(on_topic),
        "off_topic": len(off_topic),
        "top1": top1,
        "top3": top3,
        "declined": declined,
        "detail": detail,
    }


def _outcome(results):
    """'declined', or the first tip retrieved."""
    if not results:
        return "declined"
    return f"answered ({results[0][1]['id']})"


def evaluate_tricky(all_tips, questions):
    """The held-out tricky questions, scored on retrieval alone.

    Each question is run twice: with the threshold only (the old rule) and
    with the threshold plus the topic gate (the rule the app uses). The
    model's own topic check is not part of this: see check_citations.py.
    """
    try:
        from modules.retrieval import TipIndex
    except ImportError:
        return None

    index = TipIndex(all_tips)
    rows = []
    for item in questions:
        question = item["question"]
        plain = index.search(question, config.DECLINE_THRESHOLD, topic_gate=False)
        gated = index.search(question, config.DECLINE_THRESHOLD)
        # The words the best threshold-only match rests on, and which of
        # them the gate accepts as electricity words.
        if plain:
            shared = sorted(index.shared_words(question, plain[0][1]))
            on_topic = sorted(index.shared_topic_words(question, plain[0][1]))
        else:
            shared = []
            on_topic = []
        rows.append({
            "question": question,
            "should_decline": item["should_decline"],
            "plain": _outcome(plain),
            "gated": _outcome(gated),
            "plain_declined": not plain,
            "gated_declined": not gated,
            "shared": shared,
            "on_topic": on_topic,
        })

    off_topic = [row for row in rows if row["should_decline"]]
    on_topic = [row for row in rows if not row["should_decline"]]
    return {
        "rows": rows,
        "off_topic": len(off_topic),
        "on_topic": len(on_topic),
        "off_declined_plain": sum(row["plain_declined"] for row in off_topic),
        "off_declined_gated": sum(row["gated_declined"] for row in off_topic),
        "on_answered_plain": sum(not row["plain_declined"] for row in on_topic),
        "on_answered_gated": sum(not row["gated_declined"] for row in on_topic),
    }


def main():
    all_tips = tips.load_tips(config.TIPS_FILE)
    households = json.loads(
        Path(config.TEST_HOUSEHOLDS_FILE).read_text(encoding="utf-8")
    )
    questions = json.loads(
        Path(config.TEST_QUESTIONS_FILE).read_text(encoding="utf-8")
    )
    tricky_questions = json.loads(
        Path(config.TEST_QUESTIONS_TRICKY_FILE).read_text(encoding="utf-8")
    )

    rows = evaluate_tip_matching(all_tips, households)
    retrieval = evaluate_retrieval(all_tips, questions)
    tricky = evaluate_tricky(all_tips, tricky_questions)

    out = []
    today = date.today()
    run_date = f"{today.day} {today.strftime('%B %Y')}"
    baseline_list = ", ".join(config.BASELINE_TIP_IDS)

    b_precision = mean([r["baseline"][1] for r in rows])
    b_recall = mean([r["baseline"][2] for r in rows])
    r_precision = mean([r["rules"][1] for r in rows])
    r_recall = mean([r["rules"][2] for r in rows])

    out.append("# Evaluation results")
    out.append("")
    out.append(
        f"This file is written by `tests/run_evaluation.py`, last run on "
        f"{run_date}. It should not be edited by hand: re-run the script after "
        f"any change to the tips, the rules, the thresholds or the prompts, so "
        f"that every figure here matches the code. What the figures mean, and "
        f"what they do not show, is discussed in `docs/evaluation.md`."
    )
    out.append("")
    out.append(
        f"The test uses **{len(rows)} held-out households**, a library of "
        f"**{len(all_tips)} tips**, and **3 tips shown per household**. The "
        f"baseline uses no AI at all: it shows every household the same three "
        f"tips ({baseline_list})."
    )
    out.append("")

    # ---- 1. Tip matching ------------------------------------------------
    out.append("## 1. Tip matching: rules engine against the baseline")
    out.append("")
    out.append("### Overall score")
    out.append("")
    if r_recall > b_recall:
        out.append(
            f"Matching tips to each household's own appliances beats the "
            f"baseline. The rules engine reaches a recall of {r_recall:.2f}, "
            f"against {b_recall:.2f} for the same three tips shown to everyone. "
            f"Precision and recall are equal because both methods always show "
            f"three tips and every household's expected answer lists three."
        )
    else:
        out.append(
            f"**The rules engine does NOT beat the baseline on recall "
            f"({r_recall:.2f} against {b_recall:.2f}). Report this honestly "
            f"and explain why.**"
        )
    out.append("")
    out.append("| Method | Precision | Recall |")
    out.append("|---|---|---|")
    out.append(f"| Baseline (same three tips for everyone) | {b_precision:.2f} | {b_recall:.2f} |")
    out.append(f"| Rules engine (share-based) | **{r_precision:.2f}** | **{r_recall:.2f}** |")
    out.append("")
    out.append("### Household by household")
    out.append("")
    out.append(
        "The table below shows, for each household, the tips a sensible "
        "advisor would give (written by hand before the rules were run), the "
        "tips the rules engine actually showed, and how many of the expected "
        "tips each method found."
    )
    out.append("")
    out.append("| Household | Expected tips | Rules engine showed | Baseline hits | Rules hits |")
    out.append("|---|---|---|---|---|")
    for row in rows:
        out.append(
            f"| {row['id']} {row['name']} | {', '.join(row['expected'])} | "
            f"{', '.join(row['rules_ids']) or '(none)'} | "
            f"{row['baseline'][0]} of {len(row['expected'])} | "
            f"{row['rules'][0]} of {len(row['expected'])} |"
        )
    out.append("")
    stacked = [
        row["id"] for row in rows
        if len({tid.rsplit("-", 1)[0] for tid in row["rules_ids"]})
        < len(row["rules_ids"])
    ]
    if stacked:
        out.append(
            (f"In all {len(rows)} households the rules engine "
             if len(stacked) == len(rows) else
             f"In {len(stacked)} of the {len(rows)} households the rules engine ")
            + f"spent two or more of its three slots on the same appliance"
            + ("" if len(stacked) == len(rows) else f" ({', '.join(stacked)})")
            + f". This is the main weakness the results "
            f"expose; `docs/evaluation.md` discusses it."
        )
        out.append("")

    # ---- 2. Retrieval ---------------------------------------------------
    out.append("## 2. Retrieval (TF-IDF) on the main test questions")
    out.append("")
    if retrieval is None:
        out.append("scikit-learn is not installed, so retrieval was not scored. "
                   "Install it and re-run.")
    else:
        out.append(
            f"The advisor searches the tips library with TF-IDF and declines "
            f"any question whose best match scores below "
            f"**{config.DECLINE_THRESHOLD}**. On the {retrieval['on_topic']} "
            f"on-topic questions, the correct tip was ranked first for "
            f"**{retrieval['top1']} of {retrieval['on_topic']}** and appeared "
            f"in the top three for **{retrieval['top3']} of "
            f"{retrieval['on_topic']}**. All "
            f"**{retrieval['declined']} of {retrieval['off_topic']}** off-topic "
            f"questions, which must be declined, were declined."
            if retrieval["declined"] == retrieval["off_topic"] else
            f"The advisor searches the tips library with TF-IDF and declines "
            f"any question whose best match scores below "
            f"**{config.DECLINE_THRESHOLD}**. On the {retrieval['on_topic']} "
            f"on-topic questions, the correct tip was ranked first for "
            f"**{retrieval['top1']} of {retrieval['on_topic']}** and appeared "
            f"in the top three for **{retrieval['top3']} of "
            f"{retrieval['on_topic']}**. Only **{retrieval['declined']} of "
            f"{retrieval['off_topic']}** off-topic questions were declined."
        )
        out.append("")
        misses = [(q, e, b) for q, e, b, _ in retrieval["detail"] if b != e]
        for question, expected, best in misses:
            out.append(
                f"The one question where the expected tip was not first is "
                f"\"{question}\": {best} ranked first, ahead of {expected}."
                if len(misses) == 1 else
                f"\"{question}\": {best} ranked first, ahead of {expected}."
            )
            out.append("")
        out.append("| Question | Expected tip | Ranked first |")
        out.append("|---|---|---|")
        for question, expected, best, _ in retrieval["detail"]:
            out.append(f"| {question} | {expected} | {best} |")
    out.append("")

    # ---- 3. Tricky questions -------------------------------------------
    out.append("## 3. Tricky questions (held out), retrieval alone")
    out.append("")
    if tricky is None:
        out.append("scikit-learn is not installed, so retrieval was not scored. "
                   "Install it and re-run.")
    else:
        out.append(
            f"The questions in `{Path(config.TEST_QUESTIONS_TRICKY_FILE).name}` "
            f"are a stress test. The off-topic ones share an everyday word with "
            f"a tip, and the on-topic ones are worded differently from the tips. "
            f"They were never used to tune the threshold, the topic words or "
            f"the prompts. Each question is run twice: with the score threshold "
            f"alone (the old rule) and with the threshold plus the topic gate "
            f"(the rule the app uses). The model's own topic check is not part "
            f"of this test; see section 4."
        )
        out.append("")
        out.append(
            f"With the threshold alone, {tricky['off_declined_plain']} of the "
            f"{tricky['off_topic']} off-topic questions were declined. The "
            f"topic gate raises that to **{tricky['off_declined_gated']} of "
            f"{tricky['off_topic']}**, while on-topic questions answered stay "
            f"at **{tricky['on_answered_gated']} of {tricky['on_topic']}**."
        )
        out.append("")
        out.append("| Rule | Off-topic declined | On-topic answered |")
        out.append("|---|---|---|")
        out.append(f"| Threshold only (the old rule) | "
                   f"{tricky['off_declined_plain']} of {tricky['off_topic']} | "
                   f"{tricky['on_answered_plain']} of {tricky['on_topic']} |")
        out.append(f"| Threshold plus topic gate (the app) | "
                   f"**{tricky['off_declined_gated']} of {tricky['off_topic']}** | "
                   f"**{tricky['on_answered_gated']} of {tricky['on_topic']}** |")
        out.append("")
        through = [row for row in tricky["rows"]
                   if row["should_decline"] and not row["gated_declined"]]
        missed = [row for row in tricky["rows"]
                  if not row["should_decline"] and row["gated_declined"]]
        detail = []
        if through:
            detail.append(
                "The off-topic questions that still got through the gate were "
                + " and ".join(
                    f"\"{row['question']}\" (on \"{', '.join(row['on_topic'])}\")"
                    for row in through
                ) + "."
            )
        if missed:
            detail.append(
                ("The on-topic question that was declined was "
                 if len(missed) == 1 else
                 "The on-topic questions that were declined were ")
                + " and ".join(f"\"{row['question']}\"" for row in missed) + "."
            )
        if detail:
            out.append(" ".join(detail))
            out.append("")
        out.append(
            "The full results follow. Shared words are shown after the light "
            "stemming in `modules/words.py`, so \"machine\" appears as \"machin\"."
        )
        out.append("")
        out.append("| Question | Should | Threshold only | With topic gate | "
                   "Words shared with the top tip | Of those, on topic |")
        out.append("|---|---|---|---|---|---|")
        for row in tricky["rows"]:
            should = "decline" if row["should_decline"] else "answer"
            out.append(
                f"| {row['question']} | {should} | {row['plain']} | "
                f"{row['gated']} | {', '.join(row['shared']) or '-'} | "
                f"{', '.join(row['on_topic']) or '-'} |"
            )
    out.append("")

    # ---- 4. Model answers ----------------------------------------------
    out.append("## 4. Model answers: citations, numbers, wording, topic check")
    out.append("")
    out.append(
        "The model's answers are not scored here, because they need Ollama "
        "running. Run `python tests/check_citations.py` on the machine where "
        "Ollama is running: it puts both question files through the same code "
        "as the app and prints every answer with its flags. Its results are "
        "written up by hand in `docs/evaluation.md`. The target is zero "
        "invented tip IDs, and no answer shown with an unsupported number or "
        "without a citation."
    )
    out.append("")

    results_file = config.BASE_DIR / "docs" / "evaluation_results.md"
    results_file.write_text("\n".join(out) + "\n", encoding="utf-8")

    print("\n".join(out))
    print(f"\nWritten to {results_file}")


if __name__ == "__main__":
    main()
