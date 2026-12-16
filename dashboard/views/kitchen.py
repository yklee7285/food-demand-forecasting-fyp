"""Kitchen display: today's amount to prepare in large type on a dark screen, refreshed every minute."""
from datetime import datetime

import streamlit as st

import art
import insights
import model
import play
import store
import ui

st.markdown("<style>.stApp{background-color:#1a0b3d!important;background-image:" + art.doodles("#25104f") + "!important;"
            "background-size:140px 140px!important}"
            "header[data-testid='stHeader']{display:none}.block-container{padding-top:2rem}"
            "[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']{display:none}"
            ".stApp :is(p,h1,h2,h3){color:#fff}.chip{font-size:1.2rem}"
            "[data-testid='stPageLink'] a{background:#2e1a5c!important;border-color:#c4b5fd!important}"
            "[data-testid='stPageLink'] *{color:#fff!important}</style>", unsafe_allow_html=True)


@st.fragment(run_every="60s")
def board():
    # Re-reads the records every minute so the screen moves on after the end-of-day record
    day = store.current_day()
    level = st.session_state.get("level", 80)
    closed = store.closed_days()
    period = model.period_of(day) or st.session_state.get(f"period_{day.date()}", model.PERIODS[0])
    sales = store.sales()
    cond = model.conditions(day, sales, period=period)
    fc = model.forecast(cond)
    adjustment, note = st.session_state.get(f"adj_{day.date()}", (0, ""))
    expected = fc * (1 + adjustment / 100)
    lo, hi = insights.likely_range(expected)
    prepare = insights.plan(fc, level / 100, adjustment)
    with st.spinner("Updating the kitchen screen..."):
        _, contrib = ui.explain(tuple(cond.items()))

    t1, t2 = st.columns([3, 1], vertical_alignment="center")
    t1.markdown(f'<div class="kitchen"><div class="lab">PlatePlan · Kitchen display</div>'
                f'<div class="sub">{day:%A %d %B} · {art.tray(period, 40)}{play.PERIOD_CHIP.get(period, period)}</div></div>', unsafe_allow_html=True)
    # The clock only on the real day; the demo shows a day from the sample data
    if day.date() == datetime.now().date():
        t2.markdown(f'<div class="kitchen" style="text-align:right"><div class="num" style="font-size:3rem">{datetime.now():%H:%M}</div></div>',
                    unsafe_allow_html=True)
    else:
        t2.markdown('<div class="kitchen" style="text-align:right"><div class="sub">Demo day</div></div>', unsafe_allow_html=True)
    c1, c2 = st.columns([3, 2], gap="large")
    c1.markdown(f'<div class="kitchen mission"><div class="lab">Today\'s mission · prepare</div>'
                f'<div class="num steamy">{ui.STEAM}{ui.n(prepare)}</div><div class="sub">meals today</div></div>',
                unsafe_allow_html=True)
    with c1:
        # Arrows as well as colours: up raises today's number, down lowers it
        ui.chips([({"up": "▲ ", "down": "▼ "}.get(k, "") + t, k) for t, k in play.reason_chips(contrib, cond)]
                 + ([(f"Special day: {note}", "gold")] if adjustment else []))
    c2.markdown(f'<div class="kitchen" style="margin-top:2rem"><div class="lab">Expected to sell</div>'
                f'<div class="num" style="font-size:4.5rem">{ui.n(insights.rnd(expected, 10))}</div>'
                f'<div class="sub">most likely {ui.n(insights.rnd(lo, 10))} – {ui.n(insights.rnd(hi, 10))}</div></div>',
                unsafe_allow_html=True)
    rest = model.week_ahead(day, sales, 6, period=period, closed=closed["Date"]).iloc[1:]
    st.markdown('<div class="kitchen"><div class="lab" style="margin-top:1.5rem">Rest of the week</div></div>', unsafe_allow_html=True)
    # The coming days as order tickets clipped to a rail, as orders hang in a kitchen
    tickets = "".join(f'<div class="ticket"><div class="d">{r.Date:%a %d}</div><div class="v">{ui.n(round(r.Forecast, -1))}</div>'
                      '<div class="k">meals expected</div></div>' for r in rest.itertuples())
    st.markdown(f'<div class="rail">{tickets}</div>', unsafe_allow_html=True)


board()
e1, e2 = st.columns([4, 1], vertical_alignment="center")
e1.caption("Updates automatically after the end-of-day record · ▲ raises today's number, ▼ lowers it")
with e2:
    st.page_link("views/today.py", label="Exit", icon=":material/close:")
