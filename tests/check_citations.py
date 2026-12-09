"""Ask the advisor every test question and check each answer.

Run this on the machine where Ollama is running:

    python tests/check_citations.py

It goes through both question files with the model on, using
advisor.advise(): the same code, prompt and checks as the Ask the advisor
screen. The model is given the demo household's three largest uses
(data/demo/household.json), as the app does.

For each file it counts: answered, declined by retrieval, declined by the
model's topic check, answers with no citation, invented tip IDs, answers
with unsupported numbers, answers with weak sentences, and answers
withheld. Every answer is printed in full under its flags, so a person
can judge whether each flag was a true or a false alarm, and spot what
the checks missed.

The headline number is "invented tip IDs". It must be zero. An invented ID
means the model made up a tip that is not in the library, which is
exactly what grounding is supposed to prevent.

Nothing is saved: copy the output into docs/evaluation.md by hand. The
model's wording changes from run to run, so one run is a sample, not a
measurement to quote to two decimal places.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import advisor, tips
from modules.retrieval import TipIndex
from modules.storage import load_json


def check_file(path, index, context):
    """Run one question file and print every result. Returns the counts."""
    questions = json.loads(Path(path).read_text(encoding="utf-8"))
    counts = {
        "questions": len(questions),
        "answered": 0,
        "declined by retrieval": 0,
        "declined by topic check": 0,
        "model errors": 0,
        "topic check with no usable reply": 0,
        "answers with no citation": 0,
        "invented tip IDs": 0,
        "answers with unsupported numbers": 0,
        "answers with weak sentences": 0,
        "answers withheld": 0,
        "should decline, did decline": 0,
        "should decline": 0,
        "should answer, answer shown": 0,
        "should answer": 0,
    }

    print(f"=== {Path(path).name} ({len(questions)} questions) ===")
    for item in questions:
        question = item["question"]
        passages = index.search(question, config.DECLINE_THRESHOLD)
        result = advisor.advise(
            question, passages,
            config.OLLAMA_URL, config.OLLAMA_MODEL, config.OLLAMA_TIMEOUT,
            context=context
        )
        if result["topic_check"] is None and passages:
            counts["topic check with no usable reply"] += 1

        shown = False
        if result["declined_by"] == "retrieval":
            counts["declined by retrieval"] += 1
            print(f"DECLINED (retrieval)    {question}")
        elif result["declined_by"] == "topic check":
            counts["declined by topic check"] += 1
            ids = ", ".join(tip["id"] for _, tip in passages)
            print(f"DECLINED (topic check)  {question}  [retrieval had: {ids}]")
        elif result["error"]:
            counts["model errors"] += 1
            print(f"ERROR                   {question} -> {result['error']}")
        else:
            counts["answered"] += 1
            checks = result["checks"]
            flags = []
            if not checks["cited"]:
                counts["answers with no citation"] += 1
                flags.append("no citation")
            if checks["invented"]:
                counts["invented tip IDs"] += len(checks["invented"])
                flags.append("invented IDs: " + ", ".join(checks["invented"]))
            if checks["unsupported_numbers"]:
                counts["answers with unsupported numbers"] += 1
                flags.append("unsupported numbers: "
                             + ", ".join(checks["unsupported_numbers"]))
            if checks["weak_sentences"]:
                counts["answers with weak sentences"] += 1
            if checks["withheld_because"]:
                counts["answers withheld"] += 1
            else:
                shown = True

            if checks["withheld_because"]:
                status = "WITHHELD"
            elif checks["weak_sentences"]:
                status = "SHOWN WITH CAUTION"
            else:
                status = "SHOWN"
            print(f"ANSWERED {status:19} {question}")
            print("    retrieved: " + ", ".join(tip["id"] for _, tip in passages))
            for flag in flags:
                print(f"    FLAG {flag}")
            for sentence, support in checks["weak_sentences"]:
                print(f"    FLAG weak sentence ({support:.2f}): {sentence}")
            # Every answer is printed, flagged or not, so a person can
            # judge the misses as well as the false alarms.
            print("    answer: " + result["answer"].replace("\n", "\n            "))

        if item["should_decline"]:
            counts["should decline"] += 1
            if result["declined_by"]:
                counts["should decline, did decline"] += 1
        else:
            counts["should answer"] += 1
            if shown:
                counts["should answer, answer shown"] += 1

    print()
    print(f"answered: {counts['answered']}, "
          f"declined by retrieval: {counts['declined by retrieval']}, "
          f"declined by topic check: {counts['declined by topic check']}, "
          f"model errors: {counts['model errors']}")
    print(f"topic check with no usable reply: "
          f"{counts['topic check with no usable reply']}")
    print(f"answers with no citation: {counts['answers with no citation']}")
    print(f"invented tip IDs: {counts['invented tip IDs']}")
    print(f"answers with unsupported numbers: "
          f"{counts['answers with unsupported numbers']}")
    print(f"answers with weak sentences: "
          f"{counts['answers with weak sentences']}")
    print(f"answers withheld: {counts['answers withheld']}")
    print(f"should decline: declined {counts['should decline, did decline']} "
          f"of {counts['should decline']}; should answer: answer shown "
          f"{counts['should answer, answer shown']} of {counts['should answer']}")
    print()
    return counts


def main():
    if not advisor.is_available(config.OLLAMA_URL):
        print("Ollama is not reachable at", config.OLLAMA_URL)
        print("Start it with `ollama serve` and pull the model first.")
        return 1

    all_tips = tips.load_tips(config.TIPS_FILE)
    index = TipIndex(all_tips)
    household = load_json(config.HOUSEHOLD_FILE, {"appliances": []})
    # As the app gives it: the starting kWh on Inside your bill, shared
    # among the appliances.
    context = advisor.household_context(
        household["appliances"], config.DEFAULT_KWH
    )

    print(f"model: {config.OLLAMA_MODEL}, wording cut-off: "
          f"{config.WORDING_SUPPORT_CUTOFF}, decline threshold: "
          f"{config.DECLINE_THRESHOLD}")
    print()
    for path in [config.TEST_QUESTIONS_FILE, config.TEST_QUESTIONS_TRICKY_FILE]:
        check_file(path, index, context)
    return 0


if __name__ == "__main__":
    sys.exit(main())
