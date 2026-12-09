"""The Island Daylight look: shared styles, splash screen, top bar and cards.

To change sizes, use screens/design_settings.py, not this file: it has
every size with a plain name. The colours and fonts themselves are in
.streamlit/config.toml. This file
holds what the theme has no setting for: card shadows, the gentle
animations, the splash screen, the top menu and the sun card. It changes
how the app looks, never what it calculates or which features it has.

Every animation is switched off for anyone whose device asks for reduced
motion.
"""

import html
from urllib.parse import quote

import streamlit as st

import config
from screens import design_settings

TEAL = "#0F5C63"
MANGO = "#F59E2B"
HIBISCUS = "#D9466F"
SAND = "#FBF7EF"
INK = "#12302F"

# Bar colours on the Dashboard chart: the largest user in hibiscus, the
# next in mango, the rest in teal.
BAR_COLOURS = (HIBISCUS, MANGO)

# Pictures are drawn as CSS backgrounds: st.html removes inline SVG.
def _svg_url(svg):
    return "url(\"data:image/svg+xml;utf8," + quote(svg) + "\")"


_BULB = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="#FFFFFF" stroke-width="2.4"><path d="M9 18h6M10 22h4M12 2a7 7 '
    '0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/></svg>'
)

_RECEIPT = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="#F59E2B" stroke-width="2"><path d="M5 2h14v20l-3-2-2 2-2-2-2 2'
    '-2-2-3 2zM9 7h6M9 11h6M9 15h4"/></svg>'
)

_BOLT = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="#FFFFFF" stroke-width="2.4" stroke-linejoin="round">'
    '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>'
)


def _rays(colour):
    return _svg_url(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" '
        f'fill="none" stroke="{colour}" stroke-width="9" '
        'stroke-linecap="round"><path d="M100 8v26M100 166v26M8 100h26'
        'M166 100h26M35 35l18 18M147 147l18 18M35 165l18-18M147 53l18-18"/>'
        '</svg>'
    )


_STYLE = """
<style>
@keyframes sp-up {from {opacity: 0; transform: translateY(10px);} to {opacity: 1; transform: none;}}
@keyframes sp-spin {to {transform: rotate(360deg);}}
@keyframes sp-glow {0%, 100% {box-shadow: 0 0 0 0 rgba(245,158,43,.5);} 50% {box-shadow: 0 0 0 12px rgba(245,158,43,0);}}
@keyframes sp-ping {0% {box-shadow: 0 0 0 0 rgba(47,143,70,.55);} 70%, 100% {box-shadow: 0 0 0 7px rgba(47,143,70,0);}}
@keyframes sp-bob {0%, 100% {transform: translateY(0);} 50% {transform: translateY(-4px);}}
@keyframes sp-grow {from {transform: scaleX(0);} to {transform: scaleX(1);}}

/* Room at the top for the menu bar; no sidebar. */
/* The page frame is set in the "Page frame" block further down. */
[data-testid="stMetricValue"] {font-family: var(--sp-heading-font); font-weight: 800;}
[data-testid="stMetric"] [data-testid="stMetricValue"] {font-size: clamp(1.1rem, 13cqw, 2rem);}
[data-testid="stPlotlyChart"] {background: #FFFFFF; border-radius: 22px; overflow: hidden;
    box-shadow: 0 6px 20px rgba(60,40,10,.06);}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display: none;}

h1 {letter-spacing: -0.02em; color: #12302F;}
h2, h3 {color: #12302F;}

/* Cards: metric tiles, bordered containers and expanders are white with
   a soft shadow, and fade up as a screen opens. */
[data-testid="stMetric"] {
    background: #FFFFFF; border-radius: 22px; padding: 18px 20px;
    box-shadow: 0 6px 20px rgba(60,40,10,.06);
    animation: sp-up .5s ease-out both;
    transition: transform .15s, box-shadow .15s;
}
[data-testid="stMetric"]:hover, .sp-card:hover {
    transform: translateY(-2px); box-shadow: 0 10px 22px rgba(15,92,99,.16);
}
[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {animation-delay: .08s;}
[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {animation-delay: .16s;}
[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {animation-delay: .24s;}
/* Bordered containers keyed "card_..." (tips and answers). */
[class*="st-key-card_"] {
    background: #FFFFFF; border: none !important; border-radius: 22px !important;
    box-shadow: 0 6px 20px rgba(60,40,10,.06);
    animation: sp-up .5s ease-out both;
    transition: transform .15s, box-shadow .15s;
}
[class*="st-key-card_"]:hover {transform: translateY(-2px); box-shadow: 0 10px 22px rgba(15,92,99,.16);}
.st-key-card_whatif:hover {transform: none;}  /* holds still under the slider */
.st-key-card_whatif {margin-top: 4px;}
[data-testid="stColumn"]:nth-child(2) [class*="st-key-card_"] {animation-delay: .1s;}
[data-testid="stColumn"]:nth-child(3) [class*="st-key-card_"] {animation-delay: .2s;}
[class*="st-key-card_"] > [data-testid="stElementContainer"]:first-child [data-testid="stCaptionContainer"] p {
    display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: .04em;
    color: #9A5B05; background: #FFF7E8; padding: 3px 10px; border-radius: 999px;
}
[data-testid="stExpander"] details {
    background: #FFFFFF; border: none; border-radius: 16px;
    box-shadow: 0 4px 14px rgba(60,40,10,.05);
}
[data-testid="stAlert"] > div {border-radius: 16px;}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {animation: sp-up .6s ease-out .2s both;}

/* Chart bars grow in from the left, one after another. */
[data-testid="stPlotlyChart"] .bars .point path {
    transform-box: fill-box; transform-origin: left center;
    animation: sp-grow .9s cubic-bezier(.2,.8,.2,1) both;
}
[data-testid="stPlotlyChart"] .bars .point:nth-last-child(1) path {animation-delay: .25s;}
[data-testid="stPlotlyChart"] .bars .point:nth-last-child(2) path {animation-delay: .32s;}
[data-testid="stPlotlyChart"] .bars .point:nth-last-child(3) path {animation-delay: .39s;}
[data-testid="stPlotlyChart"] .bars .point:nth-last-child(4) path {animation-delay: .46s;}
[data-testid="stPlotlyChart"] .bars .point:nth-last-child(n+5) path {animation-delay: .53s;}

/* The bill uploader: a dashed mango drop area and an "Add your bill"
   button with a plus, in place of Streamlit's plain "Upload". */
[data-testid="stFileUploaderDropzone"] {
    background: #FFFFFF; border: 2px dashed #F7C873; border-radius: 22px;
}
[data-testid="stFileUploaderDropzone"] button {
    font-size: 0; background: #0F5C63; border: 0; color: #FFFFFF;
    padding: 0.5rem 1.2rem 0.5rem 0.6rem; gap: 0;
    transition: transform .15s, box-shadow .15s;
}
[data-testid="stFileUploaderDropzone"] button:hover {
    color: #FFFFFF; transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(15,92,99,.25);
}
[data-testid="stFileUploaderDropzone"] button > * {display: none;}
[data-testid="stFileUploaderDropzone"] button::before {
    content: "+"; display: inline-flex; align-items: center; justify-content: center;
    width: 24px; height: 24px; margin-right: 8px; border-radius: 50%;
    background: #F59E2B; color: #FFFFFF; font: 700 18px/1 Inter, sans-serif;
}
[data-testid="stFileUploaderDropzone"] button::after {
    content: "Add your bill"; font: 600 14px Inter, sans-serif;
}

/* The top bar: logo, menu and model status. */
.st-key-topbar {
    background: #FFFFFF; border-radius: 22px; padding: 10px 16px;
    box-shadow: 0 6px 20px rgba(60,40,10,.06);
}
.st-key-topbar {flex-wrap: wrap;}
.st-key-topbar_status, [data-testid="stLayoutWrapper"]:has(> .st-key-topbar_status),
[data-testid="stElementContainer"]:has(> .st-key-topbar_status) {margin-left: auto;}
.st-key-main_menu button {border: 0; font-weight: 500; color: #4A5A5B;
    padding: 0.4rem 0.8rem; font-size: 0.9rem; transition: background .2s;}
.st-key-main_menu button[aria-checked="true"] {background: #0F5C63 !important; color: #FFFFFF !important;}
.st-key-main_menu button[aria-checked="true"] * {color: #FFFFFF;}
.st-key-main_menu button[aria-checked="false"]:hover {background: #F3EEE3;}
.st-key-main_menu [data-testid="stButtonGroup"] > div {gap: 4px; border: 0; flex-wrap: wrap;}
.st-key-main_menu, .st-key-main_menu [data-testid="stButtonGroup"] {max-width: 100%;}
.st-key-main_menu [data-testid="stButtonGroup"] > div > * {border-radius: 999px !important; border: 0 !important;}

.sp-brand {display: flex; align-items: center; gap: 10px; white-space: nowrap;}
.sp-logo {width: 38px; height: 38px; border-radius: 50%; background: #F59E2B @BOLT@ center / 20px no-repeat;
    display: flex; align-items: center; justify-content: center; flex: none;}
.sp-name {font-family: var(--sp-heading-font); font-weight: 800;
    font-size: var(--sp-logo-text); color: #0F5C63;}
.sp-status {display: inline-flex; align-items: center; gap: 8px; font-size: 12px;
    padding: 7px 12px; border-radius: 999px; white-space: nowrap;}
.sp-status.on {color: #2F6B3A; background: #E6F3E4;}
.sp-status.off {color: #6B5A2E; background: #FDEFD6;}
.sp-dot {width: 8px; height: 8px; border-radius: 50%; flex: none;}
.sp-status.on .sp-dot {background: #2F8F46; animation: sp-ping 2s infinite;}
.sp-status.off .sp-dot {background: #C97A1E;}
.sp-banner {display: inline-block; font-size: 12px; color: #8A6A2E; background: #FDEFD6;
    padding: 5px 12px; border-radius: 999px;}

/* The saving tip card on the Dashboard. */
.sp-tip {background: #FFF7E8; border: 1px solid #F7DFB2; border-radius: 22px; padding: 20px 22px;
    animation: sp-up .5s ease-out .3s both;}
.sp-tip .sp-tip-head {display: flex; align-items: center; gap: 8px; font-size: 13px;
    font-weight: 600; color: #9A5B05;}
.sp-tip .sp-bulb {width: 26px; height: 26px; border-radius: 50%; flex: none;
    background: #F59E2B @BULB@ center / 14px no-repeat; animation: sp-glow 3.2s ease-in-out infinite;}
.sp-tip p {margin: 10px 0 8px; font-size: var(--sp-saving-tip); line-height: 1.5; font-weight: 500; color: #1D2B2C;}
.sp-tip .sp-why {font-size: 12px; color: #7A6A4E;}
.sp-section-title {font-family: var(--sp-heading-font); font-weight: 800;
    font-size: 1.35rem; color: #12302F; margin: 0;}


/* Tables drawn as rounded rows (Dashboard, Appliances, Inside your bill). */
.st-key-card_table:hover, .st-key-card_addform:hover, .st-key-card_inputs:hover,
.st-key-card_lines:hover {transform: none;}
[class*="st-key-row_"] {
    background: #FBF7EF; border-radius: 14px; padding: 4px 14px;
    transition: background .15s, transform .15s; animation: sp-up .4s ease-out both;
}
[class*="st-key-row_"]:hover {background: #F3EEE3;}
[class*="st-key-row_"] [data-testid="stMarkdownContainer"] {margin-bottom: 0;}
[class*="st-key-row_"] [data-testid="stMarkdownContainer"] p {margin: 0;}
[class*="st-key-row_"] [data-testid="stNumberInput"] input {height: 2.1rem; background: #FFFFFF;}
[class*="st-key-row_"] [data-testid="stNumberInput"] button {height: 2.1rem;}
.st-key-row_total {background: #0F5C63; color: #FFFFFF; font-weight: 600;}
.st-key-row_total:hover {background: #0F5C63;}
.st-key-row_total * {color: #FFFFFF;}
.sp-head {display: flex; gap: 1rem; padding: 0 14px; font-size: 12px; color: #6B7778;}
.sp-num {text-align: right; font-variant-numeric: tabular-nums;}
.sp-strong {font-weight: 600; color: #0F5C63;}
.sp-lines {display: flex; flex-direction: column; gap: 6px;}
.sp-line {display: grid; grid-template-columns: 36px minmax(120px, 1.2fr) minmax(0, 3fr) minmax(110px, 1fr);
    gap: 12px; align-items: center; padding: 10px 14px; border-radius: 12px; background: #FBF7EF; font-size: 13.5px;}
.sp-line:nth-child(even) {background: #FFFFFF; border: 1px solid #F3EEE3;}
.sp-line.key {background: #E3EFEF; font-weight: 700;}
.sp-line.head {background: transparent; border: 0; color: #6B7778; font-size: 12px; padding-bottom: 0;}
.sp-line .sp-step {color: #9AA5A4; font-size: 12px;}
.sp-line code {background: transparent; color: #4A5A5B; font-size: 12.5px; white-space: normal;}
@media (max-width: 640px) {
    .sp-line {grid-template-columns: 1fr auto; }
    .sp-line .sp-step, .sp-line code {display: none;}
}

.st-key-remove_selected button:not(:disabled) {color: #B0284F; border-color: #D9466F;}

/* The bill card, once a bill has been read. */
.sp-bill {display: flex; gap: 16px; align-items: center; background: #0F5C63; color: #FFFFFF;
    border-radius: 22px; padding: 18px 22px; animation: sp-up .5s ease-out both;}
.sp-bill .sp-receipt {width: 50px; height: 50px; border-radius: 16px; flex: none;
    background: rgba(255,255,255,.12) @RECEIPT@ center / 26px no-repeat;}
.sp-bill b {font-size: 16px;}
.sp-bill span {opacity: .88; font-size: 14px; line-height: 1.5;}

/* Ask the advisor: the question and answer as chat bubbles. */
.sp-ask {display: flex; justify-content: flex-end;}
.sp-ask div {max-width: 70%; background: #0F5C63; color: #FFFFFF; border-radius: 20px 20px 4px 20px;
    padding: 12px 18px; font-size: 15px; animation: sp-up .4s ease-out both;}
.st-key-card_answer {border-radius: 20px 20px 20px 4px !important; margin-left: 52px; position: relative;}
.st-key-card_answer::before {content: ""; position: absolute; left: -52px; top: 0; width: 40px; height: 40px;
    border-radius: 50%; background: #F59E2B @BOLT@ center / 18px no-repeat;
    animation: sp-glow 3.2s ease-in-out infinite;}
.st-key-card_answer:hover {transform: none;}


/* ---- Dashboard, laid out as the design ---- */
/* Cards in one row share one height, so their edges line up. */
.sp-tile, .sp-sun-card {box-sizing: border-box; min-height: 112px; height: 100%;}
.sp-tile {background: #FFFFFF; border-radius: 22px; padding: 18px 20px;
    box-shadow: 0 6px 20px rgba(60,40,10,.06); animation: sp-up .5s ease-out both;}
.sp-tile.pink {background: #FFF4F6; box-shadow: none;}
.sp-tile .sp-label {font-size: var(--sp-card-label); color: #6B7778;}
.sp-tile .sp-value {font-family: var(--sp-heading-font); font-weight: 800;
    font-size: var(--sp-card-number); color: #12302F; margin-top: 4px; line-height: 1.2;
    overflow-wrap: anywhere;}
.sp-tile.pink .sp-value {color: #B0284F;}
.sp-tile .sp-note {font-size: var(--sp-card-note); color: #6B7778; margin-top: 4px;}
.sp-tile.pink .sp-note {color: #8C3A52;}
[data-testid="stColumn"]:has(.sp-tile, .sp-sun-card) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sp-tile, .sp-sun-card) [data-testid="stHtml"] {height: 100%;}

.sp-chart {background: #FFFFFF; border-radius: 22px; padding: 22px 24px;
    box-shadow: 0 6px 20px rgba(60,40,10,.06); animation: sp-up .5s ease-out .3s both;}
.sp-chart h3 {margin: 0; padding: 0; font-family: var(--sp-heading-font);
    font-weight: 800; font-size: var(--sp-card-title) !important; line-height: 1.25; color: #12302F;}
.sp-chart .sp-sub {font-size: var(--sp-card-subtitle); color: #6B7778; margin: 2px 0 14px;}
.sp-bar {display: grid; grid-template-columns: minmax(90px, 140px) 1fr 52px; gap: 10px;
    align-items: center; margin: 0 0 11px;}
.sp-bar span {font-size: var(--sp-chart-text);}
.sp-bar .sp-track {height: var(--sp-bar); border-radius: 6px; background: #F3EEE3; overflow: hidden;}
.sp-bar .sp-fillbar {height: var(--sp-bar); border-radius: 6px; transform-origin: left;
    animation: sp-grow .9s cubic-bezier(.2,.8,.2,1) both;}
.sp-bar b {font-size: var(--sp-chart-text); text-align: right;}
.sp-chart .sp-foot {font-size: 12px; color: #6B7778; margin-top: 6px;}

.sp-section h3 {margin: 0; padding: 0; font-family: var(--sp-heading-font);
    font-weight: 800; font-size: var(--sp-card-title); color: #12302F;}
.sp-section p {margin: 2px 0 0; font-size: var(--sp-card-subtitle); color: #6B7778;}
.sp-whatif {display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    font-size: 13.5px; margin-top: 4px;}
.sp-whatif b {color: #0F5C63;}
.sp-whatif b.more {color: #B0284F;}
.sp-whatif-sub {font-size: 12px; color: #6B7778; margin-top: 4px;}

.st-key-breakdown_columns {display: flex; justify-content: flex-end;}
[data-testid="stColumn"]:has(.st-key-breakdown_columns) > [data-testid="stVerticalBlock"] {align-items: flex-end;}
div[data-testid="stPopoverBody"] [data-testid="stColumn"] {min-width: 100%;}

/* "Add your bill": a teal pill with a mango plus, opening the uploader. */
.st-key-add_bill [data-testid="stPopover"] button {
    background: #0F5C63; color: #FFFFFF; border: 0; height: 48px; padding: 0 22px 0 16px;
    font-weight: 600; box-shadow: 0 8px 18px rgba(15,92,99,.2);
}
.st-key-add_bill [data-testid="stPopover"] button:hover {color: #FFFFFF; transform: translateY(-2px);}
.st-key-add_bill [data-testid="stPopover"] button [data-testid="stIconMaterial"] {color: #F59E2B;}
.st-key-add_bill [data-testid="stPopover"] button div[aria-hidden="true"]:last-child {display: none;}
div[data-testid="stPopoverBody"]:has([data-testid="stFileUploader"]) {
    width: min(560px, calc(100vw - 2rem)); border-radius: 22px; border: none;
    box-shadow: 0 24px 60px rgba(18,48,47,.22);
}

/* The sun card: Amount to pay on the Dashboard. */
.sp-card {transition: transform .15s, box-shadow .15s;}
.sp-sun-card {position: relative; overflow: hidden; background: #0F5C63; color: #FFFFFF;
    border-radius: 22px; padding: 18px 20px; animation: sp-up .5s ease-out both;}
.sp-sun-card .sp-label {font-size: 14px; opacity: .88; position: relative;}
.sp-sun-card .sp-value {font-family: var(--sp-heading-font); font-weight: 800;
    font-size: var(--sp-sun-number); margin-top: 4px; position: relative;}
.sp-sun-card .sp-note {font-size: var(--sp-card-note); opacity: .85; margin-top: 4px; position: relative;}
.sp-sun {position: absolute; right: -34px; top: -34px; width: 140px; height: 140px;}
.sp-rays {position: absolute; inset: 0; background: @RAYS_SOFT@ center / contain no-repeat; animation: sp-spin 24s linear infinite;}
.sp-splash .sp-rays {background-image: @RAYS@;}
.sp-splash .sp-core {background: #F59E2B @BOLT@ center / 48px no-repeat;}
.sp-core {position: absolute; left: 41px; top: 41px; width: 58px; height: 58px;
    border-radius: 50%; background: #F59E2B; animation: sp-glow 3.2s ease-in-out infinite;}

/* The splash screen: shown once per visit, then fades away by itself. */
@keyframes sp-splash-out {0%, 80% {opacity: 1; visibility: visible;} 100% {opacity: 0; visibility: hidden;}}
@keyframes sp-fill {from {width: 0;} to {width: 100%;}}
.sp-splash {position: fixed; inset: 0; z-index: 1000200; background: #FBF7EF;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 26px; pointer-events: none; animation: sp-splash-out 2.6s ease-in both;}
.sp-splash h1 {margin: 0; font-family: var(--sp-heading-font); font-weight: 800;
    font-size: clamp(2.6rem, 7vw, 4.5rem); color: #0F5C63; text-align: center; padding: 0;}
.sp-splash p {margin: 0; font-size: 1.2rem; color: #4A5A5B; text-align: center; padding: 0 1rem;}
.sp-splash .sp-big-sun {position: relative; width: 180px; height: 180px;}
.sp-splash .sp-big-sun .sp-core {left: 42px; top: 42px; width: 96px; height: 96px;
    display: flex; align-items: center; justify-content: center;}
.sp-splash .sp-track {width: min(360px, 80vw); height: 8px; border-radius: 4px; background: #EDE5D6; overflow: hidden;}
.sp-splash .sp-fill {height: 8px; border-radius: 4px; background: #F59E2B; animation: sp-fill 2s ease-in-out both;}
.sp-splash small {position: absolute; bottom: 28px; font-size: 13px; color: #4A5A5B; text-align: center; padding: 0 1rem;}


/* ---- Page frame, as the design: a white header bar across the top of
   the window, then the content 40px from each edge. ---- */
:root {--sp-pad: var(--sp-page-edge);}
/* Everything larger or smaller at once (EVERYTHING_BIGGER). */
.stApp {zoom: var(--sp-zoom);}
@media (max-width: 760px) {:root {--sp-pad: 16px;}}
[data-testid="stHeader"], [data-testid="stDecoration"] {display: none !important;}
[data-testid="stAppViewContainer"] {background: #FBF7EF;}
.stMainBlockContainer, [data-testid="stMainBlockContainer"] {
    max-width: none !important; padding: 0 var(--sp-pad) 0 !important;
}
.stMainBlockContainer > div > [data-testid="stVerticalBlock"],
.stMainBlockContainer > [data-testid="stVerticalBlock"] {gap: 20px;}
/* Style-only elements take no room. */
[data-testid="stElementContainer"]:has(> [data-testid="stHtml"] > style:only-child),
[data-testid="stElementContainer"]:has(> .stHtml > style:only-child) {display: none;}

.st-key-topbar {
    margin: 0 calc(-1 * var(--sp-pad)) 8px; width: calc(100% + 2 * var(--sp-pad)) !important;
    max-width: none; border-radius: 0 !important; box-shadow: none !important;
    padding: var(--sp-menu-space) var(--sp-pad) !important; border-bottom: 1px solid #EDE5D6;
    gap: 28px !important; background: #FFFFFF;
}
.st-key-main_menu button {padding: 10px 16px !important; font-size: var(--sp-menu-text) !important;
    min-height: 0 !important; height: auto; line-height: 1.2; background: transparent;}
.st-key-main_menu button p {font-size: var(--sp-menu-text) !important;}
.st-key-main_menu button[aria-checked="true"] {font-weight: 600;}
.st-key-main_menu button[aria-checked="true"] p {font-weight: 600;}
.st-key-main_menu [data-testid="stButtonGroup"] > div {gap: 6px !important;}
.st-key-check_model_again button {min-height: 0; padding: 6px; color: #6B7778;}
@media (max-width: 760px) {.st-key-topbar {gap: 10px !important; padding: 12px var(--sp-pad) !important;}
    .st-key-main_menu button {padding: 8px 12px !important;}}

/* The research-prototype pill sits just above each screen's title. */
[data-testid="stElementContainer"]:has(.sp-banner) {margin-bottom: -10px;}
.stMainBlockContainer h1 {font-family: var(--sp-heading-font) !important; font-size: var(--sp-page-title) !important; font-weight: 800 !important;
    letter-spacing: -.02em; line-height: 1.15 !important; padding: 0 !important; margin: 0 !important;
    color: #12302F;}
@media (max-width: 760px) {.stMainBlockContainer h1 {font-size: calc(var(--sp-page-title) * .76) !important;}}
[data-testid="stHeaderActionElements"] {display: none !important;}
[data-testid="stHeading"] [data-testid="stMarkdownContainer"] {margin-bottom: 0 !important;}
.stMainBlockContainer .sp-splash h1 {font-size: clamp(2.6rem, 7vw, 4.5rem) !important; color: #0F5C63;}
/* The splash covers the window and takes no room in the page. */
[data-testid="stElementContainer"]:has(.sp-splash) {position: absolute;}
/* The line under a title. */
[data-testid="stElementContainer"]:has(h1) + [data-testid="stElementContainer"] {margin-top: -14px;}
[data-testid="stElementContainer"]:has(h1) + [data-testid="stElementContainer"] p {
    font-size: var(--sp-page-subtitle) !important; color: #4A5A5B !important; max-width: 760px; line-height: 1.5; margin: 0;}
.stMainBlockContainer h2, .stMainBlockContainer h3 {
    font-family: var(--sp-heading-font); font-weight: 800 !important;
    font-size: var(--sp-card-title) !important; line-height: 1.25 !important; color: #12302F; padding: 0 !important; margin: 0;}
.stMainBlockContainer h3 + p {margin: 4px 0 0;}

/* Form fields: white, a sand border, 44px high, as the design. */
.stMainBlockContainer [data-baseweb="select"] > div,
.stMainBlockContainer [data-testid="stSelectbox"] [role="group"],
.stMainBlockContainer [data-testid="stTextInputRootElement"],
.stMainBlockContainer [data-testid="stTextInputRootElement"] > div,
.stMainBlockContainer [data-baseweb="input"],
.stMainBlockContainer [data-baseweb="base-input"],
.stMainBlockContainer [data-testid="stNumberInputContainer"] {
    background: #FFFFFF !important; border-color: #D9CDB6 !important; border-radius: 12px !important;
}
.stMainBlockContainer [data-testid="stNumberInputContainer"] [data-baseweb="input"] {border: 0 !important;}
.stMainBlockContainer input {background: transparent !important;}
.stMainBlockContainer [data-testid="stNumberInputContainer"] button {background: transparent; }
.stMainBlockContainer [data-testid="stWidgetLabel"] p {font-size: 12px; color: #6B7778;}
[class*="st-key-row_"] [data-testid="stNumberInputContainer"] {border-radius: 10px !important;}

/* White cards: 24px inside, as the design. */
[class*="st-key-card_"] {padding: 24px !important; gap: 16px !important;}
[data-testid="stExpander"] details summary p {font-weight: 600; color: #12302F;}
[data-testid="stExpander"] details {border: none !important;}

/* Cards side by side share one height. */
[data-testid="stColumn"]:has(> [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] > [data-testid="stHtml"] > .sp-fill-col) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.sp-fill-col) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sp-fill-col) [data-testid="stHtml"] {height: 100%;}
.sp-fill-col {box-sizing: border-box; height: 100%;}

/* The mango notice, with its glowing sun. */
.sp-notice {display: flex; gap: 14px; align-items: flex-start; background: #FFF7E8;
    border: 1px solid #F7DFB2; border-radius: 18px; padding: 16px 18px; font-size: 13px;
    line-height: 1.5; color: #5A4A2E; animation: sp-up .5s ease-out .3s both;}
.sp-notice .sp-dotsun {width: 28px; height: 28px; flex: none; border-radius: 50%;
    background: #F59E2B; animation: sp-glow 3.2s ease-in-out infinite;}
.sp-notice p {margin: 0 0 6px; font-size: 13px !important; line-height: 1.5;} .sp-notice p:last-child {margin: 0;}

/* Tiles: the mango one (Saving tips). */
.sp-tile.mango {background: #FFF7E8; border: 1px solid #F7DFB2; box-shadow: none;}

/* Tip cards (Saving tips, Ask the advisor). */
.sp-tipcard {background: #FFFFFF; border-radius: 22px; padding: 24px;
    box-shadow: 0 6px 20px rgba(60,40,10,.06); display: flex; flex-direction: column; gap: 12px;
    animation: sp-up .5s ease-out both; transition: transform .15s, box-shadow .15s;}
.sp-tipcard:hover {transform: translateY(-2px); box-shadow: 0 10px 22px rgba(15,92,99,.16);}
.sp-tipcard.small {border-radius: 18px; padding: 18px; gap: 10px; box-shadow: 0 4px 14px rgba(60,40,10,.05);}
.sp-tiptop {display: flex; align-items: center; justify-content: space-between; gap: 8px;}
.sp-chip {font-size: 12px; font-weight: 600; padding: 5px 10px; border-radius: 999px;
    background: #FFF7E8; color: #9A5B05; align-self: flex-start;}
.sp-chip.pink {background: #FFF4F6; color: #B0284F;}
.sp-chip.teal {background: #E3EFEF; color: #0F5C63;}
.sp-tipid {font-size: 12px; color: #6B7778;}
.sp-tiphead {font-family: var(--sp-heading-font); font-weight: 800; font-size: var(--sp-tip-headline);
    line-height: 1.3; color: #12302F;}
.sp-tiptext {margin: 0; font-size: var(--sp-tip-text); line-height: 1.55; color: #33413F;}
.sp-tiptext code {font-size: 12.5px; background: #FBF7EF; color: #4A5A5B; white-space: normal;}
.sp-cite {font-size: 11px; font-weight: 600; color: #9A5B05; background: #FDEFD6;
    padding: 1px 6px; border-radius: 6px;}

/* Footer, across the window like the header. */
.sp-footer {margin: 28px calc(-1 * var(--sp-pad)) 0; padding: 20px var(--sp-pad) 100px;
    font-size: 12px; color: #6B7778; border-top: 1px solid #EDE5D6; line-height: 1.6;}

/* Buttons: pills that lift on hover. */
.stMainBlockContainer button[kind="primary"], .stMainBlockContainer button[data-testid="stBaseButton-primary"],
.stMainBlockContainer button[data-testid="stBaseButton-primaryFormSubmit"] {
    border-radius: 999px; font-weight: 600; transition: transform .15s, box-shadow .15s;}
.stMainBlockContainer button[data-testid^="stBaseButton-primary"]:hover {
    transform: translateY(-2px); box-shadow: 0 10px 22px rgba(15,92,99,.16);}


/* ---- Appliances ---- */
.st-key-card_addform button[data-testid^="stBaseButton-primary"] {
    background: #F59E2B; border: 0; color: #FFFFFF; height: 44px;}
.st-key-card_addform button[data-testid^="stBaseButton-primary"]:hover {background: #E08A17; color: #FFFFFF;}
.st-key-card_addform [data-testid="stForm"] {display: flex; flex-direction: column; gap: 16px;}
.st-key-remove_selected button {height: 44px; border-radius: 999px; background: #FFFFFF;
    font-weight: 600; font-size: 13px;}
.st-key-remove_selected button:not(:disabled) {color: #B0284F; border: 1px solid #D9466F;}
.st-key-appliance_sort button, .st-key-breakdown_columns button {
    font-size: 12px !important; min-height: 0 !important; padding: 6px 12px !important;
    border-radius: 999px !important; border: 0 !important; background: #F3EEE3; color: #4A5A5B; font-weight: 600;}
.st-key-appliance_sort button p, .st-key-breakdown_columns button p {font-size: 12px !important; font-weight: 600;}
.st-key-appliance_sort button[aria-checked="true"], .st-key-breakdown_columns button[aria-checked="true"],
.st-key-breakdown_columns button[kind="pillsActive"], .st-key-breakdown_columns button[data-testid="stBaseButton-pillsActive"] {
    background: #E3EFEF !important; color: #0F5C63 !important;}
.st-key-appliance_sort button[aria-checked="true"] *, .st-key-breakdown_columns button[data-testid="stBaseButton-pillsActive"] * {color: #0F5C63 !important;}
.st-key-appliance_sort [data-testid="stButtonGroup"] > div {gap: 6px; border: 0; flex-wrap: wrap;}
[class*="st-key-row_app_"] [data-testid="stMarkdownContainer"] p {display: flex; align-items: center; gap: 10px;}
[class*="st-key-row_app_"] [data-testid="stIconMaterial"] {width: 32px; height: 32px; border-radius: 10px;
    background: #FFFFFF; color: #0F5C63; display: inline-flex; align-items: center; justify-content: center;
    font-size: 18px;}
[class*="st-key-row_app_"] {padding: 8px 14px;}


/* ---- Inside your bill ---- */
.st-key-bill_read {background: #0F5C63; border-radius: 22px; padding: 20px 24px;
    animation: sp-up .5s ease-out both;}
.st-key-bill_read .sp-bill {background: transparent; padding: 0; border-radius: 0; animation: none;}
.st-key-bill_read [data-testid="stElementContainer"]:has(.sp-bill) {flex: 1 1 0; min-width: 0;}
.st-key-remove_bill button {height: 44px; border-radius: 999px; background: transparent;
    border: 1px solid rgba(255,255,255,.5); color: #FFFFFF; font-weight: 600; font-size: 13px;}
.st-key-remove_bill button:hover {background: rgba(255,255,255,.12); color: #FFFFFF; border-color: #FFFFFF;}
.st-key-remove_bill button p {font-size: 13px; font-weight: 600;}
@media (max-width: 640px) {.st-key-bill_read {flex-wrap: wrap;}}
.st-key-card_inputs [data-testid="stCheckbox"] {background: #FBF7EF; border-radius: 14px; padding: 12px 14px;}
.st-key-card_inputs [data-testid="stCheckbox"] p {font-size: 13px; font-weight: 600;}


/* ---- Ask the advisor ---- */
.st-key-card_ask [data-testid="stTextInputRootElement"],
.st-key-card_ask [data-testid="stTextInputRootElement"] > div {
    height: 52px; border-radius: 999px !important; background: #FBF7EF !important;}
.st-key-card_ask [data-testid="stTextInputRootElement"] input {padding: 0 20px; font-size: 15px;}
.st-key-card_ask button[data-testid^="stBaseButton-primary"] {height: 52px; font-size: 15px;}
.st-key-card_ask [data-testid="stForm"] {padding: 0;}
.st-key-ask_options {flex-wrap: wrap; row-gap: 10px !important;}
.st-key-ask_options [data-testid="stCheckbox"] p {font-size: 13px;}
.st-key-ask_options button[data-testid="stBaseButton-secondary"] {
    min-height: 36px; height: 36px; padding: 0 14px; border-radius: 999px; background: #FFFFFF;
    border: 1px solid #D9CDB6; color: #33413F; transition: transform .15s, box-shadow .15s;}
.st-key-ask_options button[data-testid="stBaseButton-secondary"]:hover {
    transform: translateY(-2px); box-shadow: 0 10px 22px rgba(15,92,99,.16); color: #0F5C63;}
.st-key-ask_options button p {font-size: 13px;}
.st-key-ask_options [data-testid="stCaptionContainer"] p {font-size: 12px; color: #6B7778; margin: 0;}
.st-key-ask_options {gap: 12px !important;}
.st-key-ask_options [data-testid="stElementContainer"] {display: flex; align-items: center;}
.st-key-ask_options [data-testid="stCaptionContainer"], .st-key-ask_options [data-testid="stMarkdownContainer"] {margin: 0 !important;}
.st-key-card_inputs [data-testid="stElementContainer"]:has([data-testid="stCheckbox"]),
.st-key-card_inputs [data-testid="stCheckbox"] {width: 100% !important;}
.sp-ask div {max-width: 60%; padding: 14px 18px;}
.st-key-card_answer {max-width: 78%; padding: 16px 20px !important;}
.st-key-card_answer p, .st-key-card_answer li {font-size: 15px; line-height: 1.6;}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {animation: none !important; transition: none !important;}
    .sp-splash {display: none;}
}
</style>
"""



def _settings_css():
    """The sizes in screens/design_settings.py, as CSS variables."""
    d = design_settings
    sizes = {
        "page-edge": d.PAGE_EDGE, "page-title": d.PAGE_TITLE,
        "page-subtitle": d.PAGE_SUBTITLE, "card-title": d.CARD_TITLE,
        "card-subtitle": d.CARD_SUBTITLE, "logo-text": d.LOGO_TEXT,
        "menu-text": d.MENU_TEXT, "menu-space": d.MENU_BAR_SPACE,
        "card-label": d.CARD_LABEL, "card-number": d.CARD_NUMBER,
        "sun-number": d.SUN_CARD_NUMBER, "card-note": d.CARD_NOTE,
        "bar": d.CHART_BAR_THICKNESS, "chart-text": d.CHART_TEXT,
        "saving-tip": d.SAVING_TIP_TEXT, "tip-headline": d.TIP_HEADLINE,
        "tip-text": d.TIP_TEXT, "chat-text": d.CHAT_TEXT,
    }
    lines = "".join(f"--sp-{name}: {float(value):g}px; "
                    for name, value in sizes.items())
    # The heading font: loaded from Google Fonts unless it is the
    # design's own, which .streamlit/config.toml already loads.
    font = d.HEADING_FONT.strip()
    load = ""
    if font != "Bricolage Grotesque":
        load = ("@import url('https://fonts.googleapis.com/css2?family="
                + quote(font).replace("%20", "+")
                + ":wght@400;700&display=swap');")
    return (f"<style>{load}:root {{{lines}--sp-zoom: "
            f"{float(d.EVERYTHING_BIGGER):g}; --sp-heading-font: "
            f"\"{font}\", Georgia, \"Times New Roman\", serif;}}</style>")


def show_style():
    """The shared styles. Call once, at the top of every page."""
    st.html(_settings_css())
    st.html(
        _STYLE.replace("@BOLT@", _BOLT).replace("@BULB@", _BULB)
        .replace("@RECEIPT@", _RECEIPT)
        .replace("@RAYS_SOFT@", _rays("rgba(245,158,43,.55)"))
        .replace("@RAYS@", _rays(MANGO))
    )


def show_splash():
    """The splash screen, on the first page drawn in a visit only.

    Pure CSS: it fades out by itself after about two seconds and never
    blocks a click, so the app underneath loads as usual.
    """
    if st.session_state.get("splash_shown"):
        return
    st.session_state.splash_shown = True
    st.html(
        '<div class="sp-splash" role="presentation">'
        '<div class="sp-big-sun"><div class="sp-rays"></div>'
        '<div class="sp-core"></div></div>'
        '<div><h1>SmartPower JA</h1>'
        '<p>See where your electricity goes, what it costs, and how to '
        'cut it.</p></div>'
        '<div class="sp-track"><div class="sp-fill"></div></div>'
        '<small>Household Energy Advisor · Amber National AI Lab · '
        f'{html.escape(config.DATA_BANNER)}</small>'
        '</div>'
    )


def brand():
    """The logo and name, for the left of the top bar."""
    return (
        '<div class="sp-brand"><div class="sp-logo"></div>'
        '<span class="sp-name">SmartPower JA</span></div>'
    )


def model_status(online):
    """The local model's status, as a small pill."""
    if online:
        text = "Local model ready"
        kind = "on"
    else:
        text = "Local model off"
        kind = "off"
    name = html.escape(config.OLLAMA_MODEL)
    tip = (f"Local model ready ({name}): the advisor words its answers."
           if online else
           "Local model off: the app runs in retrieval-only mode.")
    return (
        f'<span class="sp-status {kind}" title="{tip}">'
        '<span class="sp-dot"></span>'
        f'{text}</span>'
    )


def banner():
    """The research-prototype notice, as a small pill above each screen."""
    st.html(f'<span class="sp-banner">{html.escape(config.DATA_BANNER)}</span>')


def sun_card(place, label, value, note=""):
    """A headline figure on teal, with the slowly turning sun.

    Used for Amount to pay (or the estimated cost) on the Dashboard.
    """
    note_html = (
        f'<div class="sp-note">{html.escape(note)}</div>' if note else ""
    )
    place.html(
        '<div class="sp-sun-card sp-card">'
        '<div class="sp-sun"><div class="sp-rays"></div>'
        '<div class="sp-core"></div></div>'
        f'<div class="sp-label">{html.escape(label)}</div>'
        f'<div class="sp-value">{html.escape(value)}</div>'
        f'{note_html}</div>'
    )


def tip_card(place, match):
    """The top saving tip for this household, as on the Saving tips screen."""
    tip = match["tip"]
    why = ""
    if match.get("appliance"):
        why = (f"Because the {match['appliance'].lower()} is "
               f"{match['share'] * 100:.0f}% of your use · ")
    place.html(
        '<div class="sp-tip sp-card"><div class="sp-tip-head">'
        '<span class="sp-bulb"></span>Saving tip for you</div>'
        f'<p>{html.escape(tip["text"])}</p>'
        f'<div class="sp-why">{html.escape(why)}{html.escape(tip["id"])}'
        ' · more on Saving tips</div></div>'
    )


# Material icons for appliance names, by the first word that matches.
_APPLIANCE_ICONS = [
    ("fridge", "kitchen"), ("refrigerator", "kitchen"), ("freezer", "kitchen"),
    ("air con", "ac_unit"), ("fan", "mode_fan"), ("water heater", "shower"),
    ("television", "tv"), ("tv", "tv"), ("washing", "local_laundry_service"),
    ("dryer", "local_laundry_service"), ("microwave", "microwave"),
    ("bulb", "lightbulb"), ("light", "lightbulb"), ("lamp", "lightbulb"),
    ("laptop", "laptop"), ("computer", "computer"), ("kettle", "kettle"),
    ("printer", "print"), ("iron", "iron"), ("stove", "cooking"),
    ("oven", "cooking"), ("phone", "smartphone"), ("pump", "water_pump"),
]


def appliance_icon(name):
    """A Material icon for an appliance, ':material/bolt:' if none fits."""
    lowered = name.lower()
    for word, icon in _APPLIANCE_ICONS:
        if word in lowered:
            return f":material/{icon}:"
    return ":material/bolt:"


def cell(place, text, number=False, strong=False):
    """One table cell as plain text, right-aligned for a number."""
    classes = " ".join(
        name for name, on in (("sp-num", number), ("sp-strong", strong)) if on
    )
    place.html(f'<div class="{classes}">{html.escape(str(text))}</div>')


def table_header(labels, widths, numeric):
    """The column titles over a table of rounded rows."""
    total = sum(widths)
    cells = "".join(
        f'<div style="flex: {width / total:.4f} 1 0; min-width: 0" '
        f'class="{"sp-num" if is_number else ""}">{html.escape(label)}</div>'
        for label, width, is_number in zip(labels, widths, numeric)
    )
    st.html(f'<div class="sp-head">{cells}</div>')


def bill_card(place, title, details):
    """The teal card that says a bill has been read."""
    place.html(
        '<div class="sp-bill"><div class="sp-receipt"></div><div>'
        f'<b>{html.escape(title)}</b><br><span>{html.escape(details)}</span>'
        '</div></div>'
    )


def question_bubble(question):
    """The question the advisor was asked, as a chat bubble on the right."""
    st.html(f'<div class="sp-ask"><div>{html.escape(question)}</div></div>')


def tile(place, label, value, note="", delay=0.0, pink=False, kind=""):
    """A headline figure on a white card: pink for the largest user, or
    kind="mango" for a mango one."""
    note_html = f'<div class="sp-note">{html.escape(note)}</div>' if note else ""
    kind = "pink" if pink else kind
    place.html(
        f'<div class="sp-tile sp-card{" " + kind if kind else ""}" '
        f'style="animation-delay: {delay}s">'
        f'<div class="sp-label">{html.escape(label)}</div>'
        f'<div class="sp-value">{html.escape(value)}</div>{note_html}</div>'
    )


def section_title(place, title, subtitle=""):
    """A card's title with a short grey line under it."""
    sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    place.html(f'<div class="sp-section"><h3>{html.escape(title)}</h3>{sub}</div>')


def bar_chart(place, title, unit, bars, note=""):
    """Rounded bars in a white card. bars: [(name, value, fraction of the
    largest)], largest first. The first is hibiscus, the second mango."""
    colours = [HIBISCUS, MANGO]
    rows = "".join(
        f'<div class="sp-bar"><span>{html.escape(name)}</span>'
        f'<div class="sp-track"><div class="sp-fillbar" style="width: '
        f'{max(fraction, 0.01) * 100:.1f}%; background: '
        f'{colours[i] if i < len(colours) else TEAL}; animation-delay: '
        f'{0.35 + i * 0.07:.2f}s"></div></div><b>{value:,.1f}</b></div>'
        for i, (name, value, fraction) in enumerate(bars)
    )
    foot = f'<div class="sp-foot">{html.escape(note)}</div>' if note else ""
    place.html(
        f'<div class="sp-chart sp-fill-col"><h3>{html.escape(title)}</h3>'
        f'<div class="sp-sub">{html.escape(unit)}</div>{rows}{foot}</div>'
    )


def what_if_result(place, left, right, below, saving):
    """The what-if's answer in one line, with more detail under it."""
    place.html(
        f'<div class="sp-whatif"><span>{html.escape(left)}</span>'
        f'<b class="{"" if saving else "more"}">{html.escape(right)}</b></div>'
        f'<div class="sp-whatif-sub">{html.escape(below)}</div>'
    )


def bar_colours(count):
    """Colours for a chart sorted smallest first: the largest bar last."""
    colours = [TEAL] * count
    for position, colour in enumerate(BAR_COLOURS):
        if position < count:
            colours[count - 1 - position] = colour
    return colours


def style_chart(figure):
    """Plotly figure in the Island Daylight colours, on a white card."""
    figure.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#1D2B2C"),
    )
    # Room inside the white card, so nothing touches its rounded edges.
    margin = figure.layout.margin
    figure.update_layout(margin=dict(
        l=(margin.l or 0) + 16, r=(margin.r or 0) + 16,
        t=(margin.t or 0) + 16, b=(margin.b or 0) + 12
    ))
    figure.update_xaxes(gridcolor="#F3EEE3", zeroline=False)
    figure.update_traces(marker_line_width=0)
    return figure


def notice(place, paragraphs):
    """A mango notice with a glowing sun, for what the user should know
    about the figures (where the units come from, for example)."""
    body = "".join(
        f"<p>{html.escape(text.replace(chr(92) + '$', '$'))}</p>"
        for text in paragraphs if text
    )
    if body:
        place.html(f'<div class="sp-notice"><span class="sp-dotsun"></span>'
                   f'<div>{body}</div></div>')


def chip_class(category):
    """Pink chips for refrigeration, mango for the rest, as the design."""
    return "sp-chip pink" if "refrig" in category.lower() else "sp-chip"


def tip_card_html(category, tip_id, text, headline="", delay=0.0,
                  small=False, footer=""):
    """A tip as a white card: its category chip, its ID, an optional
    headline in the display font, then the advice."""
    head = (f'<div class="sp-tiphead">{html.escape(headline)}</div>'
            if headline else "")
    top = (f'<div class="sp-tiptop"><span class="{chip_class(category)}">'
           f'{html.escape(category)}</span>'
           + ("" if small else f'<span class="sp-tipid">{html.escape(tip_id)}</span>')
           + '</div>')
    foot = (f'<span class="sp-tipid">{html.escape(footer)}</span>'
            if footer else "")
    return (f'<article class="sp-tipcard sp-fill-col{" small" if small else ""}" '
            f'style="animation-delay: {delay:.2f}s">{top}{head}'
            f'<p class="sp-tiptext">{html.escape(text)}</p>{foot}</article>')


def footer(text):
    """The line at the foot of every screen, across the window."""
    st.html(f'<footer class="sp-footer">{html.escape(text)}</footer>')
