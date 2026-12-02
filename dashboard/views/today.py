"""Today's plan: how many meals to prepare and why, the week ahead and the end-of-day record."""
import streamlit as st

import insights
import model
import play
import store
import ui


def steps():
    # The three steps of a day with PlatePlan
    ui.html('''<div class="steps">
<div class="step"><div class="k">1</div><div><b>Check the plan:</b> how many meals to prepare, and why.</div></div>
<div class="step"><div class="k">2</div><div><b>Cook to the plan.</b> Adjust it for special days; print the prep sheet.</div></div>
<div class="step"><div class="k">3</div><div><b>Record the sales</b> at the end of the day. The next plan uses them.</div></div>
</div>''')


day = store.current_day()
raw_log = store.load()
log = insights.outcomes(raw_log)
closed = store.closed_days()
period = model.period_of(day)

# ---------- Day and tools ----------
with st.container(key="card_greet"):
    face, words, tools = st.columns([1, 6, 5], vertical_alignment="center")
    face.markdown(ui.mascot("hello", 64), unsafe_allow_html=True)
    with words:
        ui.greeting(day, period or "", "hello", "", [], with_mascot=False)
    with tools, st.container(horizontal=True, gap="small", horizontal_alignment="right", vertical_alignment="center"):
        st.page_link("views/kitchen.py", label="Kitchen mode", icon=":material/tv:",
                     help="A full-screen view with very large numbers, for a screen in the kitchen.")
        print_slot = st.empty()
        with st.popover("How it works", icon=":material/help:"):
            steps()
    if period is None:
        period = st.selectbox("This day is after the saved calendar. Which academic period is it?", model.PERIODS,
                              key=f"period_{day.date()}")
    d1, d2 = st.columns([4, 1], vertical_alignment="center")
    d1.caption(f"Demo with sample sales (Aug–Dec 2026): {day:%a %d %b} is the next day without recorded sales, not the real "
               "date.")
    d2.toggle("Demo mode", value=st.session_state.get("demo", False), key="demo_toggle",
              on_change=lambda: st.session_state.update(demo=st.session_state["demo_toggle"]),
              help="Shows a button in the end-of-day card that fills in the recorded sales, for stepping through days "
                   "quickly in a presentation.")

sales = store.sales()
cond = model.conditions(day, sales, period=period)
fc = model.forecast(cond)
adj_key = f"adj_{day.date()}"
adjustment, note = st.session_state.get(adj_key, (0, ""))
expected = fc * (1 + adjustment / 100)
lo, hi = insights.likely_range(expected)
outlook = model.week_ahead(day, sales, 6, period=period, closed=closed["Date"])

left, right = st.columns([3, 2], gap="medium")
with left, st.container(key="hero_prepare"):
    card_slot = st.empty()
    if adjustment:
        st.markdown(f"**Special day:** {note or 'no reason given'}, so the plan expects "
                    f"{insights.nearest_level(adjustment).lower()} ({adjustment:+d} %). Usual day: {ui.n(insights.rnd(fc, 10))} meals.")
    with st.popover("Special day? Adjust the plan", icon=":material/event:"):
        st.caption("Use this when you expect more or fewer customers than a normal day, for example during exam week, "
                   "a campus event or heavy rain.")
        a1, a2 = st.columns(2)
        reason = a1.selectbox("What is happening?", insights.REASONS, key=f"reason_{day.date()}")
        if reason == "Other":
            reason = a1.text_input("Describe it", key=f"other_{day.date()}").strip() or "Other"
        count, effect = insights.past_effect(raw_log, reason)
        options = list(insights.LEVELS)
        default = options.index(insights.nearest_level(effect)) if effect is not None else 1
        choice = a2.radio("How many customers do you expect?", options, index=default, key=f"level_{day.date()}_{reason}",
                          format_func=lambda k: f"{k} ({insights.LEVELS[k]:+d} %)".replace("-", "−"))
        if effect is not None:
            st.info(f"On {count} earlier days marked '{reason}', the canteen sold about {abs(effect):.0f} % "
                    f"{'fewer' if effect < 0 else 'more'} than forecast. The closest choice is selected.")
        else:
            st.caption("The choices are rough guides. After a few days with the same reason, the dashboard will "
                       "suggest a choice based on how those days went.")
        buttons = st.container(horizontal=True, gap="medium")
        if buttons.button("Apply", key="apply_adj"):
            st.session_state[adj_key] = (insights.LEVELS[choice], reason)
            st.rerun()
        if buttons.button("Remove adjustment", key="clear_adj", disabled=not adjustment):
            st.session_state.pop(adj_key, None)
            st.rerun()
    # The chance of enough food sets the safety margin; a manager setting, kept across pages in session state
    current = st.session_state.get("level", int(insights.DEFAULT_LEVEL * 100))
    with st.popover(f"Manager setting: {current} % chance of enough food", icon=":material/tune:"):
        level = st.slider("Chance of having enough food", 50, 95, current, 5, format="%d%%", key="level_pick",
                          help="Higher means a bigger safety margin: food runs out on fewer days, but more is left over.")
        st.markdown("**What does this change?** Each point is one setting, tried on the 126 past days.")
        ui.chart(ui.tradeoff_chart(play.tradeoff(), level), 230)
        st.caption("Moving right, food runs out on more days; moving up, more meals are left over.")
    if level != current:
        st.session_state["level"] = level
        st.rerun()
    st.session_state["level"] = level
    prepare = insights.plan(fc, level / 100, adjustment)
    with card_slot.container():
        ui.prepare_card(prepare, expected, lo, hi, level)

with st.spinner("Working out the reasons..."):
    base, contrib = ui.explain(tuple(cond.items()))
why = insights.reason(fc, base, contrib, cond)
with right, st.container(key="card_why"):
    st.markdown("#### Why this number?")
    ui.chips(play.reason_chips(contrib, cond))
    st.markdown(why.split(", mainly because")[0].rstrip(".") + ".")
with right, st.container(key="card_week"):
    st.markdown("#### Week ahead")
    week_slot = st.empty()
    today_why = {day: play.reason_text(contrib, cond)}
    with week_slot.container():
        ui.outlook(outlook, day, today_why)
    st.caption("Point at or tap a day for its likely range and reasons. Later days are a rough guide.")

sheet = insights.prep_sheet(day, cond["Academic_Period"], prepare, expected, lo, hi, why, level / 100, adjustment, note,
                            outlook.iloc[1:])
print_slot.download_button("Download prep sheet to print", sheet, file_name=f"prep_sheet_{day:%Y-%m-%d}.html", mime="text/html",
                           help="Downloads a page for the kitchen. Open it and press Ctrl+P to print.")

# ---------- First visit: the three steps ----------
if not st.session_state.get("hide_intro"):
    with st.container(key="card_intro"):
        h1, h2 = st.columns([4, 1], vertical_alignment="center")
        h1.markdown("#### How PlatePlan works")
        h2.button("Got it, hide this", key="hide_intro_btn", on_click=lambda: st.session_state.update(hide_intro=True))
        steps()

# ---------- Last recorded day and the streak ----------
if not log.empty:
    last = log.iloc[-1]
    kind = "warning" if last["Unusual"] and not last["Explained"] else "explained" if last["RanOut"] else "ok"
    ui.notice(kind, f"Last recorded, {last['Date']:%a %d %b}:", insights.compare(last))
    run = play.streak(log)
    if run >= 2:
        ui.chips([(f"{run} days in a row with enough food", "gold")])

with st.container(key="card_record"):
    st.markdown("#### End of day: record today's sales")
    sold_key, prep_key, same_key, out_key = (f"{k}_{day.date()}" for k in ("sold", "prep", "same", "ranout"))
    recorded = model.history()[model.meta()["target"]].get(day)
    if st.session_state.get("demo") and recorded is not None:
        # Sample sales can be above the plan; the canteen can only sell what it prepared, so food runs out on those days
        st.button("Fill in the recorded sales (demo)", key="demo_fill", on_click=lambda: st.session_state.update(
            {sold_key: int(min(recorded, prepare)), same_key: True, out_key: bool(recorded >= prepare), prep_key: None}))
    f1, f2 = st.columns(2)
    sold = f1.number_input("Meals sold (required)", min_value=0, max_value=store.MAX_MEALS, value=None, step=1,
                           key=sold_key, placeholder="Type the number")
    ran_out = f1.checkbox("Food ran out before closing", key=out_key,
                          help="Tick this if every meal was sold before closing time. On these days more customers may have "
                               "wanted a meal, so the day is not used to judge how well the plan did.")
    same = st.session_state.get(same_key, False)
    prepared = f2.number_input("Meals prepared (leave empty if it was the plan)", min_value=0, max_value=store.MAX_MEALS,
                               value=None, step=1, key=prep_key, placeholder=f"For example {ui.n(prepare)}", disabled=same)
    if f2.checkbox(f"We prepared the planned amount ({ui.n(prepare)})", key=same_key):
        prepared = prepare
    # Quick tags for anything unusual; tagged days count as explained and teach the special-day suggestion
    tags = st.pills("Anything special today? (optional)", insights.REASONS, selection_mode="multi", key=f"tags_{day.date()}",
                    default=[note] if adjustment and note in insights.REASONS else None)
    details = st.text_input("Details", key=f"details_{day.date()}", placeholder="For example: sports day at the main hall",
                            label_visibility="collapsed") if "Other" in tags else ""
    day_note = "; ".join([t for t in tags if t != "Other"] + ([details.strip()] if details.strip() else [])
                         + ([note] if adjustment and note and note not in tags else []))
    if st.button(f"Save and go to {model.next_operating_day(day, closed['Date']):%a %d %b}", type="primary", key="save_day"):
        problems = store.check(sold, prepared, prepare)
        if problems:
            for p in problems:
                st.error(p)
        else:
            store.save(day, sold, prepared, fc, prepare, adjustment, day_note, period=cond["Academic_Period"], ran_out=ran_out)
            used = prepared if prepared is not None else prepare
            low = not ran_out and sold < used and used - sold <= play.LOW_WASTE * used
            st.session_state["saved_msg"] = f"Saved {day:%a %d %b}: {ui.n(sold)} meals sold." + (
                " A low-waste day, well done!" if low else "")
            st.session_state["confetti"] = low
            st.rerun()
    if msg := st.session_state.pop("saved_msg", None):
        st.success(msg)
    if st.session_state.pop("confetti", False):
        ui.confetti()
    row = st.container(horizontal=True, gap="medium", vertical_alignment="center", horizontal_alignment="right")
    if not log.empty:
        with row.popover(f"Undo last entry ({log['Date'].iloc[-1]:%a %d %b})", icon=":material/undo:"):
            st.write(f"Remove the entry for {log['Date'].iloc[-1]:%a %d %b}? You can record it again afterwards.")
            if st.button("Yes, remove it", key="undo"):
                gone = store.undo()
                st.session_state["saved_msg"] = f"Removed the entry for {gone:%a %d %b}."
                st.rerun()
    with row.popover("Canteen closed today?"):
        why_closed = st.text_input("Reason (optional)", placeholder="For example a public holiday", key="closed_reason")
        if st.button(f"Mark {day:%a %d %b} as closed", key="close_today"):
            store.close(day, why_closed)
            st.session_state["saved_msg"] = f"{day:%a %d %b} marked as closed. Nothing needs to be recorded for it."
            st.rerun()

with st.expander("Closed days ahead (for example public holidays)"):
    st.caption("Days marked here are skipped in the week ahead and on the prep sheet.")
    c1, c2, c3 = st.columns([1, 2, 1])
    when = c1.date_input("Day", value=None, min_value=day.date(), format="DD/MM/YYYY", key="closed_day")
    what = c2.text_input("Reason", placeholder="For example a public holiday", key="closed_what")
    c3.write("")
    if c3.button("Add", key="add_closed", disabled=when is None):
        try:
            store.close(when, what)
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    upcoming = closed[closed["Date"] >= day]
    for r in upcoming.itertuples():
        r1, r2 = st.columns([4, 1])
        r1.write(f"{r.Date:%a %d %b %Y}" + (f" · {r.Reason}" if r.Reason else ""))
        if r2.button("Remove", key=f"reopen_{r.Date.date()}"):
            store.reopen(r.Date)
            st.rerun()
    if upcoming.empty:
        st.write("No closed days marked.")

with st.expander("What pushed today's number up or down"):
    ui.chart(ui.contribution_chart(contrib, cond, insights.NAMES,
                                   f"Starting from a typical day of about {ui.n(insights.rnd(base))} meals"),
             ui.bar_height(len(contrib)) + 140)
    st.caption("Each bar shows how many meals a factor added or took away on a normal day; any special-day change is "
               "applied on top. Weekend or weekday and the day of the week describe the same thing, so read them together.")

# Reasons for the later days of the week ahead are worked out last, so the rest of the page is ready first
conds = play.week_conditions(outlook, sales, period=period)
today_why.update({d: play.reason_text(ui.explain(tuple(c.items()))[1], c) for d, c in conds.items() if d != day})
with week_slot.container():
    ui.outlook(outlook, day, today_why)
