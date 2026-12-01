"""Today: how many meals to prepare, why, this week's progress, Beat the forecast and the end-of-day record."""
import streamlit as st

import insights
import model
import play
import store
import ui

day = store.current_day()
level = st.session_state.get("level", 80)
raw_log = store.load()
log = insights.outcomes(raw_log)
closed = store.closed_days()
guesses = store.guesses()
results = play.beat(log, guesses)
period = model.period_of(day)

# ---------- Greeting ----------
with st.container(key="card_greet"):
    mood, message = play.mood(log)
    tags = []
    if not log.empty:
        run = play.streak(log)
        tags.append((f"{run}-day streak with enough food" if run else "A new streak starts today", "gold" if run >= 3 else ""))
        found = play.badges(log)
        tags.append((f"{sum(b['earned'] for b in found)} of {len(found)} badges", "up"))
    face, words = st.columns([1, 7], vertical_alignment="center")
    face.markdown(ui.mascot(mood, 110), unsafe_allow_html=True)
    with words:
        ui.greeting(day, period or "", mood, message, tags, with_mascot=False)
        if period is None:
            period = st.selectbox("This day is after the saved calendar. Which academic period is it?", model.PERIODS,
                                  key=f"period_{day.date()}")
        with st.container(horizontal=True, gap="medium", vertical_alignment="center"):
            st.page_link("views/kitchen.py", label="Kitchen mode", icon=":material/tv:")
            print_slot = st.empty()

if not log.empty:
    last = log.iloc[-1]
    kind = "warning" if last["Unusual"] and not last["Explained"] else "ok"
    ui.notice(kind, f"Last recorded, {last['Date']:%a %d %b}:", insights.compare(last))

sales = store.sales()
cond = model.conditions(day, sales, period=period)
fc = model.forecast(cond)
adj_key = f"adj_{day.date()}"
adjustment, note = st.session_state.get(adj_key, (0, ""))
expected = fc * (1 + adjustment / 100)
lo, hi = insights.likely_range(expected)
prepare = insights.plan(fc, level / 100, adjustment)
week = model.week_ahead(day, sales, 7, period=period, closed=closed["Date"])
outlook = week.iloc[:6]

# ---------- Key numbers ----------
recent = play.recent(log)
k1, k2, k3, k4 = st.columns(4)
with k1:
    ui.stat("Prepare today (meals)", ui.n(prepare), f"enough food on about {level} % of days")
with k2:
    ui.stat("Next 7 open days (meals)", ui.n(insights.rnd(expected + week['Forecast'].iloc[1:].sum(), 100)),
            f"expected, {week['Date'].iloc[0]:%a %d} to {week['Date'].iloc[-1]:%a %d %b}")
with k3:
    if recent["miss"] is None:
        ui.stat("Forecasts off by lately (meals)", "–", "shown after the first recorded days")
    else:
        ui.stat("Forecasts off by lately (meals)", ui.n(recent["miss"]), f"a day on average, last {recent['miss_days']} ordinary days")
with k4:
    aim = f"aim: about 1 in {round(100 / (100 - level))} days" if level < 100 else ""
    ui.stat("Days short lately", f"{recent['short']} of {recent['short_days']}" if recent["short_days"] else "–", aim)

left, right = st.columns([3, 2], gap="medium")
with left, st.container(key="hero_prepare"):
    ui.prepare_card(prepare, expected, lo, hi, level)
    with st.spinner("Working out the reasons..."):
        base, contrib = ui.explain(tuple(cond.items()))
    why = insights.reason(fc, base, contrib, cond)
    st.markdown("**Why this number?**")
    ui.chips(play.reason_chips(contrib, cond))
    st.markdown(why)
    if adjustment:
        st.markdown(f"**Special day:** {note or 'no reason given'}, so the plan expects "
                    f"{insights.nearest_level(adjustment).lower()} ({adjustment:+d} %). Usual day: {ui.n(insights.rnd(fc, 10))} meals.")

    with st.expander("Special day? Adjust today's plan"):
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

with right:
    with st.container(key="card_rings"):
        st.markdown("#### This week")
        r = play.rings(log)
        if r:
            ui.rings(r)
        else:
            st.caption("The rings fill up as you record days this week.")
    with st.container(key="butter_beat"):
        st.markdown("#### Beat the forecast")
        mine = guesses.loc[guesses["Date"] == day, "Guess"]
        if not results.empty and results["Date"].iloc[-1] == log["Date"].iloc[-1]:
            g = results.iloc[-1]
            verdict = {"Team": "The team was closer!", "Forecast": "The forecast was closer this time.", "Tie": "A tie!"}[g["Winner"]]
            st.markdown(f"{g['Date']:%a}: team guessed {ui.n(g['Guess'])}, forecast {ui.n(g['Expected'])}, "
                        f"sold {ui.n(g['Sold'])}. **{verdict}**")
        if len(mine):
            st.markdown(f"Today's team guess: **{ui.n(mine.iloc[0])} meals**. We'll see who was closer after tonight's record.")
        else:
            st.caption("Think you know better? Guess today's sales. Tonight we'll see who was closer.")
        g1, g2 = st.columns([3, 2], vertical_alignment="bottom")
        guess = g1.number_input("Your guess", min_value=0, max_value=store.MAX_MEALS, value=None, step=10,
                                key=f"guess_{day.date()}", placeholder="Meals")
        if g2.button("Lock in" if not len(mine) else "Change", key="save_guess", disabled=guess is None):
            store.save_guess(day, guess)
            st.rerun()
        score = play.beat_score(results)
        ui.chips([(f"Team {score['team']} – Forecast {score['forecast']} this month", "dark")])

sheet = insights.prep_sheet(day, cond["Academic_Period"], prepare, expected, lo, hi, why, level / 100, adjustment, note,
                            outlook.iloc[1:])
print_slot.download_button("Print prep sheet", sheet, file_name=f"prep_sheet_{day:%Y-%m-%d}.html", mime="text/html",
                           help="Downloads a page for the kitchen. Open it and press Ctrl+P to print.")

with st.container(key="card_week"):
    st.markdown("#### Week ahead")
    week_slot = st.empty()
    today_why = {day: play.reason_text(contrib, cond)}
    with week_slot.container():
        ui.outlook(outlook, day, today_why)
    st.caption("A rough guide: later days use these forecasts in place of sales not yet recorded. Closed days are skipped.")

with st.container(key="card_record"):
    st.markdown("#### End of day: record today's sales")
    sold_key = f"sold_{day.date()}"
    recorded = model.history()[model.meta()["target"]].get(day)
    if st.session_state.get("demo") and recorded is not None:
        st.button("Fill in the recorded sales (demo)", key="demo_fill",
                  on_click=lambda: st.session_state.update({sold_key: int(recorded)}))
    with st.form("record", clear_on_submit=False, border=False):
        f1, f2 = st.columns(2)
        sold = f1.number_input("Meals sold (required)", min_value=0, max_value=store.MAX_MEALS, value=None, step=1,
                               key=sold_key, placeholder="Type the number")
        prepared = f2.number_input("Meals prepared (optional)", min_value=0, max_value=store.MAX_MEALS, value=None, step=1,
                                   key=f"prep_{day.date()}", placeholder=f"For example {ui.n(prepare)}")
        saved = st.form_submit_button(f"Save and go to {model.next_operating_day(day, closed['Date']):%a %d %b}", type="primary")
    if saved:
        problems = store.check(sold, prepared)
        if problems:
            for p in problems:
                st.error(p)
        else:
            store.save(day, sold, prepared, fc, prepare, adjustment, note, period=cond["Academic_Period"])
            used = prepared if prepared is not None else prepare
            low = sold <= used and used - sold <= play.LOW_WASTE * used
            st.session_state["saved_msg"] = f"Saved {day:%a %d %b}: {ui.n(sold)} meals sold." + (
                " A low-waste day, well done!" if low else "")
            st.session_state["confetti"] = low
            st.rerun()
    if msg := st.session_state.pop("saved_msg", None):
        st.success(msg)
    if st.session_state.pop("confetti", False):
        ui.confetti()
    row = st.container(horizontal=True, gap="medium", vertical_alignment="center")
    if not log.empty and row.button(f"Undo last entry ({log['Date'].iloc[-1]:%a %d %b})", key="undo"):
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
