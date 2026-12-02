"""Results and records: the recorded days with alerts and corrections, and the team corner."""
import time

import pandas as pd
import streamlit as st

import insights
import model
import play
import store
import ui


@st.cache_data(show_spinner=False)
def past_reasons():
    return play.past_reasons()


@st.dialog("Week in review", width="large")
def review(rev):
    svg = ui.review_svg(rev)
    ui.html(f'<div style="display:flex;justify-content:center">{svg}</div>')
    st.download_button("Save as image", svg, file_name=f"week_in_review_{rev['monday']:%Y-%m-%d}.svg", mime="image/svg+xml",
                       key="save_review")


ui.header("Results & records", "How the plan is doing")


def with_plans(days, level):
    # The forecast and plan each day in the file would have had, worked out in order before anything is saved, so that a
    # day selling more than its plan (with no meals prepared given) stops the whole file
    sales, fcs, plans, problems = store.sales(), [], [], []
    for i, r in enumerate(days.itertuples(), start=2):
        fc = model.forecast(model.conditions(r.Date, sales, period=r.Period))
        fcs.append(fc)
        plans.append(insights.plan(fc, level))
        problems += [f"Row {i}: {p}" for p in store.check(r.Sold, None if pd.isna(r.Prepared) else r.Prepared, plans[-1])]
        sales = pd.concat([sales, pd.Series([float(r.Sold)], index=pd.DatetimeIndex([r.Date]))])
    if problems:
        raise ValueError(" ".join(problems[:5]) + (f" (and {len(problems) - 5} more)" if len(problems) > 5 else ""))
    return days.assign(Forecast=fcs, Plan=plans)


def add_days(days):
    # Saves the checked days one by one, each with the forecast and plan it would have had, with a short animation
    with st.status(f"Adding {len(days)} day{'s' if len(days) > 1 else ''} from the file...", expanded=True) as box:
        st.write(f"File checked: {len(days)} days from {days['Date'].iloc[0]:%d %b} to {days['Date'].iloc[-1]:%d %b %Y}, no gaps.")
        bar = st.progress(0.0)
        for i, (r, ran_out) in enumerate(zip(days.itertuples(), days["Ran out"]), start=1):
            store.save(r.Date, r.Sold, None if pd.isna(r.Prepared) else int(r.Prepared), r.Forecast, r.Plan, note=r.Note,
                       period=r.Period, ran_out=bool(ran_out))
            bar.progress(i / len(days), text=f"Added {r.Date:%a %d %b}: {ui.n(r.Sold)} meals sold")
            time.sleep(min(0.6 / len(days), 0.05))
        nxt = store.current_day()
        nxt_fc = model.forecast(model.conditions(nxt, store.sales(), period=model.period_of(nxt) or days["Period"].iloc[-1]))
        st.write(f"Forecasts updated: {nxt:%A %d %B} is now expected to sell about {ui.n(insights.rnd(nxt_fc, 10))} meals.")
        box.update(label=f"Added {len(days)} days. Next day to record: {nxt:%a %d %b}.", state="complete")


def upload_card():
    with st.container(key="card_upload"):
        st.markdown("#### Add past days from a file")
        st.caption(f"For example sales exported from the till. A CSV file with the columns Date and Sold (meals sold), and "
                   f"optionally Prepared, Ran out (yes or no) and Note, one row per open day (dates as 2026-08-07 or 07/08/2026), starting at {store.current_day():%a %d %b %Y}. "
                   "Sundays and closed days are skipped. Nothing is saved unless the whole file is correct.")
        f1, f2 = st.columns([3, 1], vertical_alignment="center")
        file = f1.file_uploader("Sales file", type=["csv"], key=f"upload_{len(store.load())}", label_visibility="collapsed")
        f2.download_button("Example file", store.upload_template(), "example_sales.csv", "text/csv", key="upload_example")
        if file is not None:
            try:
                days = with_plans(store.read_upload(file), st.session_state.get("level", 80) / 100)
            except ValueError as err:
                st.error(str(err))
                return
            if st.button(f"Add {len(days)} days", type="primary", key="upload_add"):
                add_days(days)
                st.button("Show the updated pages", key="upload_done")


# ---------- Recorded days ----------
st.markdown("### Your recorded days")
out = insights.outcomes(store.load())
if out.empty:
    st.info("No days recorded yet. Record the meals sold at the end of the day on the Today's plan page, or add past days "
            "from a file.")
    upload_card()
    st.stop()
st.caption("Everything on this page covers only the recorded days chosen below. To see how the plan would have done over "
           "all past days, open Replay of past days.")

period = st.segmented_control("Show", ["This week", "This month", "All recorded", "Choose dates"], default="This month",
                              key="period")
if period == "Choose dates":
    first, last = out["Date"].iloc[0].date(), out["Date"].iloc[-1].date()
    picked = st.date_input("Dates", value=(max(first, last - pd.Timedelta(days=27)), last), min_value=first, max_value=last,
                           format="DD/MM/YYYY", key="period_dates")
    start, end = (picked + (picked[0],))[:2] if isinstance(picked, tuple) and picked else (first, last)
    rows = out[(out["Date"] >= pd.Timestamp(start)) & (out["Date"] <= pd.Timestamp(end))]
    if rows.empty:
        st.info("No recorded days between those dates.")
        st.stop()
else:
    rows = insights.period_rows(out, period or "All recorded")
s = insights.summary(rows)

found = insights.alerts(out, st.session_state.get("level", 80) / 100)
unusual = [t for k, t, _ in found if k == "warning" and t.startswith("Unusual day")]
if len(unusual) > 1:
    # Several unusual days: one notice listing them, with the advice once
    details = "; ".join(text.split(" That is")[0].rstrip(".").replace("Sold", title.split(": ")[1] + ": sold", 1)
                        for k, title, text in found if k == "warning" and title.startswith("Unusual day"))
    ui.notice("warning", f"{len(unusual)} unusual days:", f"{details}. These are far outside the expected range. "
              "Add a note in the Recorded days table below if you know why (for example an event), or correct the "
              "number if it was typed wrongly.")
    found = [f for f in found if not (f[0] == "warning" and f[1].startswith("Unusual day"))]
for kind, title, text in found:
    ui.notice(kind, title, text)

# ---------- The chosen days ----------
extra_left = s["known_leftover"] - s["fixed_leftover"]
if s["known_days"]:
    left_text = (f"{ui.n(-extra_left)} fewer meals left over" if extra_left <= 0 else f"{ui.n(extra_left)} more meals left over")
    ui.notice("ok", f"Chosen days ({rows['Date'].iloc[0]:%d %b} to {rows['Date'].iloc[-1]:%d %b}):",
              f"on the {s['known_days']} day{'s' if s['known_days'] != 1 else ''} when food did not run out, the plan gave "
              f"{left_text} than cooking the same {ui.n(s['fixed'])} meals every day would have, and that fixed amount would "
              f"have run out on {s['fixed_ran_out']} of them. The plan cooks a little extra on purpose so food runs out less "
              "often, so over a few days its leftovers can be higher. Days when food ran out are left out, because how "
              "many more meals could have been sold is not known.")

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui.stat("Days with enough food", f"{s['enough']} of {s['days']}", f"aim: {st.session_state.get('level', 80)} %")
with c2:
    ui.stat("Leftover meals", ui.n(s["leftover"]), f"worth about RM {ui.n(s['value'])}")
with c3:
    ui.stat("Days food ran out", str(s["ran_out"]), f"of {s['days']} chosen days")
with c4:
    ui.stat("Average miss", ui.n(s["difference"]), "meals a day between sold and forecast, days food did not run out")

with st.container(key="card_chart"):
    st.subheader("Meals sold and forecast", anchor=False)
    chart = rows.drop(columns="Forecast").rename(columns={"Sold": "Meals sold", "Expected": "Forecast"})[
        ["Date", "Meals sold", "Forecast", "Low", "High"]]
    # Saved reasons only fit days whose forecast matches the saved past forecast (same sales before them)
    same = (rows["Forecast"].values - rows["Date"].map(model.csv("test_predictions")["Stacking 1"]).values)
    chart["Reasons"] = chart["Date"].map(past_reasons()).where(pd.Series(abs(same) < 1, index=chart.index)).fillna(
        "not available for this day")
    ui.chart(ui.sold_vs_forecast(chart), 400)
    st.caption("The shaded band is the expected range for each day. On special days the forecast includes the adjustment. "
               "Point at a day to see the main reasons behind its forecast.")

with st.container(key="card_heatmap"):
    st.markdown("#### Leftover calendar")
    st.caption(f"One square per open day, coloured once the day is recorded · {int((~out['RanOut']).sum())} of {len(out)} "
               "recorded days had enough food. Point at a square to see the day.")
    ui.heatmap(out, store.closed_days()["Date"], today=store.current_day(), end=model.last_data_day())

with st.container(key="card_table"):
    st.subheader("Recorded days", anchor=False)
    show = rows.assign(Result=["food ran out" if r.RanOut else f"{ui.n(r.Leftover)} left over" for r in rows.itertuples()])
    show = show[["Date", "Period", "Forecast", "Plan", "Prepared", "Sold", "Ran out", "Result", "Note"]].iloc[::-1]
    show["Ran out"] = rows["RanOut"].iloc[::-1].values
    show["Prepared"] = show["Prepared"].map(lambda v: "" if pd.isna(v) else f"{int(v)}")
    edited = st.data_editor(show, hide_index=True, width="stretch", key="log_table",
                            disabled=[c for c in show.columns if c not in ("Sold", "Prepared", "Ran out", "Note")], column_config={
        "Date": st.column_config.DateColumn(format="ddd D MMM YYYY"),
        "Forecast": st.column_config.NumberColumn(format="%,.0f"), "Plan": st.column_config.NumberColumn(format="%,d"),
        "Prepared": st.column_config.TextColumn(help="Meals prepared, if it was entered. Leave empty to use the plan.",
                                                validate=r"^\d{0,5}$"),
        "Sold": st.column_config.NumberColumn(format="%,d", min_value=0, max_value=store.MAX_MEALS, step=1, required=True),
        "Ran out": st.column_config.CheckboxColumn(help="Ticked if food ran out before closing."),
        "Note": st.column_config.TextColumn(help="Click to add or change a note, for example an event or a closure.")})
    for (_, old), (_, new) in zip(show.iterrows(), edited.iterrows()):
        sold_changed = old["Sold"] != new["Sold"]
        prep_changed = (old["Prepared"] or "").strip() != (new["Prepared"] or "").strip()
        if sold_changed or prep_changed:
            try:
                prepared = int(new["Prepared"]) if (new["Prepared"] or "").strip() else None
                store.correct(old["Date"], new["Sold"], prepared)
                st.rerun()
            except ValueError as err:
                st.error(f"{old['Date']:%a %d %b}: {err}")
        elif bool(old["Ran out"]) != bool(new["Ran out"]):
            store.set_ran_out(old["Date"], bool(new["Ran out"]))
            st.rerun()
        elif (old["Note"] or "") != (new["Note"] or ""):
            store.set_note(old["Date"], new["Note"] or "")
            st.rerun()
    st.caption("Click a cell to add a note, correct meals sold or prepared, or tick the days food ran out. Corrections are written into the note. "
               "A day with a note counts as explained.")
    closed = store.closed_days()
    if not closed.empty:
        st.caption("Closed days: " + ", ".join(f"{r.Date:%a %d %b}" + (f" ({r.Reason})" if r.Reason else "")
                                               for r in closed.itertuples()))
    d1, d2 = st.columns([1, 3])
    d1.download_button("Download as CSV", store.load().to_csv(index=False), "daily_log.csv", "text/csv")
    with d2.popover("Reset (delete all recorded days)"):
        st.write("This deletes every recorded day and closed day and starts again from the first day. It cannot be undone.")
        if st.button("Yes, delete everything", type="primary", key="reset"):
            store.reset()
            st.rerun()

upload_card()

# ---------- Team corner ----------
st.markdown("### Team corner")
st.caption("Optional extras to keep the kitchen team motivated. They do not change the plan.")
day = store.current_day()
guesses = store.guesses()
results = play.beat(out, guesses)
earned = play.badges(out)
t1, t2 = st.columns(2, gap="medium")
with t1, st.container(key="card_rings"):
    run = play.streak(out)
    st.markdown("#### This week")
    ui.chips([(f"{run}-day streak with enough food" if run else "No streak yet: food ran out on the last day", "gold" if run >= 3 else "")])
    r = play.rings(out)
    if r:
        ui.rings(r)
    else:
        st.caption("The rings fill up as days are recorded this week.")
with t2, st.container(key="butter_beat"):
    st.markdown("#### Beat the forecast")
    mine = guesses.loc[guesses["Date"] == day, "Guess"]
    if not results.empty and results["Date"].iloc[-1] == out["Date"].iloc[-1]:
        g = results.iloc[-1]
        verdict = {"Team": "The team was closer!", "Forecast": "The forecast was closer this time.", "Tie": "A tie!"}[g["Winner"]]
        st.markdown(f"{g['Date']:%a}: team guessed {ui.n(g['Guess'])}, forecast {ui.n(g['Expected'])}, "
                    f"sold {ui.n(g['Sold'])}. **{verdict}**")
    if len(mine):
        st.markdown(f"Team guess for {day:%a %d %b}: **{ui.n(mine.iloc[0])} meals**. See who was closer after that day is recorded.")
    else:
        st.caption(f"Guess the meals sold on {day:%a %d %b}. After the day is recorded, see who was closer: the team or the forecast.")
    g1, g2 = st.columns([3, 2], vertical_alignment="bottom")
    guess = g1.number_input("Your guess", min_value=0, max_value=store.MAX_MEALS, value=None, step=10,
                            key=f"guess_{day.date()}", placeholder="Meals")
    if g2.button("Lock in" if not len(mine) else "Change", key="save_guess", disabled=guess is None):
        store.save_guess(day, guess)
        st.rerun()
    score = play.beat_score(results)
    ui.chips([(f"Team {score['team']} – Forecast {score['forecast']} this month", "dark")])
with st.container(key="card_badges"):
    b1, b2 = st.columns([3, 1], vertical_alignment="center")
    b1.markdown(f"#### Badges · {sum(b['earned'] for b in earned)} of {len(earned)}")
    monday = out["Date"].iloc[-1] - pd.Timedelta(days=out["Date"].iloc[-1].dayofweek)
    if b2.button("Week in review", key="open_review", icon=":material/auto_awesome:"):
        review(play.week_review(out, results, monday))
    ui.badge_grid(earned)
