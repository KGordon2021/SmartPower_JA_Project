"""Save the model's answers to the example questions, for the demo.

Run this on the machine where Ollama is running:

    python tests/save_demo_explanations.py

For the demo household (data/demo/household.json) and each example
question on the Ask the advisor screen, it follows the same path as the
app: retrieval, then advisor.advise() with the household context. An
answer is saved only if it was not declined, had no error, and passed
every check with nothing withheld and no weak sentence. The model's
wording changes from run to run, so a question is tried up to 5 times.

The result goes to models/demo_explanations.json, which the app reads
when the model is off (modules/saved.py). A saved answer is only used for
the same question, the same retrieved tips and the same household context,
so run this again after changing the tips, the household or the prompt.
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from modules import advisor, saved, tips
from modules.retrieval import TipIndex
from modules.storage import load_json, save_json

ATTEMPTS = 5


def is_clean(result):
    """True for an answer that is safe to save."""
    if result["declined_by"] or result["error"] or not result["answer"]:
        return False
    checks = result["checks"]
    return not checks["withheld_because"] and not checks["weak_sentences"]


def explain_question(question, index, context):
    """Ask until one answer is clean. Returns (entry or None, tries)."""
    passages = index.search(question, config.DECLINE_THRESHOLD, limit=3)
    for attempt in range(1, ATTEMPTS + 1):
        result = advisor.advise(
            question, passages,
            config.OLLAMA_URL, config.OLLAMA_MODEL, config.OLLAMA_TIMEOUT,
            context=context
        )
        if result["declined_by"]:
            # Asking again will not change a decline by retrieval, and the
            # topic check is fixed for a question: stop early.
            return None, attempt
        if is_clean(result):
            return {
                "question": question,
                "answer": result["answer"],
                "tip_ids": saved.tip_ids(passages),
                "context": context
            }, attempt
    return None, ATTEMPTS


def main():
    if not advisor.is_available(config.OLLAMA_URL):
        print("Ollama is not reachable at", config.OLLAMA_URL)
        print("Start it with `ollama serve` and pull the model first.")
        return 1

    index = TipIndex(tips.load_tips(config.TIPS_FILE))
    household = load_json(config.HOUSEHOLD_FILE, {"appliances": []})
    # As the app gives it: the starting kWh on Inside your bill, shared
    # among the appliances.
    context = advisor.household_context(
        household["appliances"], config.DEFAULT_KWH
    )

    explanations = []
    for question in config.EXAMPLE_QUESTIONS:
        entry, tries = explain_question(question, index, context)
        if entry:
            explanations.append(entry)
            print(f"SAVED   (try {tries}) {question}")
            print("    tips: " + ", ".join(entry["tip_ids"]))
            print("    answer: " + entry["answer"].replace("\n", "\n            "))
        else:
            print(f"NOT SAVED (tried {tries}) {question}")

    print()
    if not explanations:
        print("Nothing saved: no question gave a clean answer.")
        return 1

    save_json(config.SAVED_EXPLANATIONS_FILE, {
        "model": config.OLLAMA_MODEL,
        "saved_on": date.today().isoformat(),
        "explanations": explanations
    })
    print(f"Saved {len(explanations)} of {len(config.EXAMPLE_QUESTIONS)} "
          f"answers to {config.SAVED_EXPLANATIONS_FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
