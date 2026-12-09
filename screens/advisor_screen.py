"""Ask the advisor: retrieval first, then a local model words the answer.

Every check on the model's answer lives in modules/advisor.py, so that
tests/check_citations.py measures the same code. This screen only decides
what to show for each outcome.
"""

import streamlit as st

import config
from modules import advisor, bill_lines, saved
from modules.retrieval import BillIndex, TipIndex, merge
from screens import look
from screens.tariff import bill_caption, bill_entries, billed_kwh

# How many questions the shared chat history keeps.
HISTORY_LIMIT = 20


@st.cache_resource(show_spinner=False)
def _index(tip_count):
    # tip_count is only here so the cache refreshes if the library changes.
    return TipIndex(st.session_state.tips)


def _answer(question, use_model):
    """Everything the screen shows for one question, as a dictionary."""
    index = _index(len(st.session_state.tips))
    passages = index.search(question, config.DECLINE_THRESHOLD, limit=3)
    # The Inside your bill lines and fixed values, with this bill's own
    # figures. Built for each question: they change with the bill.
    bill_matches = BillIndex(bill_entries()).search(
        question, config.BILL_DECLINE_THRESHOLD, limit=3
    )
    passages = merge(passages, bill_matches, limit=3)
    result = {
        "question": question,
        "passages": passages,
        "declined_by": None,
        "answer": None,
        "error": None,
        "checks": None
    }
    if not passages:
        result["declined_by"] = "retrieval"
    elif use_model:
        # The same household figures as the other screens. With a bill
        # loaded they change, so an answer saved for the demo household's
        # own figures no longer matches and is not used.
        context = advisor.household_context(
            st.session_state.household["appliances"], billed_kwh()
        )
        hit = saved.saved_answer(
            _saved_explanations(), question, passages, context
        )
        if hit and not st.session_state.get("model_online", False):
            # The model was off at start-up: do not wait on a refused
            # connection, use the answer saved for this question.
            _use_saved(result, hit)
            return result

        with st.spinner("Asking the local model..."):
            result.update(advisor.advise(
                question,
                passages,
                config.OLLAMA_URL,
                config.OLLAMA_MODEL,
                config.OLLAMA_TIMEOUT,
                context=context
            ))
        # What the call just showed about the model is newer than the
        # look-up made when the app was opened, so the sidebar follows it.
        if result["answer"]:
            st.session_state.model_online = True
        elif result["error"] and "not available" in result["error"]:
            st.session_state.model_online = False
        if hit and result["error"]:
            # The model went away after start-up. The saved answer still
            # fits this question, tips and household, so use it.
            _use_saved(result, hit)
    return result


def ask(question, use_model):
    """Answer a question and keep it as the advisor's current result.

    The Ask the advisor screen and the floating chat window both ask
    through here, so they share one result and one history.
    """
    result = _answer(question, use_model)
    st.session_state.advisor_result = result
    history = st.session_state.setdefault("advisor_history", [])
    history.append(result)
    # Keep the chat short: only the latest questions are shown anyway.
    del history[:-HISTORY_LIMIT]
    return result


def use_model_default():
    """The model switch's setting, shared by the screen and the chat window.

    On when the model is running, or when saved answers can stand in for
    it, so the example questions work in a demo with Ollama off.
    """
    # Not a widget key: Streamlit forgets a widget's value on any screen
    # that does not draw it, and this setting must outlive a menu change.
    if "advisor_model_choice" not in st.session_state:
        st.session_state.advisor_model_choice = (
            st.session_state.get("model_online", False)
            or bool(_saved_explanations())
        )
    return st.session_state.advisor_model_choice


def _saved_explanations():
    """The saved answers, read once per visit. None if there are none."""
    if "saved_explanations" not in st.session_state:
        st.session_state.saved_explanations = saved.load_saved(
            config.SAVED_EXPLANATIONS_FILE
        )
    return st.session_state.saved_explanations


def _use_saved(result, hit):
    result["answer"] = hit["answer"]
    result["checks"] = hit["checks"]
    result["error"] = None
    result["saved"] = hit


def _use_example(question):
    # Put the example in the question box and ask it straight away.
    st.session_state.advisor_question = question
    st.session_state.advisor_ask_now = True


def _plain_dollars(text):
    # Two bare dollar signs in one piece of Streamlit text are read as a
    # maths formula, and a bill line has several: J$831.00 + J$603.54.
    return text.replace("\\$", "$").replace("$", "\\$")


def _show_tip(place, score, tip, delay=0.0):
    """One tip as a card, as the design: its category, the text, then its
    ID and match score."""
    place.html(look.tip_card_html(
        tip["category"], tip["id"], tip["text"], delay=delay, small=True,
        footer=f"{tip['id']} · match score {score:.2f}"
    ))


def _show_result(result):
    # The question as a chat bubble; the answer below it is the reply.
    look.question_bubble(result["question"])

    # The same message whether retrieval found no tip or the model's
    # topic check said the question is not about electricity.
    if result.get("declined_by"):
        st.warning(
            "No tip in the library and no line on Inside your bill covers "
            "that question, so the advisor will not answer it. Try asking "
            "about an appliance or a bill line, or pass the question to a "
            "person."
        )
        return

    passages = result["passages"]
    checks = result.get("checks")
    if result["error"]:
        # The error ends with the technical cause in brackets, for example
        # "(HTTPConnectionPool(host='localhost', port=11434): ...)". That
        # part is left off the screen: it means nothing to the user.
        reason = result["error"].split(" (")[0].rstrip(".")
        st.warning(f"{reason}. Showing the retrieved tips instead.")
    elif checks and checks["withheld_because"]:
        # A hard failure: the wording is not shown at all, only the tips.
        st.warning(
            "The model's answer was withheld because "
            + " and ".join(checks["withheld_because"])
            + ". The tips are shown below exactly as written."
        )
    elif result["answer"]:
        with st.container(border=True, key="card_answer"):
            st.write(_plain_dollars(result["answer"]))
        if result.get("saved"):
            st.caption(saved.caption(result["saved"]))
        if checks and checks["weak_sentences"]:
            st.warning(
                "Part of this wording is not backed by the tips. "
                "Rely on the tips below."
            )

    about_bill = any(bill_lines.is_bill_entry(tip) for _, tip in passages)
    if about_bill and result["answer"] and not (
            checks and checks["withheld_because"]):
        # The checks catch a wrong figure or a missing citation, not a
        # wrong word: the model has written "add" where the formula says
        # "-". The entries below are the app's own text and calculation.
        st.caption(
            "The wording above is the local model's. The formula and "
            "figures in the boxes below are the app's own, as on Inside "
            "your bill: if the two differ, the boxes are right."
        )

    look.section_title(
        st, "Bill lines and tips used" if about_bill else "Tips used"
    )
    for position, (column, (score, tip)) in enumerate(
            zip(st.columns(len(passages)), passages)):
        _show_tip(column, score, tip, 0.5 + position * 0.1)

    # Where each of those tips comes from. One line if they share a source.
    sources = sorted({tip["source"] for _, tip in passages})
    if len(sources) == 1:
        st.caption(f"Source: {sources[0]}")
    else:
        for _, tip in passages:
            st.caption(f"Source of {tip['id']}: {tip['source']}")


def show_advisor():
    st.title("Ask the advisor")
    st.write(
        "Ask about saving electricity, or about a line, formula or fixed "
        "value on Inside your bill. The answer is built only from the tips "
        "library and the Inside your bill tables, and what it used is "
        "shown underneath."
    )
    from_bill = bill_caption(st.session_state.household["appliances"])

    # As the design: the question, the model switch and the examples
    # together in one white card.
    card = st.container(border=True, key="card_ask")
    with card, st.form("ask_advisor", border=False):
        column1, column2 = st.columns([6, 1], vertical_alignment="bottom")
        question = column1.text_input(
            "Your question",
            key="advisor_question",
            placeholder="How can I cut my air conditioner bill?"
        )
        asked = column2.form_submit_button(
            "Ask", width="stretch", type="primary"
        )

    # Kept in session state, so the floating chat window uses the same
    # setting.
    options = card.container(horizontal=True, vertical_alignment="center",
                             gap="medium", key="ask_options")
    use_model = options.toggle(
        "Let the local model word the answer",
        value=use_model_default(),
        help=(
            "Off means retrieval only: the matching tips are shown exactly "
            "as written. The app works either way."
        )
    )

    st.session_state.advisor_model_choice = use_model

    options.caption("Or try:", width="content")
    for example in config.EXAMPLE_QUESTIONS:
        options.button(
            example, width="content", on_click=_use_example, args=(example,)
        )

    if st.session_state.pop("advisor_ask_now", False):
        asked = True

    if asked:
        if question.strip():
            # Kept so the answer stays on screen when the page reruns,
            # for example when the switch above is flipped.
            ask(question.strip(), use_model)
        else:
            st.session_state.pop("advisor_result", None)
            st.info("Type a question first.")

    result = st.session_state.get("advisor_result")
    if result:
        _show_result(result)
    # Where the units being shared out come from.
    if from_bill:
        st.caption(from_bill)
