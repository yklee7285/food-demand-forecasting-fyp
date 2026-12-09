"""Shared look: theme styles, cards, notices, charts and the drawn visuals (mascot, gauge, calendar, streak)."""
import base64
import math
from datetime import datetime
from html import escape

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import art
import model

# Colours: purple main colour, mango for targets and things to press, coral only for alerts (food running out, waste),
# amber for "lowers the number" in charts, soft grey-purple for secondary lines, ink for outlines
PURPLE, AMBER, GREY, MUTED, INK = "#6d28d9", "#d97706", "#a59bc4", "#4b4266", "#1e1033"
MANGO, LILAC, LAVENDER, MIST = "#ffb020", "#c4b5fd", "#ddd6fe", "#ede9fe"
DARK, DARK2, PINK, CORAL = "#1a0b3d", "#2e1a5c", "#ff8fab", "#e5484d"
BLUE, ORANGE = PURPLE, AMBER   # names used by the chart helpers

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Inter:wght@400;500;600;700&family=Patrick+Hand&display=swap');
:root{--ink:#1e1033;--pp:#6d28d9;--pp2:#4c1d95;--lilac:#c4b5fd;--lav:#ddd6fe;--mist:#ede9fe;--mango:#ffb020;--butter:#fff1c9;
--peach:#ffe2cf;--coral:#e5484d;--rose:#ffeceb;--muted:#4b4266;--dark:#1a0b3d}
.stApp{background-color:#f6f3ff;background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%2244%22%20height%3D%2244%22%20fill%3D%22%23ddd6fe%22%3E%3Cellipse%20cx%3D%229%22%20cy%3D%2210%22%20rx%3D%223.2%22%20ry%3D%221.8%22%20transform%3D%22rotate%28-30%209%2010%29%22/%3E%3Cellipse%20cx%3D%2232%22%20cy%3D%2230%22%20rx%3D%223.2%22%20ry%3D%221.8%22%20transform%3D%22rotate%2825%2032%2030%29%22/%3E%3C/svg%3E");background-size:44px 44px}
.block-container{max-width:1180px;padding-top:3.2rem}
h1,h2,h3,.big,.display{font-family:'Bricolage Grotesque','Segoe UI',sans-serif!important;letter-spacing:-.01em}
/* Sticker cards: keyed containers named card_*, hero_*, butter_*, dark_* */
div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],div[class*="st-key-dark_"],div[class*="st-key-peach_"],
[data-testid="stTabPanel"]{border:2px solid var(--ink);border-radius:24px;box-shadow:5px 5px 0 var(--ink);padding:20px;
 background:#fff;margin-bottom:6px;box-sizing:border-box;justify-content:flex-start}
/* Even inner spacing: no extra space above a card's headings or below a block of drawn content */
:is(div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],div[class*="st-key-dark_"],div[class*="st-key-peach_"],
 [data-testid="stTabPanel"]) :is(h1,h2,h3,h4){padding-top:0;text-box:trim-both cap alphabetic}
/* Text at the very top or bottom of a block is trimmed to its letters, so the visible gap equals the padding on every side */
:is(div[class*="st-key-card_"],div[class*="st-key-hero_"],div[class*="st-key-butter_"],[data-testid="stTabPanel"],[data-testid="stExpanderDetails"] > div)
 > [data-testid="stElementContainer"]:last-child :is(p,li):last-child,
:is(.stat,.tile) > :last-child{text-box:trim-end cap alphabetic}
:is(.stat,.tile) > :first-child{text-box:trim-start cap alphabetic}
.ev,.bubble,.notice > div,.greet .hi,.endnote,
[role="dialog"] h2 p,[data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] p:last-child,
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
.stat,.tile{display:flex;flex-direction:column;justify-content:flex-start}
.stat .label{font-size:.85rem;color:var(--muted);font-weight:600}
.stat.flat{border:none!important;box-shadow:none!important;padding:0!important;min-height:0!important;height:auto!important;margin-bottom:10px;background:none}
.stat .value{font-family:'Bricolage Grotesque',sans-serif;font-size:2rem;font-weight:800;line-height:1.15;color:var(--ink)}
.stat .sub{font-size:.85rem;color:var(--muted)}
.notice{display:flex;gap:12px;align-items:center;border:1.5px solid var(--ink);border-radius:18px;padding:14px 16px;margin:0 0 12px;
 line-height:1.5;font-size:.95rem}
.notice .icon{flex:none;width:26px;height:26px;border-radius:999px;display:flex;align-items:center;justify-content:center;font-weight:800;
 border:2px solid var(--ink)}
.notice.ok{background:#fff}.notice.ok .icon{background:var(--mist);color:var(--pp)}
.notice.warning{background:var(--rose)}.notice.warning .icon{background:var(--coral);color:#fff}
.notice.explained{background:#f3f0fa}.notice.explained .icon{background:var(--lav);color:var(--ink)}
/* Chips */
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 10px}
.chip{display:inline-flex;align-items:center;gap:6px;border:none;border-radius:999px;padding:4px 12px;font-weight:600;
 font-size:.88rem;background:var(--mist);color:var(--ink)}
.chip,.chip *{color:var(--ink)!important}.chip.up{background:var(--mist)}.chip.down{background:var(--peach)}.chip.gold{background:var(--mango)}.chip.dark{background:var(--ink)}.chip.dark,.chip.dark *{color:#fff!important}
/* Greeting */
.greet{display:flex;gap:18px;align-items:center}
.greet .hi{font-size:.8rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--pp);margin-bottom:6px}
.greet .date{font-family:'Bricolage Grotesque',sans-serif;font-size:clamp(1.5rem,2.4vw,2rem);font-weight:800;line-height:1.05;color:var(--ink)}
.bubble{position:relative;background:#fff;border:2px solid var(--ink);border-radius:16px;padding:12px 14px;margin-top:8px;font-size:.98rem;
 display:inline-block;color:var(--ink)}
/* Prepare card */
.prep{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.prep .num{font-family:'Bricolage Grotesque',sans-serif;font-size:clamp(3rem,4.6vw,4.2rem);font-weight:800;line-height:.95;color:#fff}
.prep .lab{font-size:.85rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--lav)}
.prep .sub{color:#fff;font-size:.95rem}
.calc{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:14px 0 8px;color:#fff}
.calc span{padding:0}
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
.kitchen .num{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:clamp(6rem,13vw,11rem);line-height:.9;color:#fff}
.kitchen .lab{font-size:1.3rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--lav)}
.kitchen .sub{font-size:1.4rem;color:var(--lav)}
/* Events */
.events{display:flex;flex-direction:column;gap:6px}
.ev{border:2px solid var(--ink);border-radius:12px;padding:10px 12px;font-size:.88rem;line-height:1.3;background:#fff}
.ev.ev-warning{background:var(--rose)}.ev.ev-badge{background:var(--mist)}.ev.ev-period{background:var(--butter)}
/* Buttons */
.stButton button,.stDownloadButton button,.stFormSubmitButton button,[data-testid="stPageLink"] a,[data-testid="stPopover"] > div > button,
[data-testid="stPopoverButton"]{min-height:44px;border:1.5px solid var(--ink)!important;
 box-shadow:none;font-weight:600;transition:transform .08s,box-shadow .08s,background .08s}
/* One strong style for the main action on a page; other buttons stay light */
[data-testid="stBaseButton-primary"]{border-width:2px!important;box-shadow:3px 3px 0 var(--ink)}
[data-testid="stPageLink"] a,[data-testid="stPopover"] > div > button,[data-testid="stPopoverButton"]{display:flex;align-items:center;background:#fff}
/* Collapsible sections in the same outlined style as the cards */
[data-testid="stExpander"] details{border:2px solid var(--ink)!important;border-radius:18px;box-shadow:4px 4px 0 var(--ink);background:#fff}
[data-testid="stExpander"]{margin-bottom:6px}
[data-testid="stExpander"] summary{padding:12px 16px}
[data-testid="stExpanderDetails"]{padding:16px}
.stButton button:hover,.stDownloadButton button:hover,[data-testid="stPopoverButton"]:hover,[data-testid="stPageLink"] a:hover{background:var(--mist)}
[data-testid="stBaseButton-primary"]:hover{transform:translate(-1px,-1px);box-shadow:4px 4px 0 var(--ink)}
[data-testid="stBaseButton-primary"]:active{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--ink)}
/* Narrow screens (tablets): rows of cards stack, rows of number cards become two across; labels wrap instead of being cut */
@media (max-width:1000px){
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > div[class*="st-key-"]){flex-wrap:wrap}
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > div[class*="st-key-"]):not(:has(.stat)) > [data-testid="stColumn"]{flex:1 1 100%!important;min-width:100%!important}
 [data-testid="stHorizontalBlock"]:has(.stat){flex-wrap:wrap}
 [data-testid="stHorizontalBlock"]:has(.stat) > [data-testid="stColumn"]{flex:1 1 calc(50% - 1rem)!important;min-width:calc(50% - 1rem)!important}}
[data-testid="stCheckbox"] label :is(p,div){white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
/* No extra space under a notice that ends a card */
div[class*="st-key-card_"] [data-testid="stElementContainer"]:last-child .notice{margin-bottom:0}
/* Tabs as clear, larger buttons */
[data-testid="stTabs"] [role="tab"]{font-size:1rem;font-weight:600;padding:8px 16px;border-radius:999px}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:var(--mist)}
/* No chart toolbar on cards where the chart is clicked to open a day */
div[class*="st-key-card_days"] [data-testid="stElementToolbar"],div[class*="st-key-card_streak"] [data-testid="stElementToolbar"]{display:none}
[data-testid="stPageLink"] a{background:#fff;border-radius:999px;padding:0 16px}
/* Confetti */
.confetti{position:fixed;inset:0;pointer-events:none;z-index:999999;overflow:hidden}
.confetti i{position:absolute;top:-20px;width:10px;height:16px;border:1.5px solid var(--ink);border-radius:3px;animation:fall 2.6s ease-in forwards}
@keyframes fall{to{transform:translateY(110vh) rotate(720deg);opacity:.9}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.08)}100%{transform:scale(1);opacity:1}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
.mascot{animation:bob 3s ease-in-out infinite}.popin{animation:pop .45s ease-out both}
/* The walkthrough button stands out on the purple plan card */
div[class*="st-key-open_walkthrough"] button{background:var(--mango)!important;border-width:2px!important;box-shadow:3px 3px 0 var(--ink)}
div[class*="st-key-open_walkthrough"] button :is(p,span,div){color:var(--ink)!important}
/* Steam over the plan number */
.steamy{position:relative;display:inline-block}
.steamy .steam{position:absolute;left:100%;top:-14px;margin-left:4px;opacity:0;animation:steam 2.6s ease-out .9s 2}
@keyframes steam{0%{opacity:0;transform:translateY(8px)}35%{opacity:.9}100%{opacity:0;transform:translateY(-10px)}}
/* Academic-period tray next to the period name */
.greet .hi .tray,.kitchen .tray{vertical-align:middle;margin-right:8px}
/* Food doodles behind the greeting card */
div[class*="st-key-card_greet"]{background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%22140%22%20height%3D%22140%22%20fill%3D%22none%22%20stroke%3D%22%23ddd6fe%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%3E%3Cellipse%20cx%3D%2220%22%20cy%3D%2222%22%20rx%3D%225%22%20ry%3D%223%22%20transform%3D%22rotate%28-30%2020%2022%29%22/%3E%3Cellipse%20cx%3D%2234%22%20cy%3D%2216%22%20rx%3D%225%22%20ry%3D%223%22%20transform%3D%22rotate%2820%2034%2016%29%22/%3E%3Cpath%20d%3D%22M70%2012%20L104%2040%20M76%208%20L108%2034%22/%3E%3Cpath%20d%3D%22M24%2084%20C30%2070%2048%2070%2052%2082%20C46%2078%2034%2078%2024%2084Z%22/%3E%3Cpath%20d%3D%22M52%2082%20L58%2078%22/%3E%3Cpath%20d%3D%22M92%2090%20H118%20V102%20C118%20110%20112%20114%20105%20114%20C98%20114%2092%20110%2092%20102Z%22/%3E%3Cpath%20d%3D%22M118%2094%20C126%2094%20126%20104%20118%20104%22/%3E%3Cpath%20d%3D%22M100%2084%20C98%2080%20102%2078%20100%2074%20M108%2084%20C106%2080%20110%2078%20108%2074%22/%3E%3Cellipse%20cx%3D%2240%22%20cy%3D%22122%22%20rx%3D%225%22%20ry%3D%223%22%20transform%3D%22rotate%2835%2040%20122%29%22/%3E%3Cellipse%20cx%3D%22128%22%20cy%3D%2262%22%20rx%3D%225%22%20ry%3D%223%22/%3E%3C/svg%3E");background-size:140px 140px}
/* Rice grains for the streak */
.grains{display:inline-flex;gap:5px;align-items:center;vertical-align:middle;margin-right:10px}
.grain{width:12px;height:20px;border-radius:50%;background:var(--pp);border:1.5px solid var(--ink);transform:rotate(25deg)}
.grain.out{background:var(--coral)}
.grain.pop{animation:grain .45s ease-out both}
@keyframes grain{0%{transform:rotate(25deg) scale(0)}70%{transform:rotate(25deg) scale(1.25)}100%{transform:rotate(25deg) scale(1)}}
.streakline{display:flex;align-items:center;flex-wrap:wrap;gap:6px;font-weight:600;margin:-4px 0 2px}
/* Wok instead of the spinning circle while something is being worked out */
[data-testid="stSpinnerIcon"],[data-testid="stSpinner"] :is(i,svg){display:none!important}
[data-testid="stSpinner"] > div{display:flex;align-items:center;gap:10px}
[data-testid="stSpinner"] > div::before{content:"";width:44px;height:34px;flex:none;background:url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI0NCIgaGVpZ2h0PSIzNCIgdmlld0JveD0iMCAwIDQ0IDM0Ij48ZyBmaWxsPSIjZmZiMDIwIiBzdHJva2U9IiMxZTEwMzMiIHN0cm9rZS13aWR0aD0iMS41Ij48ZWxsaXBzZSBjeD0iMTQiIGN5PSI2IiByeD0iMyIgcnk9IjIiLz48ZWxsaXBzZSBjeD0iMjIiIGN5PSIzIiByeD0iMyIgcnk9IjIiLz48ZWxsaXBzZSBjeD0iMjkiIGN5PSI3IiByeD0iMyIgcnk9IjIiLz48L2c+PHBhdGggZD0iTTQgMTYgSDM0IEMzMyAyNiAyNiAzMSAxOSAzMSBDMTIgMzEgNSAyNiA0IDE2WiIgZmlsbD0iIzZkMjhkOSIgc3Ryb2tlPSIjMWUxMDMzIiBzdHJva2Utd2lkdGg9IjIiLz48cGF0aCBkPSJNMzQgMTggSDQzIiBzdHJva2U9IiMxZTEwMzMiIHN0cm9rZS13aWR0aD0iMyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIi8+PC9zdmc+") no-repeat center/contain;
 animation:toss .8s ease-in-out infinite;transform-origin:70% 80%}
@keyframes toss{0%,100%{transform:rotate(0)}50%{transform:rotate(-10deg) translateY(-3px)}}
/* "Food ran out" stamp in the day pop-up */
.stamp{display:inline-block;border:3px solid var(--coral);color:var(--coral);border-radius:10px;padding:4px 12px;font-weight:800;
 letter-spacing:.06em;transform:rotate(-6deg);font-family:'Bricolage Grotesque',sans-serif;animation:stamp .45s cubic-bezier(.2,1.6,.4,1) both;margin:2px 0 8px}
@keyframes stamp{0%{transform:rotate(-6deg) scale(2.2);opacity:0}100%{transform:rotate(-6deg) scale(1);opacity:1}}
/* A short pulse when the manager setting changes */
.pulseA{animation:pulseA .7s ease-out}.pulseB{animation:pulseB .7s ease-out}
@keyframes pulseA{0%{background:var(--mango)}100%{background:transparent}}
@keyframes pulseB{0%{background:var(--mango)}100%{background:transparent}}
.levelnote{border-radius:8px;padding:4px 6px;margin:0 -6px}
/* Entrance on the first visit to a page: cards slide up, charts draw in from the left; its style block takes no space */
[data-testid="stElementContainer"]:has(style.entrance){display:none}
@keyframes slidein{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes wipe{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
/* Replay episodes: a title card when a new week starts */
.epcard{border:2px solid var(--ink);border-radius:14px;padding:10px 16px;margin:0 0 10px;color:#fff;
 background:var(--pp) repeating-linear-gradient(115deg,transparent 0 18px,rgba(255,255,255,.09) 18px 22px)}
.epcard .ep{font-size:.78rem;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--lav)}
.epcard .t{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:1.5rem;line-height:1.15}
.epcard.new{animation:epin .6s cubic-bezier(.2,1.3,.4,1) both}
@keyframes epin{0%{transform:translateX(-40px) skewX(-8deg);opacity:0}100%{transform:none;opacity:1}}
/* Training-time race: bars racing to one finish line */
.race{display:flex;flex-direction:column;gap:10px;margin:4px 0 10px}
.lane .who{font-size:.8rem;color:var(--muted);font-weight:600;display:flex;justify-content:space-between}
.lane .track{height:16px;border:1.5px solid var(--ink);border-radius:99px;background:var(--mist);overflow:hidden}
.lane .bar{height:100%;background:var(--lilac);transform-origin:left;animation:race linear both}
.lane.win .bar{background:var(--pp)}
.lane .t{opacity:1;animation:fin .3s ease-out both}
@keyframes race{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes fin{from{opacity:0}to{opacity:1}}
/* Rewind after undoing an entry: a short tape-rewind scene over the page; clicks pass through */
.rewind{position:fixed;inset:0;z-index:999998;pointer-events:none;display:flex;align-items:center;justify-content:center;flex-direction:column;
 gap:14px;background:rgba(46,26,92,.55) repeating-linear-gradient(0deg,transparent 0 3px,rgba(255,255,255,.07) 3px 4px);
 animation:rwfade 1.8s ease-in forwards;color:#fff}
.rewind .rw{font:800 3.4rem 'Bricolage Grotesque',sans-serif;letter-spacing:.06em;animation:rwjit .12s steps(2) infinite}
.rewind .dates{font:700 1.6rem 'Bricolage Grotesque',sans-serif;display:flex;gap:14px;align-items:center}
.rewind .dates .old{opacity:.6;text-decoration:line-through}
.rewind .hand{transform-origin:40px 40px;animation:rwspin .45s linear infinite}
.rewind .lift{width:14px;height:24px;border-radius:50%;background:var(--pp);border:2px solid #fff;animation:rwlift 1.3s ease-in forwards}
@keyframes rwfade{0%,70%{opacity:1}100%{opacity:0;visibility:hidden}}
@keyframes rwspin{to{transform:rotate(-360deg)}}
@keyframes rwjit{50%{transform:translateX(3px)}}
@keyframes rwlift{0%{transform:rotate(25deg)}100%{transform:translateY(-120px) rotate(25deg);opacity:0}}
@media (prefers-reduced-motion:reduce){.rewind{display:none}}
/* Noren: a slim split curtain at the top of each page */
.noren{display:flex;align-items:center;gap:10px;height:36px;padding:0 16px;margin:0 0 4px;border-top:5px solid var(--ink);
 border-radius:0 0 10px 10px;color:#fff;font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;
 background:repeating-linear-gradient(90deg,var(--pp) 0 calc(25% - 3px),#f6f3ff calc(25% - 3px) 25%)}
.noren span{background:var(--pp);padding:0 10px;margin-left:-10px;line-height:36px}
/* Week ahead: each bar carries a plate on top; only the height carries the number. The plate is wider than the bar,
   with a rim and a shallow well, and a shadow where it rests */
.week .bar{position:relative;margin-top:14px;border-radius:8px 8px 6px 6px}
.week .bar::before{content:"";position:absolute;left:-6%;right:-6%;top:-11px;height:16px;border:2px solid var(--ink);border-radius:50%;
 background:#fff;box-shadow:0 3px 0 rgba(30,16,51,.25);z-index:1}
.week .bar::after{content:"";position:absolute;left:14%;right:14%;top:-7px;height:8px;border-radius:50%;background:#ede9fe;
 border:1.5px solid #c4b5fd;z-index:2}
.week .today .bar::after{background:#ddd6fe;border-color:var(--pp)}
/* Food icons on number cards */
.ficon{vertical-align:-6px;margin-right:6px;flex:none}
/* Day receipt */
.receipt{position:relative;max-width:440px;background:#fffdf7;border:2px solid var(--ink);border-bottom:none;padding:18px 22px 22px;
 font-family:ui-monospace,'Cascadia Mono','Courier New',monospace;color:var(--ink);margin-bottom:18px}
.receipt::after{content:"";position:absolute;left:-2px;right:-2px;bottom:-10px;height:10px;
 background:linear-gradient(135deg,#fffdf7 50%,transparent 50%) 0 0/14px 10px,linear-gradient(225deg,#fffdf7 50%,transparent 50%) 0 0/14px 10px}
.receipt .top{text-align:center;font-weight:700;letter-spacing:.1em;font-size:.8rem}
.receipt .when{text-align:center;font-size:.85rem;margin:2px 0 10px}
.receipt .r{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px dashed #a59bc4;font-size:.95rem}
.receipt .r.total{border-bottom:none;border-top:2px solid var(--ink);margin-top:6px;padding-top:8px;font-weight:800;font-size:1.05rem}
.receipt .r b{font-weight:800}
.receipt .stampx{display:inline-block;margin-top:12px;border:3px solid #15803d;color:#15803d;border-radius:8px;padding:2px 10px;font-weight:800;
 letter-spacing:.06em;transform:rotate(-6deg);animation:stamp .45s cubic-bezier(.2,1.6,.4,1) .2s both}
.receipt .stampx.out{border-color:var(--coral);color:var(--coral)}
/* Notices as Nasi's speech bubbles; alerts get a manga burst */
.notice{position:relative;margin-left:58px!important;border-width:2px!important}
.notice::before{content:"";position:absolute;left:-11px;top:50%;margin-top:-8px;border:8px solid transparent;border-right:11px solid var(--ink);border-left:0}
.notice .who{position:absolute;left:-60px;top:50%;transform:translateY(-50%);width:48px;display:flex;justify-content:center}
.notice .who .mascot{animation:none}
.notice .icon{display:none}
/* What-if scenario cards as chalkboard specials */
div[class*="st-key-preset_"] button{background:#2f3e36!important;border:4px solid #8a5a2b!important;border-radius:10px!important;box-shadow:none!important}
div[class*="st-key-preset_"] button :is(p,span,div){color:#f5f1e6!important;font-family:'Patrick Hand','Segoe Print','Comic Sans MS',cursive!important;font-size:1.05rem}
div[class*="st-key-preset_"] button p strong{color:#ffd166!important;font-size:1.2rem}
div[class*="st-key-preset_"] button::before{content:"Today's special";position:absolute;top:4px;left:10px;font-size:.65rem;letter-spacing:.12em;
 text-transform:uppercase;color:#cfe3d4;font-family:Inter,sans-serif}
div[class*="st-key-preset_"] button{position:relative;padding-top:20px!important}
div[class*="st-key-preset_"] [data-testid="stBaseButton-primary"]{border-color:var(--mango)!important;outline:3px solid var(--mango)}
/* Kitchen display: rest of the week as order tickets on a rail */
.rail{border-top:9px solid #a59bc4;border-radius:4px;display:flex;gap:18px;padding:0 8px;margin-top:6px}
.ticket{flex:1;position:relative;background:#fffdf7;color:var(--ink);text-align:center;padding:18px 8px 16px;margin-bottom:12px;
 font-family:ui-monospace,'Cascadia Mono','Courier New',monospace}
.ticket:nth-child(odd){transform:rotate(-1.2deg)}.ticket:nth-child(even){transform:rotate(1deg)}
.ticket::before{content:"";position:absolute;top:-6px;left:50%;width:34px;height:12px;margin-left:-17px;background:#6b6b6b;border-radius:3px}
.ticket::after{content:"";position:absolute;left:0;right:0;bottom:-10px;height:10px;
 background:linear-gradient(135deg,#fffdf7 50%,transparent 50%) 0 0/14px 10px,linear-gradient(225deg,#fffdf7 50%,transparent 50%) 0 0/14px 10px}
.ticket .d{font-size:1.1rem;font-weight:700}.ticket .v{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:clamp(2.2rem,3.4vw,3rem);line-height:1.1}
.ticket .k{font-size:.8rem;color:#4b4266}
/* Card name tags: the heading sits on a label that overlaps the card's top edge, with a food icon */
div[class*="st-key-card_"] h4,div.st-key-card_table h3{display:inline-flex!important;align-items:center;gap:8px;background:#fff;
 border:2px solid var(--ink);border-radius:999px;padding:7px 16px 7px 10px!important;font-size:1.1rem!important;box-shadow:2px 2px 0 var(--ink);
 margin:0 0 6px -4px!important;position:relative;z-index:2}
div.st-key-card_days h4,div.st-key-card_replay_chart h4,div.st-key-card_table h3{background:var(--mist)}
div[class*="st-key-card_"] :is(h3,h4)::before,div[class*="st-key-card_ro"] .stat.flat .label::before{content:"";width:24px;height:24px;flex:none;
 background:center/contain no-repeat;display:inline-block}
div[class*="st-key-card_"]{overflow:visible!important}
div[class*="st-key-card_ro"] .stat.flat .label{display:flex;align-items:center;gap:8px;font-size:.95rem}
/* Bento box: a row of number cards becomes one box with coloured compartments */
div[class*="st-key-bento_"]{background:#8a5a2b;border:3px solid var(--ink);border-radius:20px;padding:10px;box-shadow:5px 5px 0 var(--ink);margin-bottom:6px}
div[class*="st-key-bento_"] [data-testid="stHorizontalBlock"]{gap:10px!important}
div[class*="st-key-bento_"] :is(.stat:not(.flat),div[class*="st-key-card_"]){border:2px solid #5c3a1a!important;box-shadow:inset 0 2px 0 rgba(0,0,0,.08)!important;
 border-radius:12px!important;margin-bottom:0!important}
div[class*="st-key-bento_"] .stat:not(.flat){height:100%!important}
div[class*="st-key-bento_"] [data-testid="stColumn"]:nth-child(4n+1) .stat:not(.flat){background:#fffdf7}
div[class*="st-key-bento_"] [data-testid="stColumn"]:nth-child(4n+2) .stat{background:#fff1c9}
div[class*="st-key-bento_"] [data-testid="stColumn"]:nth-child(4n+3) .stat{background:#e4f4e0}
div[class*="st-key-bento_"] [data-testid="stColumn"]:nth-child(4n) .stat{background:#ede9fe}
/* Stickers and Nasi peeking over a card */
.sticker{display:inline-block;background:var(--mango);color:var(--ink);border:2px solid var(--ink);border-radius:6px;padding:1px 7px;
 font-size:.7rem;font-weight:800;letter-spacing:.04em;transform:rotate(-7deg);box-shadow:2px 2px 0 var(--ink);margin-left:6px;vertical-align:middle}
.cameo{position:absolute;top:-30px;right:26px;z-index:3;pointer-events:none}
.cameo .mascot{animation:peek .6s cubic-bezier(.2,1.4,.4,1) .4s both}
@keyframes peek{from{transform:translateY(30px);opacity:0}to{transform:none;opacity:1}}
div.st-key-card_checkok{position:relative}
/* Chalkboard specials feel pressable */
div[class*="st-key-preset_"] button{transition:transform .12s,box-shadow .12s!important}
div[class*="st-key-preset_"] button:hover{transform:translate(-2px,-3px);box-shadow:4px 5px 0 var(--mango)!important}
div[class*="st-key-preset_"] button:active{transform:translate(1px,1px);box-shadow:none!important}
div[class*="st-key-preset_"] button p em{color:#cfe3d4!important;font-style:normal;font-size:.85rem;font-family:Inter,sans-serif!important}
/* Kitchen display mission screen */
.mission{border:3px solid var(--mango);border-radius:22px;padding:18px 22px;
 background:repeating-linear-gradient(115deg,transparent 0 26px,rgba(255,176,32,.07) 26px 32px)}
.mission .lab{color:var(--mango)!important}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.confetti{display:none}}
</style>"""


# Each kind of card gets a food colour and a name-tag icon: explains why (egg yolk), looks ahead (pandan), staff type
# something in (teh tarik), results (lavender), charts and tables (white, with a gingham strip on chart cards)
BUTTER, PANDAN, TEH, LAV2, PLAIN = "#fff4d6", "#e4f4e0", "#f6ead9", "#f1ecff", "#ffffff"
CARD_KINDS = {"why": (BUTTER, "why"), "changed": (BUTTER, "why"), "events": (BUTTER, "scroll"), "intro": (BUTTER, "book"),
              "week": (PANDAN, "bento"), "record": (TEH, "bell"), "conditions": (TEH, "ladle"), "upload": (TEH, "tray"),
              "streak": (LAV2, None), "checkok": (LAV2, "plate"), "check": (LAV2, "burst"), "overall": (LAV2, "plate"),
              "days": (PLAIN, "plate"), "replay_chart": (PLAIN, "plate"), "table": (PLAIN, "receipt"),
              "ro1": ("#ffedd5", "flame"), "ro2": (PANDAN, "bowls"), "ro3": ("#e0efff", "recipe")}


def card_css():
    # Colours, name tags and icons for the cards, plus the bento-box rows of number cards
    rules = []
    for key, (colour, icon) in CARD_KINDS.items():
        # A key that starts another key (check / checkok) is matched exactly by its last part
        sel = f'div.st-key-card_{key}'
        rules.append(f"{sel}{{background-color:{colour}!important}}")
        if icon:
            rules.append(f"{sel} :is(h3,h4)::before,{sel} .stat.flat .label::before{{background-image:{art.tag_url(icon)}}}")
    rules.append(f'div.st-key-card_days,div.st-key-card_replay_chart{{background-image:repeating-linear-gradient(90deg,rgba(109,40,217,.28) 0 9px,'
                 f'transparent 9px 18px),repeating-linear-gradient(0deg,rgba(109,40,217,.28) 0 7px,transparent 7px 14px)!important;'
                 f'background-size:100% 14px!important;background-repeat:no-repeat!important;padding-top:34px!important}}')
    return "<style>" + "".join(rules) + "</style>"


def style():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(card_css(), unsafe_allow_html=True)


def html(markup):
    # Raw HTML or SVG built by the helpers below
    st.markdown(markup, unsafe_allow_html=True)


def n(v):
    return f"{v:,.0f}"


def header(eyebrow, title, sub=None):
    html(art.noren(eyebrow))
    st.title(title, anchor=False)
    if sub:
        st.caption(sub)


def hero(label, value, sub):
    html(f'<div class="hero"><div class="label">{escape(label)}</div><div class="value">{escape(value)}</div>'
         f'<div class="sub">{escape(sub)}</div></div>')


def stat(label, value, sub="", count=None, start=0, prefix="", icon=None):
    # A number card; with count, the number counts from start to count (see count_up)
    attrs = (f' data-count="{count}" data-from="{start}" data-dec="0" data-pre="{escape(prefix)}" data-suf=""'
             if count is not None else "")
    html(f'<div class="stat"><div class="label">{art.icon(icon) if icon else ""}{escape(label)}</div><div class="value"{attrs}>{escape(value)}</div>'
         + (f'<div class="sub">{escape(sub)}</div>' if sub else "") + "</div>")


BURST = ('<svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true"><polygon points="22,1 27,13 40,8 32,19 43,25 30,27 32,41 '
         '22,32 12,41 14,27 1,25 12,19 4,8 17,13" fill="#e5484d" stroke="#1e1033" stroke-width="2"/><text x="22" y="29" '
         'font-size="18" font-weight="800" text-anchor="middle" fill="#fff" font-family="Inter,sans-serif">!</text></svg>')


def notice(kind, title, text):
    # A speech bubble from Nasi; alerts come from a manga-style burst instead
    who = BURST if kind == "warning" else mascot("worried" if kind == "explained" else "happy", 44)
    icon = {"warning": "!", "explained": "i"}.get(kind, "✓")
    html(f'<div class="notice {kind}"><span class="who">{who}</span><span class="icon" aria-hidden="true">{icon}</span>'
         f'<div><b>{escape(title)}</b> {escape(text)}</div></div>')


def chips(items):
    # Row of rounded labels; items are (text, kind) with kind up, down, gold, dark or ""
    html('<div class="chips">' + "".join(f'<span class="chip {k}">{escape(t)}</span>' for t, k in items) + "</div>")


@st.cache_data(show_spinner=False)
def explain(cond_items):
    # Cached explanation of a forecast, shared by the pages
    return model.explain(dict(cond_items))


# ---------- Mascot ----------

def mascot(mood="hello", size=96, title=""):
    # Nasi the chef rice ball; moods: hello, happy, okay, worried, sleepy, streak
    return art.nasi(mood, size, title)


def mascot_img(mood, size=96):
    # The mascot as an image, for places where inline drawings are not kept
    return art.nasi_img(mood, size)


def greeting(day, period, mood, message, tags, with_mascot=True):
    # Date and academic period of the day being planned (the demo day, not the real date), with an optional message
    face = mascot(mood, 104) if with_mascot else ""
    bubble = f'<div class="bubble">{escape(message)}</div>' if message else ""
    html(f'<div class="greet popin">{face}<div><div class="hi">{art.tray(period, 30) if period else ""}{escape(period or "")}</div>'
         f'<div class="date">{day:%A %d %B %Y}</div>{bubble}</div></div>')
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


STEAM = ('<svg class="steam" width="70" height="34" viewBox="0 0 70 34" aria-hidden="true" fill="none" stroke="#ddd6fe" '
         'stroke-width="3" stroke-linecap="round"><path d="M15 32 C8 24 22 18 15 6"/><path d="M35 30 C28 22 42 16 35 2"/>'
         '<path d="M55 32 C48 24 62 18 55 6"/></svg>')


def prepare_card(prepare, expected, lo, hi, level, animate=False):
    # The amount to prepare, and how it is built: expected sales plus a safety margin for the chosen chance of enough food
    margin = prepare - round(expected, -1)
    count = f' data-count="{prepare}" data-dec="0" data-pre="" data-suf=""' if animate else ""
    key = ('<div class="gkey"><span><i class="kd"></i>prepare</span><span><i class="kt"></i>expected</span>'
           '<span><i class="kb"></i>likely range</span></div>')
    html(f'<div class="prep popin"><div>{plate(prepare, expected, lo, hi)}{key}</div><div><div class="lab">Prepare today</div>'
         f'<div class="num steamy">{STEAM}<span{count}>'
         f'{n(prepare)}</span></div><div class="sub">meals</div></div></div>'
         f'<div class="calc"><span>Expected to sell <b>{n(round(expected, -1))}</b></span><span>{"+" if margin >= 0 else "−"}</span>'
         f'<span>safety margin <b>{n(abs(margin))}</b></span></div>'
         f'<div class="sub" style="color:#fff;font-size:.9rem">The margin gives enough food on about {level} % of days. '
         f'Sales will most likely be between <b>{n(round(lo, -1))}</b> and <b>{n(round(hi, -1))}</b>.</div>')
    if animate:
        count_up()


def outlook(frame, today, reasons=None):
    # Bars for the days ahead, today highlighted; pointing at (or tabbing to) a bar shows its likely range and reasons
    import insights
    top = frame["Forecast"].max() or 1
    cols = []
    for r in frame.itertuples():
        cls = "col today" if r.Date == today else "col"
        tag = "" if r.Date == today else {"Mid-Semester Break": "Mid-sem break", "Semester Break": "Sem break"}.get(r.Period, r.Period)
        label = escape(tag) if tag else '<span class="sticker">Today</span>'
        lo, hi = insights.likely_range(r.Forecast)
        why = (reasons or {}).get(r.Date)
        tip = (f'<div class="tip" role="tooltip"><b>{r.Date:%A %d %b}</b><br>Expected {n(round(r.Forecast, -1))}<br>'
               f'Most likely {n(round(lo, -1))} – {n(round(hi, -1))}<br>'
               + (f"Why: {escape(why)}" if why else "Reasons are on their way...") + "</div>")
        cols.append(f'<div class="{cls}" tabindex="0">{tip}<div class="v">{n(round(r.Forecast, -1))}</div>'
                    f'<div class="bar" style="height:{max(r.Forecast / top, 0.05) * 130:.0f}px"></div>'
                    f'<div class="d"><b>{r.Date:%a %d}</b><br>{label}</div></div>')
    html(f'<div class="week">{"".join(cols)}</div>')


# ---------- Results page visuals ----------

def tiles(items, animate=True, columns=None, flat=False):
    # Impact tiles with numbers that count up the first time they are shown; items are dicts with
    # value, decimals, prefix, suffix, label, sub and kind (big, gold or "")
    cells = []
    for i, t in enumerate(items):
        shown = f"{t.get('prefix', '')}{t['value']:,.{t.get('decimals', 0)}f}{t.get('suffix', '')}" if t["value"] is not None else "–"
        # Spaces in the prefix and suffix are sent as "~" and put back by the counter, so they are not lost on the page
        keep = lambda text: escape(text).replace(" ", "~")
        attrs = (f' data-count="{t["value"]}" data-dec="{t.get("decimals", 0)}" data-pre="{keep(t.get("prefix", ""))}"'
                 f' data-suf="{keep(t.get("suffix", ""))}"') if animate and t["value"] is not None and not t.get("static") else ""
        cells.append(f'<div class="tile {t.get("kind", "")}"><div class="v"{attrs}>{escape(shown)}</div>'
                     f'<div class="l">{art.icon_img(t["icon"]) if t.get("icon") else ""}{escape(t["label"])}</div>' + (f'<div class="s">{escape(t["sub"])}</div>' if t.get("sub") else "") +
                     f'{mascot_img(t["art"], 110) if t.get("art") else ""}</div>')
    grid = f' style="grid-template-columns:{columns}"' if columns else ""
    st.html(f'<div class="tilewrap"><div class="tiles{" flat" if flat else ""}"{grid}>{"".join(cells)}</div></div>')
    if animate:
        count_up()


def count_up():
    # A hidden helper frame counts numbers marked with data-count up on the page, unless the viewer prefers less motion
    # A new run number each time, so the helper frame is reloaded and runs again
    st.session_state["count_runs"] = st.session_state.get("count_runs", 0) + 1
    components.html("""<script>var run_no=""" + str(st.session_state["count_runs"]) + """;
var w=window.parent,doc=w.document;
function run(){if(w.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
doc.querySelectorAll('[data-count]:not([data-done])').forEach(function(el){
 el.setAttribute('data-done','1');var end=parseFloat(el.dataset.count),start=parseFloat(el.dataset.from||0),dec=+el.dataset.dec,t0=null;
 var pre=el.dataset.pre.replace(/~/g,'\u00a0'),suf=el.dataset.suf.replace(/~/g,'\u00a0');
 function f(v){return pre+v.toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec})+suf;}
 function step(t){if(!t0)t0=t;var p=Math.min((t-t0)/1200,1);el.textContent=f(start+(end-start)*(1-Math.pow(1-p,3)));if(p<1)w.requestAnimationFrame(step);}
 w.requestAnimationFrame(step);});}
setTimeout(run,150);</script>""", height=0)


def entrance(page, keys, charts=True):
    # On the first visit to a page in a session, its cards slide up one after another and its charts draw in from the
    # left; later reruns of the page are not animated
    seen = st.session_state.setdefault("entered", set())
    if page in seen:
        return
    seen.add(page)
    rules = "".join(f'div[class*="st-key-{k}"]{{animation:slidein .5s ease-out {i * 0.08:.2f}s both}}' for i, k in enumerate(keys))
    if charts:
        rules += '[data-testid="stVegaLiteChart"]{animation:wipe 1s ease-out .3s both}'
    html(f'<style class="entrance">{rules}</style>')


def race(lanes, animate=True, seconds=2.6):
    # Bars racing to the same finish line; the slowest takes the given seconds and the others finish in proportion to
    # their time. lanes: (name, time in seconds, winner) tuples
    slow = max(t for _, t, _ in lanes)
    rows = []
    for name, t, win in lanes:
        d = seconds * t / slow
        timing = f' style="animation-duration:{d:.2f}s"' if animate else ' style="animation:none"'
        label = f'style="animation-delay:{d:.2f}s"' if animate else 'style="animation:none"'
        rows.append(f'<div class="lane{" win" if win else ""}"><div class="who"><span>{escape(name)}</span>'
                    f'<span class="t" {label}>{t:.1f} s</span></div><div class="track"><div class="bar"{timing}></div></div></div>')
    html(f'<div class="race" role="img" aria-label="Training time race">{"".join(rows)}</div>')


def rewind(before, after):
    # Tape-rewind scene after an entry is undone: the clock spins backwards and the date steps back from before to after
    clock = ('<svg width="80" height="80" viewBox="0 0 80 80" aria-hidden="true"><circle cx="40" cy="40" r="34" fill="none" '
             'stroke="#fff" stroke-width="4"/><line class="hand" x1="40" y1="40" x2="40" y2="14" stroke="#ffb020" stroke-width="5" '
             'stroke-linecap="round"/><circle cx="40" cy="40" r="4" fill="#fff"/></svg>')
    html(f'<div class="rewind" role="status" aria-label="Rewound to {after:%a %d %b}">{clock}<div class="rw">◀◀ Rewind</div>'
         f'<div class="dates"><span class="old">{before:%a %d %b}</span><span>→</span><span>{after:%a %d %b}</span></div>'
         '<span class="lift"></span></div>')


def receipt(day, rows, total, ran_out):
    # A kitchen receipt for one recorded day: rows of (label, number) above a total line and a stamp
    lines = "".join(f'<div class="r"><span>{escape(k)}</span><b>{escape(v)}</b></div>' for k, v in rows)
    stamp = ('<span class="stampx out">Food ran out ✕</span>' if ran_out else '<span class="stampx">Enough food ✓</span>')
    html(f'<div class="receipt"><div class="top">PlatePlan · day receipt</div><div class="when">{day:%A %d %B %Y}</div>{lines}'
         f'<div class="r total"><span>{escape(total[0])}</span><b>{escape(total[1])}</b></div>{stamp}</div>')


def stamp(text):
    # A rubber-stamp label that lands with a thump
    html(f'<div class="stamp">{escape(text)} ✕</div>')


LEFTOVER_BINS = [(300, "under 300", MIST), (600, "300–600", LILAC), (900, "600–900", "#8b5cf6"), (math.inf, "over 900", "#4c1d95")]


def heatmap(out, closed=(), today=None, end=None, min_weeks=8):
    # Calendar of the open days from the first recorded week to the end of the period (or today, if later): Monday to
    # Saturday down, weeks across. Recorded days are coloured by leftovers or marked when food ran out; the next day to
    # record is outlined and later days are pale squares. Returns a chart where a recorded day can be clicked
    today = pd.Timestamp(today) if today is not None else out["Date"].iloc[-1] + pd.Timedelta(days=1)
    first = out["Date"].iloc[0] - pd.Timedelta(days=out["Date"].iloc[0].dayofweek)
    last = max(out["Date"].iloc[-1], today, pd.Timestamp(end) if end is not None else today)
    weeks = max((last - first).days // 7 + 1, min_weeks)
    closed, recorded = {pd.Timestamp(c) for c in closed}, {r.Date: r for r in out.itertuples()}
    rows, months, month = [], [], None
    for w in range(weeks):
        monday = first + pd.Timedelta(days=7 * w)
        months.append(f"{monday:%b}" if monday.month != month else "")
        month = monday.month
        for k in range(6):
            day = monday + pd.Timedelta(days=k)
            if day < out["Date"].iloc[0]:
                continue
            if day in recorded:
                r = recorded[day]
                status = "food ran out" if r.RanOut else next(lab for limit, lab, _ in LEFTOVER_BINS if r.Leftover < limit)
                what = "food ran out" if r.RanOut else f"{n(r.Leftover)} left over"
            elif day in closed:
                status, what = "closed", "closed"
            elif day == today:
                status, what = "next day to record", "next day to record"
            else:
                status, what = "not recorded yet", "not recorded yet"
            rows.append({"Week": f"{w:03d}", "Day": f"{day:%a}", "Date": day, "Status": status,
                         "What": f"{day:%a %d %b}: {what}", "Recorded": day in recorded})
    data = pd.DataFrame(rows)
    domain = [lab for _, lab, _ in LEFTOVER_BINS] + ["food ran out", "next day to record", "not recorded yet", "closed"]
    fills = [c for _, _, c in LEFTOVER_BINS] + [CORAL, "#ffffff", "#f6f3ff", "#ffffff"]
    strokes = [INK] * (len(LEFTOVER_BINS) + 1) + [PURPLE, LAVENDER, GREY]
    labels = "[" + ",".join(f"'{m}'" for m in months) + "][toNumber(datum.value)]"
    pick = alt.selection_point(name="day", fields=["Date"], on="click", empty=False)
    squares = alt.Chart(data).mark_rect(cornerRadius=6, strokeWidth=1.5).encode(
        x=alt.X("Week:O", title=None, scale=alt.Scale(paddingInner=0.18),
                axis=alt.Axis(labelExpr=labels, orient="top", ticks=False, domain=False, labelAngle=0, labelAlign="left")),
        y=alt.Y("Day:O", title=None, sort=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], scale=alt.Scale(paddingInner=0.18),
                axis=alt.Axis(ticks=False, domain=False)),
        color=alt.Color("Status:N", scale=alt.Scale(domain=domain, range=fills),
                        legend=alt.Legend(orient="bottom", title=None, symbolType="square", symbolStrokeColor=INK,
                                          symbolStrokeWidth=1.5, columns=4, labelLimit=200)),
        stroke=alt.Stroke("Status:N", scale=alt.Scale(domain=domain, range=strokes), legend=None),
        strokeDash=alt.condition("datum.Status == 'closed'", alt.value([3, 2]), alt.value([1, 0])),
        tooltip=[alt.Tooltip("What:N", title="Day")]).add_params(pick)
    # A cross on days food ran out, so they do not rely on colour alone
    cross = alt.Chart(data[data["Status"] == "food ran out"]).mark_text(text="✕", fontSize=13, fontWeight="bold", color="#ffffff").encode(
        x="Week:O", y=alt.Y("Day:O", sort=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]), tooltip=[alt.Tooltip("What:N", title="Day")])
    return alt.layer(squares, cross).properties(height=210)


def streak_dots(out, days=10):
    # One rice grain per recent recorded day: purple with enough food, coral when food ran out; a grain can be clicked
    recent = out.tail(days).reset_index(drop=True)
    data = pd.DataFrame({"i": [f"{i:02d}" for i in range(len(recent))], "Date": recent["Date"],
                         "Result": np.where(recent["RanOut"], "food ran out", "enough food"),
                         "What": [f"{d:%a %d %b}: " + ("food ran out" if r else "enough food")
                                  for d, r in zip(recent["Date"], recent["RanOut"])]})
    pick = alt.selection_point(name="day", fields=["Date"], on="click", empty=False)
    grain = "M0,-1 C0.62,-1 0.62,1 0,1 C-0.62,1 -0.62,-1 0,-1 Z"
    return alt.Chart(data).mark_point(shape=grain, size=300, angle=25, filled=True, stroke=INK, strokeWidth=1.5, opacity=1).encode(
        x=alt.X("i:O", axis=None, scale=alt.Scale(paddingOuter=0.3)), y=alt.value(14),
        color=alt.Color("Result:N", scale=alt.Scale(domain=["enough food", "food ran out"], range=[PURPLE, CORAL]), legend=None),
        tooltip=[alt.Tooltip("What:N", title="Day")]).add_params(pick).properties(height=28)


def picked_day(event):
    # The day clicked in a chart drawn with a "day" selection, or None
    try:
        value = event.selection["day"][0]["Date"]
    except (AttributeError, KeyError, IndexError, TypeError):
        return None
    # Dates come back as browser-local midnight, so round to the nearest day
    day = pd.Timestamp(value, unit="ms") if isinstance(value, (int, float)) else pd.Timestamp(value)
    return (day.tz_localize(None) if day.tzinfo else day).round("D")


def tradeoff_chart(frame, level):
    # Each chance-of-enough-food setting as a point: days food ran out against meals left over; the chosen one stands out
    data = frame.assign(Label=frame["Setting"].astype(str) + " %", Chosen=frame["Setting"] == level)
    base = alt.Chart(data).encode(
        x=alt.X("Days food ran out:Q", title=f"Days food ran out (of {int(data['Days'].iloc[0])})"),
        y=alt.Y("Meals left over:Q", title="Meals left over", axis=alt.Axis(format="~s")),
        tooltip=[alt.Tooltip("Label:N", title="Setting"), alt.Tooltip("Days food ran out:Q"),
                 alt.Tooltip("Meals left over:Q", format=",.0f")])
    line = base.mark_line(color=LILAC, strokeWidth=2)
    dots = base.mark_circle(stroke=INK, strokeWidth=1.5, opacity=1).encode(
        color=alt.condition("datum.Chosen", alt.value(MANGO), alt.value(PURPLE)),
        size=alt.condition("datum.Chosen", alt.value(260), alt.value(70)))
    labels = base.mark_text(dx=10, dy=-8, align="left", fontSize=11, color=INK).encode(
        text="Label:N", opacity=alt.condition("datum.Chosen || datum.Setting % 15 == 5", alt.value(1), alt.value(0)))
    return alt.layer(line, dots, labels).properties(height=190)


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


def chart(spec, height, key=None):
    # Draw a chart at a fixed height in pixels (plot plus title, axis and legend), so it never gets squeezed;
    # no background of its own, so it sits cleanly on its card. With a key, clicks on the chart's "day" selection are returned
    spec = spec.properties(padding={"top": 0, "left": 0, "right": 6, "bottom": 0})
    spec = spec.configure(background="transparent", autosize=alt.AutoSizeParams(type="fit", contains="padding")).configure_legend(padding=0)
    if key is None:
        st.altair_chart(spec, width="stretch", height=height)
        return None
    return st.altair_chart(spec, width="stretch", height=height, key=key, on_select="rerun", selection_mode="day")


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


def sold_vs_forecast(frame, extra=None, domain=None, clickable=False):
    # Line chart of meals sold and forecast per day, with the likely range as a shaded band when given;
    # when clickable, clicking near a day selects it
    frame = frame.copy()
    if len(frame) <= 31 and domain is None:
        # A few days: one label per day
        frame["Day"] = frame["Date"].dt.strftime("%a %d %b" if len(frame) <= 10 else "%d %b")
        x = alt.X("Day:O", sort=list(frame["Day"]), title=None, axis=alt.Axis(labelAngle=0, labelOverlap=True))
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
    if clickable:
        # Invisible points on the sales line catch clicks near each day
        layers.append(alt.Chart(frame.reset_index(drop=True)).mark_circle(opacity=0, size=500).encode(
            x=x, y=alt.Y(f"{series[0]}:Q"), tooltip=[when, alt.Tooltip(f"{series[0]}:Q", format=",.0f")] + why).add_params(
            alt.selection_point(name="day", fields=["Date"], on="click", nearest=True, empty=False)))
    return alt.layer(*layers).properties(height=300)

