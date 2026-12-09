"""SmartPower JA - Household Energy Advisor.

Streamlit screen routing only.

All the real work is in modules/. Keeping this file thin is what the
project brief asks for, and it is how the SmartBudget JA app was laid out.
"""

import json
from pathlib import Path

import streamlit as st

import config
from modules import advisor
from modules.storage import DataFileError, load_json
from screens.add_appliances import show_appliances
from screens.dashboard import show_dashboard
from screens.tariff import (
    restore_saved_bill, show_metric_style, show_tariff
)
from screens.tips_screen import show_tips
from screens.advisor_screen import show_advisor
from screens.chat_widget import show_chat_widget
from screens import look

st.set_page_config(
    page_title="SmartPower JA",
    page_icon="zap",
    layout="wide",
    # The menu is in the top bar, so there is no sidebar to open.
    initial_sidebar_state="collapsed"
)

# The Island Daylight look, and the splash screen on the first visit.
# Drawn first, so the splash covers the page while the data and the
# model status load.
look.show_style()
look.show_splash()

DEFAULT_HOUSEHOLD = {
    "name": "New household (fictional)",
    "notes": "Fictional household. No real customer data.",
    "appliances": []
}


def stop_with_error(error):
    st.error(str(error))
    st.stop()


try:
    if "household" not in st.session_state:
        st.session_state.household = load_json(
            config.HOUSEHOLD_FILE, dict(DEFAULT_HOUSEHOLD)
        )
    if "tips" not in st.session_state:
        st.session_state.tips = load_json(config.TIPS_FILE, [])
        if not st.session_state.tips:
            stop_with_error(f"No tips found in {config.TIPS_FILE}.")
except DataFileError as error:
    stop_with_error(error)

# A browser refresh starts an empty session: bring the uploaded bill's
# values back before any screen reads them.
restore_saved_bill()
show_metric_style()

if "model_online" not in st.session_state:
    st.session_state.model_online = advisor.is_available(config.OLLAMA_URL)

MENU_ICONS = {
    "Dashboard": ":material/dashboard:",
    "Appliances": ":material/kitchen:",
    "Inside your bill": ":material/receipt_long:",
    "Saving tips": ":material/lightbulb:",
    "Ask the advisor": ":material/forum:"
}

# The status is looked up once per visit, because the look-up can take a
# few seconds when Ollama is off. The button looks again, for when Ollama
# was started or stopped after the app was opened. Its callback runs
# before the page is redrawn, so the status beside it is up to date.
def _check_model_again():
    st.session_state.model_online = advisor.is_available(config.OLLAMA_URL)


# The top bar: logo, the five screens, and the local model's status.
# It wraps onto more lines on a narrow window or a phone.
with st.container(
    key="topbar", horizontal=True, vertical_alignment="center", gap="small"
):
    st.html(look.brand(), width="content")
    menu = st.segmented_control(
        "Main menu",
        list(MENU_ICONS),
        default="Dashboard",
        # Always one screen chosen: clicking the open one does nothing.
        required=True,
        # Keyed, so the floating chat window can open Ask the advisor.
        key="main_menu",
        # Names only, as in the Island Daylight design.
        label_visibility="collapsed"
    )
    # Pushed to the right end of the bar (see screens/look.py).
    status = st.container(
        key="topbar_status", horizontal=True, vertical_alignment="center",
        gap="small", width="content"
    )
    status.html(
        look.model_status(st.session_state.model_online), width="content"
    )
    status.button(
        ":material/refresh:", on_click=_check_model_again, type="tertiary",
        key="check_model_again",
        help="Check the local model again. Use this after starting or "
             "stopping Ollama."
    )

look.banner()

try:
    if menu == "Dashboard":
        show_dashboard()
    elif menu == "Appliances":
        show_appliances()
    elif menu == "Inside your bill":
        show_tariff()
    elif menu == "Saving tips":
        show_tips()
    elif menu == "Ask the advisor":
        show_advisor()
    # The floating chat button, on every screen.
    show_chat_widget()
except DataFileError as error:
    stop_with_error(error)

look.footer(
    "SmartPower JA · Household Energy Advisor · Project F · Group 12 · "
    "Amber National AI Lab · Smart Caribbean Utilities. "
    "Research prototype. Estimates are guides, not bills. "
    + config.TARIFF_SOURCE_SHORT
)
