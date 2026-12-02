"""Shared look: theme styles, cards, notices, charts and the drawn visuals (mascot, gauge, rings, calendar, badges)."""
import base64
import math
from datetime import datetime
from html import escape

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import model

# Colours: purple main colour, mango for targets and things to press, coral only for alerts (food running out, waste),
# amber for "lowers the number" in charts, soft grey-purple for secondary lines, ink for outlines
PURPLE, AMBER, GREY, MUTED, INK = "#6d28d9", "#d97706", "#a59bc4", "#4b4266", "#1e1033"
MANGO, LILAC, LAVENDER, MIST = "#ffb020", "#c4b5fd", "#ddd6fe", "#ede9fe"
DARK, DARK2, PINK, CORAL = "#1a0b3d", "#2e1a5c", "#ff8fab", "#e5484d"
BLUE, ORANGE = PURPLE, AMBER   # names used by the chart helpers

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Inter:wght@400;500;600;700&display=swap');
:root{--ink:#1e1033;--pp:#6d28d9;--pp2:#4c1d95;--lilac:#c4b5fd;--lav:#ddd6fe;--mist:#ede9fe;--mango:#ffb020;--butter:#fff1c9;
--peach:#ffe2cf;--coral:#e5484d;--rose:#ffeceb;--muted:#4b4266;--dark:#1a0b3d}
.stApp{background-color:#f6f3ff;background-image:radial-gradient(#ddd6fe 1.2px,transparent 1.2px);background-size:22px 22px}
.block-container{max-width:1180px;padding-top:3.2rem}
h1,h2,h3,.big,.display{font-family:'Bricolage Grotesque','Segoe UI',sans-serif!important;letter-spacing:-.01em}
.eyebrow{font-size:.78rem;font-weight:700;color:var(--pp);letter-spacing:.08em;text-transform:uppercase;margin-bottom:-.5rem}
/* Sticker cards: keyed containers named card_*, hero_*, butter_*, dark_* */
div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],div[class*="st-key-dark_"],div[class*="st-key-peach_"],
[data-testid="stTabPanel"]{border:2px solid var(--ink);border-radius:24px;box-shadow:5px 5px 0 var(--ink);padding:20px;
 background:#fff;margin-bottom:6px;box-sizing:border-box;justify-content:center}
/* Even inner spacing: no extra space above a card's headings or below a block of drawn content */
:is(div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],div[class*="st-key-dark_"],div[class*="st-key-peach_"],
 [data-testid="stTabPanel"]) :is(h1,h2,h3,h4){padding-top:0;text-box:trim-both cap alphabetic}
/* Text at the very top or bottom of a block is trimmed to its letters, so the visible gap equals the padding on every side */
:is(div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],[data-testid="stTabPanel"],[data-testid="stExpanderDetails"] > div)
 > [data-testid="stElementContainer"]:last-child :is(p,li):last-child,
:is(.stat,.tile) > :last-child{text-box:trim-end cap alphabetic}
:is(.stat,.tile) > :first-child{text-box:trim-start cap alphabetic}
.ev,.bubble,.notice > div,.kday > div,.greet .hi,.endnote,
[role="dialog"] h2 p,.badge > :last-child,[data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] p:last-child,
[data-testid="stPopoverBody"] [data-testid="stWidgetLabel"] p{text-box:trim-both cap alphabetic}
[data-testid="stPopoverBody"]{padding:14px 24px 21px}
.chips:last-child{margin-bottom:0}
/* A chart that ends a block: its legend sits on the bottom edge of the chart area, so take back the space below the legend */
:is(div[class*="st-key-card_"],[data-testid="stTabPanel"],[data-testid="stExpanderDetails"] > div)
 > [data-testid="stElementContainer"]:last-child:has([data-testid="stVegaLiteChart"]){margin-bottom:-8px}
[data-testid="stAlertContainer"] p{text-box:trim-both cap alphabetic!important}
div[class*="st-key-card_level"]{padding:16px 20px 20px}
div[class*="st-key-card_level"] [data-testid="stSliderTickBar"]{opacity:1!important;visibility:visible!important;display:flex!important}
div[class*="st-key-card_changed"] > [data-testid="stElementContainer"]:last-child:has([data-testid="stVegaLiteChart"]){margin-bottom:-2px}
[data-testid="stMarkdownContainer"]:has(> div:last-child){margin-bottom:0}
/* No link icon next to headings */
[data-testid="stHeaderActionElements"],:is(h1,h2,h3,h4,h5,h6) > a[href^="#"]{display:none!important}
[data-testid="stTabPanel"]{margin-top:12px}
/* Layout: blocks in one row share the tallest height; the last block of each column stretches to fill it.
   Rows of buttons and inputs keep their own alignment. */
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > :is([data-testid="stLayoutWrapper"]:has(> div[class*="st-key-card_"],> div[class*="st-key-hero_"],> div[class*="st-key-butter_"]),[data-testid="stElementContainer"]:has(.stat,.tile))){align-items:stretch}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"]{height:100%}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:last-child{flex:1 1 auto;display:flex;flex-direction:column}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:last-child > div[class*="st-key-"]{flex:1 1 auto}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:last-child:has(.stat,.tiles){flex:1 1 auto}
[data-testid="stElementContainer"]:has(.stat,.tiles) :is([data-testid="stMarkdown"],[data-testid="stMarkdown"] > div,[data-testid="stMarkdownContainer"],[data-testid="stHtml"]){height:100%}
[data-testid="stElementContainer"]:has(.stat) [data-testid="stMarkdownContainer"]{margin-bottom:0}
/* Clear space between stacked blocks (the offset shadow takes 5 px of the gap) */
.stMainBlockContainer > [data-testid="stVerticalBlock"]{gap:1.25rem}
.greet{margin-bottom:6px}
div[class*="st-key-hero_"]{background:var(--pp)}
div[class*="st-key-butter_"]{background:var(--butter)}
div[class*="st-key-peach_"]{background:var(--peach)}
div[class*="st-key-dark_"]{background:var(--dark)}
div[class*="st-key-hero_"] :is(p,h1,h2,h3,li,span,label,summary),div[class*="st-key-dark_"] :is(p,h1,h2,h3,li,span,label){color:#fff}
div[class*="st-key-hero_"] [data-testid="stExpander"] details{background:#fff;border-radius:16px}
div[class*="st-key-hero_"] div[class*="st-key-card_"] :is(p,span,label,summary,li,div){color:var(--ink)}
div[class*="st-key-hero_"] :is([data-testid="stPopover"],[data-testid="stPopoverButton"]) :is(p,span,div){color:var(--ink)}
div[class*="st-key-hero_"] [data-testid="stExpander"] :is(p,span,label,summary,li){color:var(--ink)}
.hero{background:var(--pp);color:#fff;border:2px solid var(--ink);border-radius:22px;box-shadow:4px 4px 0 var(--ink);padding:18px 20px;
 min-height:128px;box-sizing:border-box;margin-bottom:6px}
.hero .label{font-size:.95rem}.hero .value{font-family:'Bricolage Grotesque',sans-serif;font-size:3rem;font-weight:800;line-height:1.05}
.hero .sub{font-size:.85rem}
.stat{background:#fff;border:2px solid var(--ink);border-radius:20px;box-shadow:4px 4px 0 var(--ink);padding:14px 18px;min-height:124px;
 height:calc(100% - 6px);box-sizing:border-box;margin-bottom:6px}
.stat,.tile{display:flex;flex-direction:column;justify-content:center}
.stat .label{font-size:.85rem;color:var(--muted);font-weight:600}
.stat .value{font-family:'Bricolage Grotesque',sans-serif;font-size:2rem;font-weight:800;line-height:1.15;color:var(--ink)}
.stat .sub{font-size:.8rem;color:var(--muted)}
.notice{display:flex;gap:12px;align-items:center;border:2px solid var(--ink);border-radius:18px;padding:16px;margin:0 0 12px;
 line-height:1.5;font-size:.95rem;box-shadow:3px 3px 0 var(--ink)}
.notice .icon{flex:none;width:26px;height:26px;border-radius:999px;display:flex;align-items:center;justify-content:center;font-weight:800;
 border:2px solid var(--ink)}
.notice.ok{background:#fff}.notice.ok .icon{background:var(--mist);color:var(--pp)}
.notice.warning{background:var(--rose)}.notice.warning .icon{background:var(--coral);color:#fff}
.notice.explained{background:#f3f0fa}.notice.explained .icon{background:var(--lav);color:var(--ink)}
/* Chips */
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 10px}
.chip{display:inline-flex;align-items:center;gap:6px;border:2px solid var(--ink);border-radius:999px;padding:3px 12px;font-weight:600;
 font-size:.88rem;background:#fff;color:var(--ink)}
.chip,.chip *{color:var(--ink)!important}.chip.up{background:var(--mist)}.chip.down{background:var(--peach)}.chip.gold{background:var(--mango)}.chip.dark{background:var(--ink)}.chip.dark,.chip.dark *{color:#fff!important}
/* Greeting */
.greet{display:flex;gap:18px;align-items:center}
.greet .hi{font-size:.8rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--pp);margin-bottom:10px}
.greet .date{font-family:'Bricolage Grotesque',sans-serif;font-size:2.3rem;font-weight:800;line-height:1.05;color:var(--ink)}
.bubble{position:relative;background:#fff;border:2px solid var(--ink);border-radius:16px;padding:12px 14px;margin-top:8px;font-size:.98rem;
 display:inline-block;color:var(--ink)}
/* Prepare card */
.prep{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.prep .num{font-family:'Bricolage Grotesque',sans-serif;font-size:clamp(3rem,4.6vw,4.2rem);font-weight:800;line-height:.95;color:#fff}
.prep .lab{font-size:.85rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--lav)}
.prep .sub{color:#fff;font-size:.95rem}
.calc{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:14px 0 8px;color:#fff}
.calc span:nth-child(odd){background:rgba(255,255,255,.14);border:1.5px solid rgba(255,255,255,.5);border-radius:10px;padding:3px 9px}
.calc b{font-family:'Bricolage Grotesque',sans-serif;font-size:1.05rem}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.step{display:flex;gap:10px;align-items:center;border:2px solid var(--ink);border-radius:14px;padding:10px 12px;background:var(--mist);
 font-size:.9rem;line-height:1.35}
.step .k{flex:none;width:28px;height:28px;border-radius:99px;background:var(--pp);color:#fff;display:flex;align-items:center;
 justify-content:center;font-weight:800;border:2px solid var(--ink)}
.gkey{display:flex;flex-direction:column;gap:3px;margin-top:8px;font-size:.75rem;color:#fff}
.gkey i{display:inline-block;vertical-align:middle;margin-right:6px}
.gkey .kd{width:10px;height:10px;border-radius:99px;background:var(--pp);border:2px solid #fff}
.gkey .kt{width:3px;height:12px;background:#d97706;border-radius:2px;margin:0 9px 0 4px}
.gkey .kb{width:14px;height:8px;background:var(--lilac);border-radius:4px}
@media (max-width:900px){.steps{grid-template-columns:1fr}}
.pill{display:inline-block;background:var(--mango);color:var(--ink);border:2px solid var(--ink);border-radius:999px;padding:2px 12px;
 font-weight:700;margin-top:8px}
/* Week ahead bars */
.week{display:flex;gap:6px;align-items:flex-end;height:190px;padding-top:6px;margin-bottom:10px}
.week .col{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;position:relative;outline:none}
.week .tip{display:none;position:absolute;bottom:calc(100% - 4px);left:50%;transform:translateX(-50%);width:220px;z-index:20;background:var(--ink);
 color:#fff;border-radius:12px;padding:8px 10px;font-size:.8rem;line-height:1.4;box-shadow:3px 3px 0 var(--pp)}
.week .col:hover .tip,.week .col:focus .tip{display:block}.week .col:hover .bar,.week .col:focus .bar{filter:brightness(1.08);outline:3px solid var(--mango)}
.week .col:first-child .tip{left:0;transform:none}.week .col:last-child .tip{left:auto;right:0;transform:none}
.week .bar{width:100%;border:2px solid var(--ink);border-radius:12px 12px 6px 6px;background:var(--lav)}
.week .today .bar{background:var(--pp)}
.week .col{min-width:0}.week .v{font-weight:700;font-size:.85rem;color:var(--ink)}.week .d{font-size:.75rem;line-height:1.25;color:var(--muted);margin-top:4px;text-align:center}
.day{border:2px solid var(--ink);border-radius:14px;padding:10px 12px;background:#fff;margin-bottom:8px}
/* Rings legend, badges, flow */
.legend{display:flex;flex-direction:column;gap:6px;font-size:.92rem;color:var(--ink)}
.legend b{font-family:'Bricolage Grotesque',sans-serif;font-size:1.15rem}
.dot{display:inline-block;width:12px;height:12px;border-radius:99px;border:2px solid var(--ink);margin-right:6px;vertical-align:-1px}
.badges{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px}
.badge{text-align:center;font-size:.8rem;color:var(--muted)}
.badge .m{width:62px;height:62px;margin:0 auto 6px;border-radius:999px;display:flex;align-items:center;justify-content:center;
 font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:1.05rem;border:2px dashed #a59bc4;color:#a59bc4;background:#fff}
.badge.on .m{border:2px solid var(--ink);background:var(--pp);color:#fff;box-shadow:3px 3px 0 var(--ink)}
.badge .n{font-weight:700;color:var(--ink);font-size:.85rem}
/* Impact tiles */
.tiles{display:grid;grid-template-columns:2fr 1fr 1fr;gap:16px;margin-bottom:6px;height:calc(100% - 6px);box-sizing:border-box}
.tile{border:2px solid var(--ink);border-radius:22px;box-shadow:5px 5px 0 var(--ink);padding:16px 18px;background:#fff;color:var(--ink)}
.tile.big{background:var(--pp);color:#fff;grid-row:span 2}
.tile .v{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:2.2rem;line-height:1.05}
.tile.big .v{font-size:4rem}.tile .l{font-weight:600}.tile .s{font-size:.85rem;opacity:.85;margin-top:4px}
.tile.gold{background:var(--butter)}
.tiles.flat .tile.big{grid-row:auto}.tiles.flat .tile.big .v{font-size:3rem}
/* Impact tiles rearrange by the space they have, not the window size */
.tilewrap{container-type:inline-size;height:100%}
@container (max-width:820px){.tiles{grid-template-columns:1fr 1fr}.tile.big{grid-column:span 2;grid-row:auto}}
@container (max-width:420px){.tiles{grid-template-columns:1fr}.tile.big{grid-column:auto}}
/* Kitchen display */
.kitchen .num{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:8rem;line-height:.9;color:#fff}
.kitchen .lab{font-size:1.3rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--lav)}
.kitchen .sub{font-size:1.4rem;color:var(--lav)}
.kday{background:#2e1a5c;border:2px solid #3b1f73;border-radius:18px;padding:18px;text-align:center;color:#fff;display:flex;flex-direction:column;gap:12px}
.kday .d{font-size:1.2rem;line-height:1.2;color:var(--lav)}.kday .v{font-family:'Bricolage Grotesque',sans-serif;font-size:2.4rem;font-weight:800;line-height:1.1}
/* Events */
.events{display:flex;flex-direction:column;gap:6px}
.ev{border:2px solid var(--ink);border-radius:12px;padding:10px 12px;font-size:.88rem;line-height:1.3;background:#fff}
.ev.ev-warning{background:var(--rose)}.ev.ev-badge{background:var(--mist)}.ev.ev-period{background:var(--butter)}
/* Buttons */
.stButton button,.stDownloadButton button,.stFormSubmitButton button,[data-testid="stPageLink"] a,[data-testid="stPopover"] > div > button,
[data-testid="stPopoverButton"]{min-height:44px;border:2px solid var(--ink)!important;
 box-shadow:3px 3px 0 var(--ink);font-weight:600;transition:transform .08s,box-shadow .08s}
[data-testid="stPageLink"] a,[data-testid="stPopover"] > div > button,[data-testid="stPopoverButton"]{display:flex;align-items:center;background:#fff}
/* Collapsible sections in the same outlined style as the cards */
[data-testid="stExpander"] details{border:2px solid var(--ink)!important;border-radius:18px;box-shadow:4px 4px 0 var(--ink);background:#fff}
[data-testid="stExpander"]{margin-bottom:6px}
[data-testid="stExpander"] summary{padding:12px 16px}
[data-testid="stExpanderDetails"]{padding:16px}
.stButton button:hover,.stDownloadButton button:hover,.stFormSubmitButton button:hover{transform:translate(-1px,-1px);box-shadow:4px 4px 0 var(--ink)}
.stButton button:active,.stFormSubmitButton button:active{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--ink)}
[data-testid="stPageLink"] a{background:#fff;border-radius:999px;padding:0 16px}
/* Confetti */
.confetti{position:fixed;inset:0;pointer-events:none;z-index:999999;overflow:hidden}
.confetti i{position:absolute;top:-20px;width:10px;height:16px;border:1.5px solid var(--ink);border-radius:3px;animation:fall 2.6s ease-in forwards}
@keyframes fall{to{transform:translateY(110vh) rotate(720deg);opacity:.9}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
.mascot{animation:bob 3s ease-in-out infinite}.popin{animation:pop .45s ease-out both}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.confetti{display:none}}
</style>"""


def style():
    st.markdown(CSS, unsafe_allow_html=True)


def html(markup):
    # Raw HTML or SVG built by the helpers below
    st.markdown(markup, unsafe_allow_html=True)


def n(v):
    return f"{v:,.0f}"


def header(eyebrow, title, sub=None):
    st.markdown(f'<div class="eyebrow">{escape(eyebrow)}</div>', unsafe_allow_html=True)
    st.title(title, anchor=False)
    if sub:
        st.caption(sub)


def hero(label, value, sub):
    html(f'<div class="hero"><div class="label">{escape(label)}</div><div class="value">{escape(value)}</div>'
         f'<div class="sub">{escape(sub)}</div></div>')


def stat(label, value, sub=""):
    html(f'<div class="stat"><div class="label">{escape(label)}</div><div class="value">{escape(value)}</div>'
         + (f'<div class="sub">{escape(sub)}</div>' if sub else "") + "</div>")


def notice(kind, title, text):
    icon = {"warning": "!", "explained": "i"}.get(kind, "✓")
    html(f'<div class="notice {kind}"><span class="icon" aria-hidden="true">{icon}</span>'
         f'<div><b>{escape(title)}</b> {escape(text)}</div></div>')


def chips(items):
    # Row of rounded labels; items are (text, kind) with kind up, down, gold, dark or ""
    html('<div class="chips">' + "".join(f'<span class="chip {k}">{escape(t)}</span>' for t, k in items) + "</div>")


@st.cache_data(show_spinner=False)
def explain(cond_items):
    # Cached explanation of a forecast, shared by the pages
    return model.explain(dict(cond_items))


# ---------- Mascot ----------

def mascot(mood="hello", size=96):
    # Nasi, a rice bowl with a face; moods: hello (waving), happy, okay, worried
    eyes = ('<path d="M41 50 q6 -7 12 0 M67 50 q6 -7 12 0" stroke="#1e1033" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
            if mood == "happy" else '<circle cx="47" cy="49" r="4.5" fill="#1e1033"/><circle cx="73" cy="49" r="4.5" fill="#1e1033"/>'
            '<circle cx="48.5" cy="47.5" r="1.4" fill="#fff"/><circle cx="74.5" cy="47.5" r="1.4" fill="#fff"/>')
    mouth = {"hello": '<path d="M52 56 q8 9 16 0 z" fill="#1e1033"/>',
             "happy": '<path d="M49 55 q11 13 22 0 z" fill="#1e1033"/><path d="M55 60 q5 3 10 0" stroke="#ff8fab" stroke-width="3" fill="none"/>',
             "okay": '<path d="M53 57 q7 5 14 0" stroke="#1e1033" stroke-width="3" fill="none" stroke-linecap="round"/>',
             "worried": '<path d="M53 60 q7 -6 14 0" stroke="#1e1033" stroke-width="3" fill="none" stroke-linecap="round"/>'}[mood]
    extra = {"hello": '<path d="M104 62 q8 -10 6 -22" stroke="#1e1033" stroke-width="3" fill="none" stroke-linecap="round"/>'
                      '<circle cx="110" cy="37" r="6" fill="#fff" stroke="#1e1033" stroke-width="3"/>',
             "happy": '<path d="M14 22 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#ffb020" stroke="#1e1033" stroke-width="2"/>'
                      '<path d="M100 14 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" fill="#ffb020" stroke="#1e1033" stroke-width="2"/>',
             "okay": "",
             "worried": '<path d="M40 41 l10 3 M80 41 l-10 3" stroke="#1e1033" stroke-width="3" stroke-linecap="round"/>'
                        '<path d="M92 30 q5 8 0 11 q-5 -3 0 -11z" fill="#8ecae6" stroke="#1e1033" stroke-width="2"/>'}[mood]
    return (f'<svg class="mascot" width="{size}" height="{size}" viewBox="0 0 120 120" role="img" aria-label="Nasi the rice bowl, {mood}">'
            '<ellipse cx="60" cy="112" rx="34" ry="5" fill="#1e1033" opacity=".15"/>'
            '<path d="M20 64 C20 26 100 26 100 64 Z" fill="#fff" stroke="#1e1033" stroke-width="3"/>'
            '<ellipse cx="44" cy="35" rx="3" ry="1.6" fill="#ede9fe"/><ellipse cx="62" cy="31" rx="3" ry="1.6" fill="#ede9fe"/>'
            '<ellipse cx="78" cy="37" rx="3" ry="1.6" fill="#ede9fe"/>'
            f'<circle cx="38" cy="57" r="4.5" fill="#ff8fab" opacity=".7"/><circle cx="82" cy="57" r="4.5" fill="#ff8fab" opacity=".7"/>{eyes}{mouth}'
            '<path d="M12 64 H108 C106 90 88 106 60 106 C32 106 14 90 12 64 Z" fill="#6d28d9" stroke="#1e1033" stroke-width="3"/>'
            '<path d="M18 76 Q60 86 102 76" stroke="#ffb020" stroke-width="5" fill="none"/>'
            f'<rect x="44" y="104" width="32" height="7" rx="3" fill="#4c1d95" stroke="#1e1033" stroke-width="3"/>{extra}</svg>')


def mascot_img(mood, size=96):
    # The mascot as an image, for places where inline drawings are not kept
    svg = mascot(mood, size).replace('class="mascot" ', 'xmlns="http://www.w3.org/2000/svg" ')
    return f'<img class="mascot" alt="Nasi the rice bowl" width="{size}" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">'


def greeting(day, period, mood, message, tags, with_mascot=True):
    hour = datetime.now().hour
    hour_word = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    face = mascot(mood, 104) if with_mascot else ""
    html(f'<div class="greet popin">{face}<div><div class="hi">{hour_word} · {escape(period or "")}</div>'
         f'<div class="date">{day:%A %d %B %Y}</div><div class="bubble">{escape(message)}</div></div></div>')
    if tags:
        chips(tags)


# ---------- Prepare card ----------

def _arc(cx, cy, r, a0, a1):
    # SVG path of a circle arc between two angles in degrees (0 = top, clockwise)
    p = lambda a: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 {1 if a1 - a0 > 180 else 0} 1 {x1:.1f} {y1:.1f}"


def plate(prepare, expected, lo, hi):
    # Plate-shaped gauge: the likely range as a band, the expected number as a tick and the amount to prepare as a dot
    d0, d1 = min(lo, prepare, expected) * 0.94, max(hi, prepare, expected) * 1.03
    ang = lambda v: -120 + 240 * (v - d0) / (d1 - d0)
    ax, ay = 90 + 62 * math.sin(math.radians(ang(prepare))), 90 - 62 * math.cos(math.radians(ang(prepare)))
    ex0, ey0 = 90 + 52 * math.sin(math.radians(ang(expected))), 90 - 52 * math.cos(math.radians(ang(expected)))
    ex1, ey1 = 90 + 72 * math.sin(math.radians(ang(expected))), 90 - 72 * math.cos(math.radians(ang(expected)))
    return ('<svg width="150" height="150" viewBox="0 0 180 180" role="img" aria-label="Plate gauge" style="flex:none">'
            '<circle cx="92" cy="92" r="84" fill="#1e1033"/><circle cx="90" cy="90" r="84" fill="#fff" stroke="#1e1033" stroke-width="3"/>'
            '<circle cx="90" cy="90" r="44" fill="#f6f3ff" stroke="#ddd6fe" stroke-width="2" stroke-dasharray="4 4"/>'
            f'<path d="{_arc(90, 90, 62, -120, 120)}" stroke="#ede9fe" stroke-width="14" fill="none" stroke-linecap="round"/>'
            f'<path d="{_arc(90, 90, 62, ang(lo), ang(hi))}" stroke="#c4b5fd" stroke-width="14" fill="none" stroke-linecap="round"/>'
            f'<line x1="{ex0:.1f}" y1="{ey0:.1f}" x2="{ex1:.1f}" y2="{ey1:.1f}" stroke="#d97706" stroke-width="4" stroke-linecap="round"/>'
            f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="10" fill="#6d28d9" stroke="#1e1033" stroke-width="3"/>'
            '<text x="90" y="84" text-anchor="middle" font-size="12" fill="#4b4266" font-family="Inter,sans-serif">expected</text>'
            f'<text x="90" y="106" text-anchor="middle" font-size="22" font-weight="800" fill="#1e1033" '
            f'font-family="Bricolage Grotesque,Segoe UI,sans-serif">{n(round(expected, -1))}</text></svg>')


def prepare_card(prepare, expected, lo, hi, level):
    # The amount to prepare, and how it is built: expected sales plus a safety margin for the chosen chance of enough food
    margin = prepare - round(expected, -1)
    key = ('<div class="gkey"><span><i class="kd"></i>prepare</span><span><i class="kt"></i>expected</span>'
           '<span><i class="kb"></i>likely range</span></div>')
    html(f'<div class="prep popin"><div>{plate(prepare, expected, lo, hi)}{key}</div><div><div class="lab">Prepare today</div>'
         f'<div class="num">{n(prepare)}</div><div class="sub">meals</div></div></div>'
         f'<div class="calc"><span>Expected to sell <b>{n(round(expected, -1))}</b></span><span>{"+" if margin >= 0 else "−"}</span>'
         f'<span>safety margin <b>{n(abs(margin))}</b></span></div>'
         f'<div class="sub" style="color:#fff;font-size:.9rem">The margin gives enough food on about {level} % of days. '
         f'Sales will most likely be between <b>{n(round(lo, -1))}</b> and <b>{n(round(hi, -1))}</b>.</div>')


def rings(r):
    # Three rings for this week: days with enough food, days with low leftovers, days recorded
    parts = [(r["enough"], PURPLE, 64), (r["low"], MANGO, 48), (r["recorded"], PINK, 32)]
    svg = ['<svg width="140" height="140" viewBox="5 5 140 140" role="img" aria-label="This week rings">']
    for value, colour, radius in parts:
        frac = min(value / r["open_days"], 1) if r["open_days"] else 0
        svg.append(f'<circle cx="75" cy="75" r="{radius}" stroke="#ede9fe" stroke-width="12" fill="none"/>')
        if frac >= 0.999:
            svg.append(f'<circle cx="75" cy="75" r="{radius}" stroke="{colour}" stroke-width="12" fill="none"/>')
        elif frac > 0:
            svg.append(f'<path d="{_arc(75, 75, radius, 0, 360 * frac)}" stroke="{colour}" stroke-width="12" fill="none" stroke-linecap="round"/>')
    svg.append("</svg>")
    d = r["open_days"]
    legend = (f'<div class="legend"><div><span class="dot" style="background:{PURPLE}"></span><b>{r["enough"]}/{d}</b> enough food</div>'
              f'<div><span class="dot" style="background:{MANGO}"></span><b>{r["low"]}/{d}</b> low leftovers</div>'
              f'<div><span class="dot" style="background:{PINK}"></span><b>{r["recorded"]}/{d}</b> recorded</div></div>')
    html(f'<div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">{"".join(svg)}{legend}</div>')


def outlook(frame, today, reasons=None):
    # Bars for the days ahead, today highlighted; pointing at (or tabbing to) a bar shows its likely range and reasons
    import insights
    top = frame["Forecast"].max() or 1
    cols = []
    for r in frame.itertuples():
        cls = "col today" if r.Date == today else "col"
        tag = "today" if r.Date == today else {"Mid-Semester Break": "Mid-sem break", "Semester Break": "Sem break"}.get(r.Period, r.Period)
        lo, hi = insights.likely_range(r.Forecast)
        why = (reasons or {}).get(r.Date)
        tip = (f'<div class="tip" role="tooltip"><b>{r.Date:%A %d %b}</b><br>Expected {n(round(r.Forecast, -1))}<br>'
               f'Most likely {n(round(lo, -1))} – {n(round(hi, -1))}<br>'
               + (f"Why: {escape(why)}" if why else "Reasons are on their way...") + "</div>")
        cols.append(f'<div class="{cls}" tabindex="0">{tip}<div class="v">{n(round(r.Forecast, -1))}</div>'
                    f'<div class="bar" style="height:{max(r.Forecast / top, 0.05) * 130:.0f}px"></div>'
                    f'<div class="d"><b>{r.Date:%a %d}</b><br>{escape(tag)}</div></div>')
    html(f'<div class="week">{"".join(cols)}</div>')


# ---------- Results page visuals ----------

def tiles(items, animate=True, columns=None, flat=False):
    # Impact tiles with numbers that count up the first time they are shown; items are dicts with
    # value, decimals, prefix, suffix, label, sub and kind (big, gold or "")
    cells = []
    for i, t in enumerate(items):
        shown = f"{t.get('prefix', '')}{t['value']:,.{t.get('decimals', 0)}f}{t.get('suffix', '')}" if t["value"] is not None else "–"
        attrs = (f' data-count="{t["value"]}" data-dec="{t.get("decimals", 0)}" data-pre="{escape(t.get("prefix", ""))}"'
                 f' data-suf="{escape(t.get("suffix", ""))}"') if animate and t["value"] is not None and not t.get("static") else ""
        cells.append(f'<div class="tile {t.get("kind", "")}"><div class="v"{attrs}>{escape(shown)}</div>'
                     f'<div class="l">{escape(t["label"])}</div>' + (f'<div class="s">{escape(t["sub"])}</div>' if t.get("sub") else "") +
                     f'{mascot_img(t["art"], 110) if t.get("art") else ""}</div>')
    grid = f' style="grid-template-columns:{columns}"' if columns else ""
    st.html(f'<div class="tilewrap"><div class="tiles{" flat" if flat else ""}"{grid}>{"".join(cells)}</div></div>')
    if animate:
        # A hidden helper frame counts the numbers up on the page, unless the viewer prefers less motion
        components.html("""<script>
var w=window.parent,doc=w.document;
function run(){if(w.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
doc.querySelectorAll('[data-count]:not([data-done])').forEach(function(el){
 el.setAttribute('data-done','1');var end=parseFloat(el.dataset.count),dec=+el.dataset.dec,t0=null;
 function f(v){return el.dataset.pre+v.toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec})+el.dataset.suf;}
 function step(t){if(!t0)t0=t;var p=Math.min((t-t0)/1200,1);el.textContent=f(end*(1-Math.pow(1-p,3)));if(p<1)w.requestAnimationFrame(step);}
 w.requestAnimationFrame(step);});}
setTimeout(run,150);</script>""", height=0)


LEFTOVER_BINS = [(300, "under 300", MIST), (600, "300–600", LILAC), (900, "600–900", "#8b5cf6"), (math.inf, "over 900", "#4c1d95")]


def heatmap(out, closed=(), today=None, end=None, min_weeks=8):
    # Calendar of the open days from the first recorded week to the end of the period (or today, if later): Monday to
    # Saturday down, weeks across. Recorded days are coloured by leftovers or marked when food ran out; the next day to
    # record is outlined and later days are empty squares, so the calendar fills up as days are recorded
    if out.empty:
        return
    today = pd.Timestamp(today) if today is not None else out["Date"].iloc[-1] + pd.Timedelta(days=1)
    first = out["Date"].iloc[0] - pd.Timedelta(days=out["Date"].iloc[0].dayofweek)
    last = max(out["Date"].iloc[-1], today, pd.Timestamp(end) if end is not None else today)
    weeks = max((last - first).days // 7 + 1, min_weeks)
    s, g, left, top = 22, 5, 34, 22
    width, height = left + weeks * (s + g), top + 6 * (s + g)
    svg = [f'<svg viewBox="0 0 {width} {height}" style="width:100%;max-width:{int(width * 1.6)}px;height:auto" role="img" '
           f'aria-label="Leftover calendar">']
    for i, name in [(0, "Mon"), (2, "Wed"), (4, "Fri")]:
        svg.append(f'<text x="0" y="{top + i * (s + g) + 15}" font-size="11" fill="#4b4266">{name}</text>')
    month = None
    for w in range(weeks):
        d = first + pd.Timedelta(days=7 * w)
        if d.month != month:
            month = d.month
            svg.append(f'<text x="{left + w * (s + g)}" y="12" font-size="11" fill="#4b4266">{d:%b}</text>')
    closed = {pd.Timestamp(c) for c in closed}
    recorded = {r.Date: r for r in out.itertuples()}
    for i in range(weeks * 7):
        day = first + pd.Timedelta(days=i)
        if day.dayofweek == 6 or day < out["Date"].iloc[0]:
            continue
        x, y = left + (i // 7) * (s + g), top + day.dayofweek * (s + g)
        box = f'x="{x}" y="{y}" width="{s}" height="{s}" rx="6"'
        if day in recorded:
            r = recorded[day]
            if r.RanOut:
                fill, what = CORAL, "food ran out"
            else:
                fill = next(c for limit, _, c in LEFTOVER_BINS if r.Leftover < limit)
                what = f"{n(r.Leftover)} left over"
            svg.append(f'<rect {box} fill="{fill}" stroke="#1e1033" stroke-width="1.5"><title>{day:%a %d %b}: {what}</title></rect>')
        elif day in closed:
            svg.append(f'<rect {box} fill="none" stroke="#a59bc4" stroke-dasharray="3 2"><title>{day:%a %d %b}: closed</title></rect>')
        elif day == today:
            svg.append(f'<rect {box} fill="#fff" stroke="{PURPLE}" stroke-width="2.5"><title>{day:%a %d %b}: next day to record'
                       f'</title></rect>')
        else:
            svg.append(f'<rect {box} fill="#f6f3ff" stroke="#ddd6fe" stroke-width="1.5"><title>{day:%a %d %b}: not recorded yet'
                       f'</title></rect>')
    svg.append("</svg>")
    dot = '<span style="margin-right:12px"><span class="dot" style="background:{};border-color:{}"></span>{}</span>'
    key = "".join(dot.format(c, INK, lab) for _, lab, c in LEFTOVER_BINS)
    key += dot.format(CORAL, INK, "food ran out") + dot.format("#fff", PURPLE, "next day to record")
    key += dot.format("#f6f3ff", LAVENDER, "not recorded yet")
    html(f'<div style="overflow-x:auto">{"".join(svg)}</div><div class="endnote" style="font-size:.82rem;color:#4b4266;margin-top:8px">'
         f'Leftovers: {key}</div>')


def badge_grid(items):
    cells = [f'<div class="badge{" on" if b["earned"] else ""}" title="{escape(b["rule"])}"><div class="m">{escape(b["mark"])}</div>'
             f'<div class="n">{escape(b["name"])}</div><div>{escape(b["rule"])}</div><div><b>{escape(b["progress"])}</b></div></div>'
             for b in items]
    html(f'<div class="badges">{"".join(cells)}</div>')


def review_svg(rev):
    # Shareable week-in-review card as a standalone SVG image
    top = max(rev["daily"]) or 1
    bars = "".join(f'<rect x="{60 + i * 72}" y="{430 - 120 * v / top:.0f}" width="52" height="{120 * v / top:.0f}" rx="8" '
                   f'fill="{"#ffb020" if v == top else "#8b5cf6"}" stroke="#1e1033" stroke-width="2"/>'
                   f'<text x="{86 + i * 72}" y="452" text-anchor="middle" font-size="14" fill="#ddd6fe">{lab}</text>'
                   for i, (v, lab) in enumerate(zip(rev["daily"], rev["labels"])))
    b, sh, sc = rev["busiest"], rev["sharpest"], rev["score"]
    goal = max(round(rev["leftover"] * 0.9 / 500) * 500, 500)
    font = "font-family=\"Bricolage Grotesque,Segoe UI,Arial,sans-serif\""
    score = f'{sc["team"]} – {sc["forecast"]}' if sc["team"] + sc["forecast"] + sc["tie"] else "no guesses"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="540" height="760" viewBox="0 0 540 760">'
            f'<rect width="540" height="760" rx="32" fill="#1a0b3d"/>'
            f'<text x="40" y="58" font-size="15" fill="#c4b5fd" letter-spacing="3" {font}>PLATEPLAN · WEEK {rev["monday"]:%V}</text>'
            f'<text x="40" y="104" font-size="22" fill="#fff" {font}>This week the canteen served</text>'
            f'<text x="40" y="178" font-size="76" font-weight="800" fill="#ffb020" {font}>{n(rev["sold"])}</text>'
            f'<text x="40" y="214" font-size="20" fill="#ddd6fe" {font}>meals across {rev["days"]} days · {rev["monday"]:%d %b}</text>'
            f'<text x="40" y="272" font-size="18" fill="#fff" {font}>Busiest: {b["Date"]:%A}, {n(b["Sold"])} meals</text>'
            f'{bars}'
            f'<rect x="30" y="480" width="480" height="104" rx="20" fill="#2e1a5c" stroke="#3b1f73" stroke-width="2"/>'
            f'<text x="52" y="512" font-size="14" fill="#c4b5fd" letter-spacing="2" {font}>SHARPSHOOTER DAY</text>'
            f'<text x="52" y="548" font-size="22" fill="#fff" {font}>{sh["Date"]:%A}: off by only {n(rev["sharp_gap"])} meals</text>'
            f'<text x="52" y="572" font-size="15" fill="#ddd6fe" {font}>{n(sh["Expected"])} forecast, {n(sh["Sold"])} sold</text>'
            f'<text x="40" y="626" font-size="14" fill="#c4b5fd" letter-spacing="2" {font}>THE SCORECARD</text>'
            f'<text x="40" y="664" font-size="26" font-weight="800" fill="#fff" {font}>{rev["enough"]} of {rev["days"]}</text>'
            f'<text x="40" y="686" font-size="13" fill="#ddd6fe" {font}>days with enough food</text>'
            f'<text x="200" y="664" font-size="26" font-weight="800" fill="#fff" {font}>{n(rev["leftover"])}</text>'
            f'<text x="200" y="686" font-size="13" fill="#ddd6fe" {font}>meals left over</text>'
            f'<text x="360" y="664" font-size="26" font-weight="800" fill="#fff" {font}>{score}</text>'
            f'<text x="360" y="686" font-size="13" fill="#ddd6fe" {font}>team vs forecast</text>'
            f'<text x="40" y="732" font-size="16" fill="#ffb020" {font}>Next week\'s goal: under {n(goal)} left over</text></svg>')


def dial(value, top, label, text, lower_better=False):
    # Half-circle dial; the filled part grows as the figure gets better
    frac = min(max(value / top, 0), 1)
    frac = 1 - frac if lower_better else frac
    return (f'<div class="stat" style="text-align:center"><div class="label">{escape(label)}</div>'
            f'<svg width="150" height="78" viewBox="0 0 150 78" role="img" aria-label="{escape(label)} {escape(text)}">'
            f'<path d="{_arc(75, 78, 60, -90, 90)}" stroke="#ede9fe" stroke-width="14" fill="none" stroke-linecap="round"/>'
            + (f'<path d="{_arc(75, 78, 60, -90, -90 + 180 * frac)}" stroke="#6d28d9" stroke-width="14" fill="none" stroke-linecap="round"/>'
               if frac > 0.005 else "")
            + f'<text x="75" y="76" text-anchor="middle" font-size="20" font-weight="800" fill="#1e1033" '
            f'font-family="Bricolage Grotesque,Segoe UI,sans-serif">{escape(text)}</text></svg></div>')


def confetti(count=60):
    # Short burst of falling paper pieces (hidden when the viewer prefers less motion)
    rng = np.random.default_rng(len(st.session_state))
    colours = [PURPLE, MANGO, LILAC, "#ff8fab", "#fff"]
    pieces = "".join(f'<i style="left:{rng.uniform(0, 100):.1f}%;background:{colours[i % 5]};animation-delay:{rng.uniform(0, .6):.2f}s;'
                     f'animation-duration:{rng.uniform(2, 3.2):.2f}s"></i>' for i in range(count))
    html(f'<div class="confetti" aria-hidden="true">{pieces}</div>')


def events(items):
    html('<div class="events">' + "".join(f'<div class="ev ev-{k}">{escape(t)}</div>' for _, k, t in items) + "</div>")


# ---------- Charts ----------

def bar_height(bars):
    # Plot height that gives each bar and its label enough room
    return 36 * bars


def chart(spec, height):
    # Draw a chart at a fixed height in pixels (plot plus title, axis and legend), so it never gets squeezed;
    # no background of its own, so it sits cleanly on its card
    spec = spec.properties(padding={"top": 0, "left": 0, "right": 6, "bottom": 0})
    spec = spec.configure(background="transparent", autosize=alt.AutoSizeParams(type="fit", contains="padding")).configure_legend(padding=0)
    st.altair_chart(spec, width="stretch", height=height)


def contribution_chart(contrib, cond, names, title):
    # Horizontal bars: how much each factor pushed the number up or down, in meals
    def label(var):
        v = cond.get(var)
        if isinstance(v, str):
            return f"{names[var]}: {v}"
        if var == "Price_per_meal":
            return f"{names[var]}: RM {v:.2f}"
        return f"{names[var]}: {n(v)} meals"
    data = pd.DataFrame({"Meals": contrib.values, "Factor": [f"{label(k)}  ({v:+,.0f})" for k, v in contrib.items()]})
    data = data.reindex(data.Meals.abs().sort_values(ascending=False).index)
    data["Effect"] = np.where(data.Meals >= 0, "Raises the number", "Lowers the number")
    return alt.Chart(data).mark_bar(cornerRadius=4, stroke=INK, strokeWidth=1).encode(
        x=alt.X("Meals:Q", title="Meals, compared with a typical day"),
        y=alt.Y("Factor:N", sort=list(data.Factor), title=None, axis=alt.Axis(labelLimit=380, labelOverlap=False)),
        color=alt.Color("Effect:N", scale=alt.Scale(domain=["Raises the number", "Lowers the number"], range=[BLUE, ORANGE]),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Factor", alt.Tooltip("Meals:Q", format="+,.0f")]).properties(title=title, height=bar_height(len(data)))


def sold_vs_forecast(frame, extra=None, domain=None):
    # Line chart of meals sold and forecast per day, with the likely range as a shaded band when given
    frame = frame.copy()
    if len(frame) <= 31 and domain is None:
        # A few days: one label per day
        frame["Day"] = frame["Date"].dt.strftime("%a %d %b")
        x = alt.X("Day:O", sort=list(frame["Day"]), title=None, axis=alt.Axis(labelAngle=0 if len(frame) <= 10 else -45))
    else:
        scale = alt.Scale(domain=[d.isoformat() for d in domain]) if domain else alt.Undefined
        x = alt.X("Date:T", title=None, scale=scale, axis=alt.Axis(format="%d %b", tickMinStep=86_400_000, labelOverlap=True))
    when = alt.Tooltip("Date:T", title="Day", format="%a %d %b %Y")
    layers = []
    if "Low" in frame:
        layers.append(alt.Chart(frame.reset_index(drop=True)).mark_area(opacity=0.18, color=BLUE).encode(
            x=x, y=alt.Y("Low:Q", title="Meals"), y2="High:Q",
            tooltip=[when, alt.Tooltip("Low:Q", title="Expected range from", format=",.0f"),
                     alt.Tooltip("High:Q", title="Expected range to", format=",.0f")]))
    series = ["Meals sold", "Forecast"] + ([extra] if extra else [])
    long = frame.melt([c for c in ("Date", "Day", "Reasons") if c in frame], value_vars=series, var_name="Series", value_name="Meals")
    why = [alt.Tooltip("Reasons:N", title="Main reasons for the forecast")] if "Reasons" in frame else []
    layers.append(alt.Chart(long).mark_line(point=len(frame) < 40, strokeWidth=2.5).encode(
        x=x, y=alt.Y("Meals:Q", title="Meals"),
        color=alt.Color("Series:N", scale=alt.Scale(domain=series, range=[BLUE, ORANGE, GREY][:len(series)]),
                        legend=alt.Legend(orient="bottom", title=None, labelLimit=300)),
        strokeDash=alt.StrokeDash("Series:N", scale=alt.Scale(domain=series, range=[[1, 0], [6, 3], [2, 2]][:len(series)]),
                                  legend=None),
        tooltip=[when, alt.Tooltip("Series:N", title="Line"), alt.Tooltip("Meals:Q", format=",.0f")] + why))
    return alt.layer(*layers).properties(height=300)

