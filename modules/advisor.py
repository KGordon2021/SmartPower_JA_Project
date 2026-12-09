"""The Ollama layer: wording the answer, grounded in the retrieved tips.

The model never calculates anything. Every number the app shows comes
from modules/energy.py. The model's only job is to explain the tips that
retrieval already selected, in plain words, citing their IDs.

If Ollama is not running, explain() returns None plus a message and the
screen falls back to retrieval-only mode, which still works offline.

The prompt asks the model to follow rules. Nothing makes it obey them, so
check_answer() tests every answer before the screen shows it:

  hard failures (the wording is withheld, the tips are shown as written)
    - it cites none of the retrieved tips
    - it cites a tip ID that was not retrieved
    - it states a number that is not in the tips, the household context
      or the question
  soft failure (the wording is shown with a caution)
    - a sentence whose words are mostly not in those same sources

advise() runs the whole model path for one question. The screen and
tests/check_citations.py both call it, so the evaluation measures exactly
what the user sees.
"""

import re

import requests

import config
from modules import bill_lines, energy
from modules.words import content_words

SYSTEM_RULES = (
    "You are a household energy advisor for a Jamaican household. "
    "Use ONLY the numbered tips below. Do not invent tips, numbers, "
    "prices or savings. Every answer must cite at least one tip ID: put "
    "the ID of each tip you use in square brackets right after the advice "
    "it supports, for example [TIP-AC-01]. If the tips do not answer the "
    "question, say that you do not have advice on that."
)

# Added to the rules only when one of the passages is an Inside your bill
# entry (modules/bill_lines.py), so the prompt for a tips question is
# unchanged.
BILL_RULES = (
    " A tip whose ID starts with TIP-BILL or TIP-TARIFF explains one line "
    "of this household's electricity bill, or one fixed tariff value, and "
    "its formula. Use it to explain what the line is and how it is worked "
    "out, with the formula and the figures exactly as written in it. Do "
    "not do any arithmetic of your own."
)

# The one yes/no question asked before any answer is worded. The list of
# appliances mirrors the appliance keywords in data/demo/tips.json: with
# only "household electricity use" in the question, llama3.2:3b said no
# to the solar water heater, light bulb and pool pump test questions.
TOPIC_PROMPT = (
    'Question: "{question}"\n\n'
    "Is this question about electricity or energy use at home, the "
    "electricity bill, or a household appliance (for example an air "
    "conditioner, fan, fridge, water heater, light bulb, pump, "
    "television, washing machine, dryer, iron or stove)? "
    "Reply with one word: yes or no."
)

TIP_ID_PATTERN = r"TIP-[A-Z]+-\d+"

# A reference to a bill line or a fixed value by its name, as the model
# copies it from a formula: tier1, tier2, TIER1_RATE, TIER2_RATE,
# TIER1_LIMIT_KWH. The digit is part of the name, not a figure.
NAME_WITH_DIGIT_PATTERN = r"(?i)\btier[12](?:_[a-z_]+)?\b"

# 1,500 or 1,500.75 (thousands with commas), or 20, 0.5, 49.
# A leading minus is never read, so "20-22" gives 20 and 22, not -22.
NUMBER_PATTERN = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"

# Spelled-out numbers count only when a unit follows: "two hours" is a
# figure, but "one of the largest loads" and "these two tips" are not.
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "hundred": 100
}
SPELLED_NUMBER_PATTERN = (
    r"\b(" + "|".join(NUMBER_WORDS) + r")\s+"
    r"(?:hours?|minutes?|degrees?|percent|days?|weeks?|months?|years?|"
    r"times|kwh|watts?|dollars?)\b"
)

# The sentence the rules tell the model to use when the tips do not
# answer the question. It is not checked for wording support. ['’] accepts
# a straight or a curly apostrophe: the model writes both.
NO_ADVICE_PATTERN = (
    r"\b(?:do not|don['’]t|does not|doesn['’]t|cannot|can['’]t) "
    r"(?:have|give|offer|provide) (?:any )?"
    r"(?:specific |more |additional |further )?"
    r"(?:advice|tips?|information)\b"
    r"|\bno (?:specific )?(?:advice|tips?|information) (?:on|about|for)\b"
)

# Words every answer about saving electricity at home uses, whatever the
# tip: the advisor's own framing ("I recommend", "this can help") and the
# app's purpose ("reduce your energy bill"). They make no claim about a
# particular tip, so the wording check always counts them as supported.
# Chosen by reading 21 real answers to the 7 on-topic test questions:
# without this list, plain filler such as "This simple switch can help
# reduce your energy consumption" scored 0 and was flagged.
ADVISOR_WORDS = content_words(
    "advice advise tip recommend suggest help try consider however based "
    "provide happy simple follow household home energy electricity power "
    "consumption usage bill save saving reduce lower cost "
    # Pointing at a tip is not a claim: "This is supported by [TIP-PUMP-01]."
    # scored 0 and put a caution on a sound answer (run of 2026-11-29).
    "support according suggestion recommendation"
)


def household_context(appliances, billed_kwh=None):
    """The household's three largest uses, as lines for the prompt.

    Kept here, not in the screen, so tests/check_citations.py can give the
    model exactly the context the app gives it. billed_kwh is the units on
    an uploaded bill, shared out as on the other screens. The saved demo
    answers (modules/saved.py) match on this text, so a bill that changes
    the figures also stops a saved answer being shown for them.
    """
    if not appliances:
        return None
    rows = energy.breakdown(appliances, billed_kwh=billed_kwh)[:3]
    lines = []
    for row in rows:
        lines.append(
            f"- {row['name']}: {row['kwh_per_month']:.0f} kWh per month "
            f"({row['share'] * 100:.0f}% of the total)"
        )
    return "\n".join(lines)


def build_prompt(question, passages, context=None):
    """passages is the [(score, tip)] list from TipIndex.search()."""
    lines = []
    for _, tip in passages:
        lines.append(f"[{tip['id']}] {tip['text']} (source: {tip['source']})")

    rules = SYSTEM_RULES
    if any(bill_lines.is_bill_entry(tip) for _, tip in passages):
        rules = rules + BILL_RULES
    prompt = rules + "\n\nTips:\n" + "\n".join(lines)

    if context:
        prompt = prompt + "\n\nThis household's largest uses:\n" + context

    # The citation rule is said again last, with the real IDs. A small
    # model follows the end of a prompt best: with the rule only at the
    # top, 5 of 11 answers in the run of 29 November cited no tip.
    ids = ", ".join(f"[{tip['id']}]" for _, tip in passages)
    prompt = prompt + (
        f"\n\nQuestion: {question}\n"
        "Answer in plain English, at most 80 words. Give only advice and "
        "numbers that are in the tips. After each piece of advice write "
        f"the ID of its tip in square brackets. The only IDs are: {ids}."
    )
    if rules is not SYSTEM_RULES:
        # Left to itself the model reworded "taxable + gct - rebate" as
        # "adding up the taxable amount, GCT, rebate" (run of 2026-12-05).
        prompt = prompt + (
            " When a tip gives a formula, copy the formula and its "
            "\"On this bill\" figures word for word, with every + and - "
            "as written, then say in one sentence what the line is."
        )
    return prompt


def explain(question, passages, url, model, timeout, context=None):
    """Return (answer, error). Exactly one of the two is None."""
    if not passages:
        return None, "No tip in the library is relevant to that question."

    try:
        response = requests.post(
            url,
            json={
                "model": model,
                "prompt": build_prompt(question, passages, context),
                "stream": False
            },
            timeout=timeout
        )
        response.raise_for_status()
        return response.json()["response"].strip(), None
    except requests.RequestException as error:
        return None, f"The local model is not available ({error})."
    except (KeyError, ValueError) as error:
        return None, f"The model replied in an unexpected format ({error})."


def parse_yes_no(reply):
    """True for a reply that starts with "yes", False for "no", else None.

    Strict on purpose: "Yes." and "no" count, "I think so" does not.
    """
    words = re.findall(r"[a-z]+", reply.lower())
    if not words:
        return None
    if words[0] == "yes":
        return True
    if words[0] == "no":
        return False
    return None


def is_on_topic(question, url, model, timeout):
    """Ask the model whether the question is about electricity at home.

    Returns True, False, or None when there is no usable reply (Ollama is
    down, or the reply is not a clear yes or no). None must not block the
    answer: the caller falls back to the retrieval result, which has
    already passed the threshold and the topic gate.
    """
    try:
        response = requests.post(
            url,
            json={
                "model": model,
                "prompt": TOPIC_PROMPT.format(question=question),
                "stream": False,
                # One word is all that is wanted. temperature 0 gives the
                # same reply every time for the same question.
                "options": {"temperature": 0, "num_predict": 3}
            },
            timeout=timeout
        )
        response.raise_for_status()
        return parse_yes_no(response.json()["response"])
    except (requests.RequestException, KeyError, ValueError):
        return None


def names_the_topic(question, clear_words=None):
    """True when the question contains a word such as "electricity" or "JPS".

    Such a question is not sent to the model's topic check: see
    config.CLEAR_TOPIC_WORDS for why. It has already passed retrieval.
    """
    if clear_words is None:
        clear_words = config.CLEAR_TOPIC_WORDS
    wanted = set()
    for word in clear_words:
        wanted.update(content_words(word))
    return bool(content_words(question) & wanted)


def cited_ids(answer, passages):
    """Which of the retrieved tip IDs the answer actually cites."""
    cited = []
    for _, tip in passages:
        if tip["id"] in answer:
            cited.append(tip["id"])
    return cited


def invented_ids(answer, passages):
    """Tip-shaped IDs in the answer that were NOT in the retrieved passages.

    Used by the evaluation: this number must be zero.
    """
    allowed = {tip["id"] for _, tip in passages}
    found = set(re.findall(TIP_ID_PATTERN, answer))
    return sorted(found - allowed)


def _as_text(value):
    """20.0 -> "20", 0.5 -> "0.5", for messages."""
    if value == int(value):
        return str(int(value))
    return str(value)


def numbers_in(text):
    """The set of numbers in a piece of text, as floats.

    Tip IDs are removed first, so the 01 in TIP-AC-01 is not a number.
    J$1,500 gives 1500, 20% gives 20, and "20 to 22" or "20-22" gives
    20 and 22. "two hours" gives 2 (see SPELLED_NUMBER_PATTERN).
    """
    text = re.sub(TIP_ID_PATTERN, " ", text)
    text = re.sub(NAME_WITH_DIGIT_PATTERN, " ", text)
    found = set()
    for match in re.findall(NUMBER_PATTERN, text):
        found.add(float(match.replace(",", "")))
    for word in re.findall(SPELLED_NUMBER_PATTERN, text.lower()):
        found.add(float(NUMBER_WORDS[word]))
    return found


def source_text(question, passages, context=None):
    """Everything the model was given to work from, as one string.

    The tip text, the household context and the question. Not the tips'
    source lines: they are references, not advice.
    """
    parts = [question]
    for _, tip in passages:
        parts.append(tip["text"])
    if context:
        parts.append(context)
    return "\n".join(parts)


def unsupported_numbers(answer, sources):
    """Numbers in the answer that appear nowhere in the sources.

    sources is the string from source_text(). Numbered-list markers at
    the start of a line ("1. Set the...") are not figures, so they are
    removed first.
    """
    answer = re.sub(r"(?m)^\s*\d+[.)]\s+", " ", answer)
    allowed = numbers_in(sources)
    found = numbers_in(answer)
    return [_as_text(value) for value in sorted(found - allowed)]


def split_sentences(answer):
    """The answer cut into sentences and list items."""
    text = answer.replace("*", "")  # markdown bold, which the model likes
    sentences = []
    for piece in re.split(r"(?<=[.!?])\s+|\n+", text):
        piece = piece.strip(" -\t")
        if piece:
            sentences.append(piece)
    return sentences


def wording_support(sentence, source_words):
    """Share of the sentence's content words found in the sources.

    source_words should include ADVISOR_WORDS (weak_sentences() adds
    them). Returns None for a sentence with no content words, for
    example a line holding only a tip ID.
    """
    words = content_words(re.sub(TIP_ID_PATTERN, " ", sentence))
    if not words:
        return None
    return len(words & source_words) / len(words)


def weak_sentences(answer, sources, cutoff):
    """Sentences whose wording support is below the cut-off.

    Returns [(sentence, support)]. The "no advice" sentence is skipped:
    saying it has no advice is the rule being followed, not broken.
    """
    source_words = content_words(sources) | ADVISOR_WORDS
    weak = []
    for sentence in split_sentences(answer):
        if re.search(NO_ADVICE_PATTERN, sentence, re.IGNORECASE):
            continue
        support = wording_support(sentence, source_words)
        if support is not None and support < cutoff:
            weak.append((sentence, support))
    return weak


def check_answer(answer, question, passages, context=None,
                 cutoff=config.WORDING_SUPPORT_CUTOFF):
    """Every check on one model answer, as a small dictionary.

    "withheld_because" lists the hard failures in plain words. If it is
    empty the answer can be shown; "weak_sentences" then decides whether
    it is shown with a caution.
    """
    sources = source_text(question, passages, context)
    checks = {
        "cited": cited_ids(answer, passages),
        "invented": invented_ids(answer, passages),
        "unsupported_numbers": unsupported_numbers(answer, sources),
        "weak_sentences": weak_sentences(answer, sources, cutoff),
        "withheld_because": []
    }

    if not checks["cited"]:
        checks["withheld_because"].append(
            "it did not say which tip it was based on"
        )
    if checks["invented"]:
        checks["withheld_because"].append(
            "it named a tip that is not in the library"
        )
    if checks["unsupported_numbers"]:
        checks["withheld_because"].append(
            "it gave figures that are not in the tips ("
            + ", ".join(checks["unsupported_numbers"]) + ")"
        )
    return checks


def advise(question, passages, url, model, timeout, context=None):
    """The whole model path for one question, as a dictionary.

    declined_by is "retrieval" (no tip matched), "topic check" (the model
    said the question is not about electricity) or None. topic_check is
    the model's yes/no as True, False or None (no usable reply). It is
    also True, with topic_named True, when the question names the topic
    outright and the model was not asked.
    """
    result = {
        "declined_by": None,
        "topic_check": None,
        "topic_named": False,
        "attempts": 0,
        "answer": None,
        "error": None,
        "checks": None
    }
    if not passages:
        result["declined_by"] = "retrieval"
        return result

    # A bill entry is only retrieved for a question that shares its own
    # words with it (BillIndex in modules/retrieval.py), and the model's
    # yes/no check does not know that "GCT" or "IPP" is about the bill.
    # Asked anyway, it said no to "How is the total due worked out?" and
    # "Why is there a customer charge?" (run of 2026-12-05), so the stricter
    # gate in BillIndex stands in for it when the best match is a bill entry.
    about_the_bill = bill_lines.is_bill_entry(passages[0][1])
    if names_the_topic(question) or about_the_bill:
        result["topic_check"] = True
        result["topic_named"] = True
    else:
        result["topic_check"] = is_on_topic(question, url, model, timeout)
    if result["topic_check"] is False:
        result["declined_by"] = "topic check"
        return result
    # None means the check failed or the reply was not a clear yes or no.
    # That does not block the answer: the lexical result stands.

    # The model words the same question differently each time. If the first
    # answer fails a hard check it is asked once more, and the second answer
    # is used only if it passes; otherwise the first stands and is withheld.
    for attempt in range(1, config.ANSWER_ATTEMPTS + 1):
        answer, error = explain(
            question, passages, url, model, timeout, context
        )
        if not answer:
            if attempt == 1:
                result["error"] = error
            break
        checks = check_answer(answer, question, passages, context)
        if attempt == 1 or not checks["withheld_because"]:
            result["answer"] = answer
            result["checks"] = checks
            result["attempts"] = attempt
        if not checks["withheld_because"]:
            break
    return result


def is_available(url, timeout=3):
    """Quick check used to show the model status in the sidebar."""
    try:
        base = url.replace("/api/generate", "/api/tags")
        response = requests.get(base, timeout=timeout)
        return response.status_code == 200
    except requests.RequestException:
        return False
