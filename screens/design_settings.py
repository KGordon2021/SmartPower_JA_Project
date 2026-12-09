"""Island Daylight: the sizes you can change, all in one place.

How to use this file
--------------------
1. Change a number below. Sizes are in pixels (px): bigger number, bigger
   thing. Keep the number on its own; do not add "px".
2. Save the file.
3. Stop Streamlit (Ctrl+C) and start it again: streamlit run app.py

Nothing else needs changing: screens/look.py reads these numbers.
The colours and fonts are in .streamlit/config.toml.
"""

# ---- The quick way -------------------------------------------------------
# Makes EVERYTHING larger or smaller together: text, cards, bars, menu and
# the chat window. 1.0 is the design's size, 1.1 is 10% larger, 1.2 is 20%
# larger, 0.9 is 10% smaller. Try this first.
EVERYTHING_BIGGER = 1.3

# ---- The heading font ---------------------------------------------------
# The font of page titles, card titles, big numbers and the logo. Type the
# font's name exactly as Google Fonts writes it (fonts.google.com); it is
# loaded from there. Fonts that look like Times New Roman:
#   "Tinos"              - the closest match to Times New Roman
#   "Libre Baskerville"  - classic book serif, a little wider
#   "Playfair Display"   - elegant, high contrast, good for big titles
#   "Merriweather"       - sturdy, very readable on screens
#   "Lora"               - softer, friendly serif
#   "Source Serif 4"     - clean, modern serif
#   "PT Serif"           - plain and neat
#   "EB Garamond"        - old-style, delicate
# "Bricolage Grotesque" is the design's own (no serifs).
HEADING_FONT = "Libre Baskerville"

# ---- The page ----------------------------------------------------------------
PAGE_EDGE = 40            # space between the content and the window's sides
PAGE_TITLE = 42           # "Where your electricity goes", "Appliances", ...
PAGE_SUBTITLE = 15        # the line under each page title
CARD_TITLE = 24           # "What if", "Add an appliance", "Tips used", ...
CARD_SUBTITLE = 13        # the grey line under a card's title

# ---- The top menu bar ----------------------------------------------------
LOGO_TEXT = 21            # "SmartPower JA"
MENU_TEXT = 14            # Dashboard, Appliances, Inside your bill, ...
MENU_BAR_SPACE = 18       # space above and below the menu: the bar's height

# ---- The figure cards (Amount to pay, Used per month, ...) -------------
CARD_LABEL = 13           # "Used per month", "Current charges", ...
CARD_NUMBER = 28          # "232.7 kWh", "J$12,467.29", ...
SUN_CARD_NUMBER = 36      # the amount on the teal card with the sun
CARD_NOTE = 12            # the small line under a number

# ---- The chart on the Dashboard --------------------------------------
CHART_BAR_THICKNESS = 15  # how thick each bar is
CHART_TEXT = 13           # appliance names and numbers beside the bars

# ---- Tips and chat -----------------------------------------------------------
SAVING_TIP_TEXT = 16      # the tip in the mango "Saving tip for you" card
TIP_HEADLINE = 19         # "Refrigerator uses 38% of your electricity ..."
TIP_TEXT = 14             # the advice on each tip card
CHAT_TEXT = 15            # the messages in the floating chat window
