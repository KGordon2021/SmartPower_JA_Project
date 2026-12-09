"""Open every screen with the local model off. Needs no Ollama, no internet.

Run it after installing on a new computer:

    python tests/check_fresh_clone.py

It drives the real app headlessly: each screen must open without an
error, and the first example question on Ask the advisor must show its
saved answer. It prints one line per screen and ends with PASS or FAIL.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

import config  # noqa: E402
from modules import advisor  # noqa: E402

SCREENS = [
    "Dashboard", "Appliances", "Inside your bill", "Saving tips",
    "Ask the advisor"
]


def main():
    # The model is treated as off whether or not Ollama is running here:
    # the top bar's check says no, and any call goes to a closed port.
    advisor.is_available = lambda *args, **kwargs: False
    config.OLLAMA_URL = "http://localhost:9/api/generate"

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    app.run()
    passed = True

    for name in SCREENS:
        # The menu in the top bar is keyed "main_menu": choosing a screen
        # is setting that key, as a click on the menu does.
        app.session_state["main_menu"] = name
        app.run()
        title = app.title[0].value if app.title else "(no title)"
        problems = len(app.exception) + len(app.error)
        print(f"{name}: opened as '{title}', {problems} errors")
        passed = passed and problems == 0

    # Still on Ask the advisor: the first example has a saved answer.
    example = config.EXAMPLE_QUESTIONS[0]
    button = [b for b in app.button if b.label == example][0]
    button.click().run()
    saved = [c.value for c in app.caption if "Saved answer" in c.value]
    print(f"Saved answer shown for '{example}': {'yes' if saved else 'no'}")
    passed = passed and bool(saved) and not app.exception

    print("PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
