"""The floating chat button, fixed to the lower right of every screen.

It is a second way into Ask the advisor, not a second chat: questions go
through advisor_screen.ask(), so the window and the screen share one
answer, one history and one model setting. The window shows a short
version of each answer; the sources stay on the Ask the advisor screen.
"""

import html

import streamlit as st

from modules import bill_lines
from screens.advisor_screen import ask, use_model_default

# Two questions to start with, as small chips under the conversation.
SUGGESTIONS = ("What is the fuel charge?", "Which bulbs should I buy?")

# Placed with CSS, which Streamlit has no setting for. Every rule is
# scoped to this widget's own key, so no other part of the app changes.
# The colours are Island Daylight's sea teal (see screens/look.py), and
# the button bobs gently unless the device asks for reduced motion.
_STYLE = """
<style>
.st-key-floating_chat {
    position: fixed;
    right: 1.5rem;
    bottom: 1.5rem;
    width: auto !important;
    z-index: 1000100;
    animation: sp-bob 3.5s ease-in-out infinite;
}
.st-key-floating_chat [data-testid="stPopover"] button {
    height: 3.5rem;
    min-height: 3.5rem;
    padding: 0 1.25rem 0 1rem;
    border-radius: 999px;
    border: none;
    background: #0F5C63;
    color: #fff;
    font-weight: 600;
    box-shadow: 0 10px 24px rgba(15, 92, 99, 0.3);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.st-key-floating_chat [data-testid="stPopover"] button:hover,
.st-key-floating_chat [data-testid="stPopover"] button:focus {
    transform: translateY(-2px);
    box-shadow: 0 14px 28px rgba(15, 92, 99, 0.35);
    color: #fff;
    background: #0F5C63;
}
/* No dropdown arrow on the chat button. */
.st-key-floating_chat [data-testid="stPopover"] button
    div[aria-hidden="true"]:has([data-testid="stIconMaterial"]) {
    display: none;
}
div[data-testid="stPopoverBody"]:has(.st-key-floating_chat_window) {
    width: min(380px, calc(100vw - 2rem));
    max-width: calc(100vw - 2rem);
    padding: 0 !important;
    border-radius: 24px;
    border: none;
    overflow: hidden;
    box-shadow: 0 24px 60px rgba(18, 48, 47, 0.22);
    /* Fade only: the window is placed with a transform of its own. */
    animation: sp-fade 0.3s ease-out both;
}
@keyframes sp-fade {from {opacity: 0;} to {opacity: 1;}}
.st-key-floating_chat_window {gap: 0 !important;}
/* The teal head, with the sun avatar. */
.sp-chat-head {background: #0F5C63; color: #FFFFFF; padding: 16px 18px;
    display: flex; align-items: center; gap: 12px;}
.sp-chat-head .sp-logo {width: 36px; height: 36px; background-size: 18px;}
.sp-chat-head b {display: block; font-family: var(--sp-heading-font);
    font-weight: 800; font-size: 17px;}
.sp-chat-head span {font-size: 12px; opacity: .85;}
/* The conversation, on sand. */
.st-key-chat_messages {background: #FBF7EF; padding: 16px !important; gap: 10px !important;}
.sp-bubbles {display: flex; flex-direction: column; gap: 10px;}
.sp-me {align-self: flex-end; max-width: 80%; background: #0F5C63; color: #FFFFFF;
    border-radius: 16px 16px 4px 16px; padding: 10px 12px; font-size: var(--sp-chat-text, 13px); line-height: 1.45;
    animation: sp-up .3s ease-out both;}
.sp-bot {align-self: flex-start; max-width: 88%; background: #FFFFFF; border: 1px solid #EDE5D6;
    border-radius: 16px 16px 16px 4px; padding: 10px 12px; font-size: var(--sp-chat-text, 13px); line-height: 1.5;
    white-space: pre-line; animation: sp-up .3s ease-out .1s both;}
.sp-bot .sp-cite {margin-left: 2px; white-space: nowrap;}
/* Suggestions as small outlined chips. */
.st-key-chat_chips {flex-wrap: wrap; gap: 6px !important;}
.st-key-chat_chips button {min-height: 0; height: auto; padding: 6px 10px; border-radius: 999px;
    border: 1px solid #D9CDB6; background: transparent; color: #4A5A5B;}
.st-key-chat_chips button p {font-size: 12px;}
.st-key-chat_chips button:hover {border-color: #0F5C63; color: #0F5C63;}
/* The question box: a pill, and a round mango send button. */
.st-key-floating_chat_window [data-testid="stForm"] {padding: 12px; border-top: 1px solid #EDE5D6;}
.st-key-floating_chat_window [data-testid="stTextInputRootElement"],
.st-key-floating_chat_window [data-testid="stTextInputRootElement"] > div {
    height: 44px; border-radius: 999px !important; background: #FFFFFF !important;
    border-color: #D9CDB6 !important;}
.st-key-floating_chat_window [data-testid="stTextInputRootElement"] input {padding: 0 16px;
    background: transparent !important;}
.st-key-floating_chat_window [data-testid="stFormSubmitButton"] button {
    width: 44px; height: 44px; min-height: 44px; padding: 0; border-radius: 50%;
    border: 0; background: #F59E2B; color: #FFFFFF;}
.st-key-floating_chat_window [data-testid="stFormSubmitButton"] button:hover {
    background: #E08A17; color: #FFFFFF;}
.st-key-chat_links {padding: 0 12px 10px;}
.st-key-chat_links button p {font-size: 12px;}
@media (prefers-reduced-motion: reduce) {
    .st-key-floating_chat {animation: none;}
}
</style>
"""


def _go_to_advisor():
    st.session_state.main_menu = "Ask the advisor"


def _clear_history():
    st.session_state.advisor_history = []
    st.session_state.pop("advisor_result", None)


def _short_reply(result):
    """The advisor's reply to one question, in a few lines of text."""
    if result.get("declined_by"):
        return (
            "No tip in the library and no line on Inside your bill covers "
            "that question. Try asking about an appliance or a bill line."
        )
    checks = result.get("checks") or {}
    if result.get("answer") and not checks.get("withheld_because"):
        return result["answer"]
    # Retrieval only, or the model's wording was not used: the best
    # matching tip, exactly as written.
    _, tip = result["passages"][0]
    return tip["text"]


def _bubbles(result):
    """One question and its short reply, as two chat bubbles."""
    reply = html.escape(_short_reply(result))
    passages = result.get("passages") or []
    if passages and not result.get("declined_by"):
        reply += " " + " ".join(
            f'<span class="sp-cite">'
            f'{html.escape(tip["id"] if not bill_lines.is_bill_entry(tip) else "bill line")}'
            f'</span>'
            for _, tip in passages
        )
    return (f'<div class="sp-me">{html.escape(result["question"])}</div>'
            f'<div class="sp-bot">{reply}</div>')


def _suggest(question):
    st.session_state.chat_pending = question


def show_chat_widget():
    """Draw the button, and the chat window it opens. Call once per page."""
    st.html(_STYLE)
    with st.container(key="floating_chat"):
        with st.popover(
            ":material/chat: Ask the advisor", help="Chat with the advisor"
        ):
            with st.container(key="floating_chat_window"):
                st.html(
                    '<div class="sp-chat-head"><div class="sp-logo"></div>'
                    '<div><b>Ask the advisor</b><span>Same conversation as '
                    'the Ask the advisor screen</span></div></div>'
                )
                history = st.session_state.get("advisor_history", [])
                messages = st.container(
                    height=300, border=False, key="chat_messages"
                )
                with messages:
                    talk = "".join(_bubbles(result) for result in history)
                    if not talk:
                        talk = ('<div class="sp-bot">Ask about saving '
                                'electricity, or about a line on Inside your '
                                'bill.</div>')
                    st.html(f'<div class="sp-bubbles">{talk}</div>')
                    chips = st.container(horizontal=True, key="chat_chips")
                    for example in SUGGESTIONS:
                        chips.button(example, on_click=_suggest,
                                     args=(example,), key=f"chip_{example}")

                with st.form(
                    "floating_chat_form", border=False, clear_on_submit=True
                ):
                    # A horizontal container, not columns: columns stack
                    # one under the other on a phone.
                    row = st.container(
                        horizontal=True, vertical_alignment="center"
                    )
                    question = row.text_input(
                        "Your question",
                        key="floating_chat_question",
                        placeholder="Ask about your bill or saving power",
                        label_visibility="collapsed",
                        width="stretch"
                    )
                    sent = row.form_submit_button(
                        ":material/arrow_forward:", help="Send"
                    )

                row = st.container(horizontal=True, key="chat_links")
                row.button(
                    "Full answer", on_click=_go_to_advisor,
                    type="tertiary", icon=":material/open_in_new:",
                    help="Open Ask the advisor, with the sources"
                )
                row.button(
                    "Clear chat", on_click=_clear_history,
                    type="tertiary", icon=":material/delete:",
                    disabled=not history
                )

                pending = st.session_state.pop("chat_pending", None)
                if sent and question.strip():
                    pending = question.strip()
                if pending:
                    ask(pending, use_model_default())
                    # Draw the page again, so the Ask the advisor screen
                    # (drawn before this window) shows the new answer too.
                    st.rerun()
