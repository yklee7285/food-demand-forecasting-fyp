"""Results and records: how the plan did on the recorded days, with the streak, things to check, a chart or calendar of
the days (click a day to open it) and the table of recorded days."""
import time

import pandas as pd
import streamlit as st

import insights
import model
import play
import store
import ui

ss = st.session_state


@st.cache_data(show_spinner=False)
def past_reasons():
    return play.past_reasons()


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


def upload():
    # File of past days, for example sales exported from the till; nothing is saved unless the whole file is correct
    st.caption(f"A CSV file with the columns Date and Sold, and optionally Prepared, Ran out (yes or no) and Note, one row "
               f"per open day from {store.current_day():%a %d %b %Y}. Sundays and closed days are skipped.")
    file = st.file_uploader("Sales file", type=["csv"], key=f"upload_{len(store.load())}", label_visibility="collapsed")
    st.download_button("Example file", store.upload_template(), "example_sales.csv", "text/csv", key="upload_example")
    if file is not None:
        try:
            with st.spinner("Checking the file and working out each day's plan..."):
                days = with_plans(store.read_upload(file), ss.get("level", 80) / 100)
        except ValueError as err:
            st.error(str(err))
            return
        if st.button(f"Add {len(days)} days", type="primary", key="upload_add"):
            add_days(days)
            st.button("Show the updated pages", key="upload_done")


@st.dialog("Recorded day", width="large")
def day_card(day):
    # One recorded day: how it went, the numbers, the main reasons for its forecast, and its note and ran-out tick
    row = out.loc[out["Date"] == day].iloc[0]
    ui.notice("warning" if row["Unusual"] and not row["Explained"] else "explained" if row["RanOut"] else "ok",
              "How it went:", insights.compare(row))
    prepared = row["Prepared"] if pd.notna(row["Prepared"]) else row["Plan"]
    cond = model.conditions(day, store.sales(), period=row["Period"])
    with st.spinner("Working out the reasons for this day..."):
        base, contrib = ui.explain(tuple(cond.items()))
    paper, side = st.columns([1, 1], gap="large")
    with paper:
        ui.receipt(day, [("Forecast", ui.n(insights.rnd(row["Expected"], 10))), ("Plan", ui.n(row["Plan"])),
                         ("Prepared" if pd.notna(row["Prepared"]) else "Prepared (the plan)", ui.n(prepared)),
                         ("Sold", ui.n(row["Sold"]))],
                   ("Left over", ui.n(row["Leftover"])), bool(row["RanOut"]))
    side.markdown("**Main reasons for the forecast**")
    with side:
        ui.chips(play.reason_chips(contrib, cond))
    note = side.text_input("Note", row["Note"] or "", key=f"dnote_{day.date()}",
                           placeholder="For example: campus event, heavy rain")
    ran_out = side.checkbox("Food ran out before closing", bool(row["Ran out"]), key=f"dout_{day.date()}")
    if side.button("Save changes", type="primary", key="day_save"):
        if note != (row["Note"] or ""):
            store.set_note(day, note)
        if ran_out != bool(row["Ran out"]):
            store.set_ran_out(day, ran_out)
        st.rerun()


def open_clicked(event, name):
    # Open the day clicked in a chart once; a new chart key afterwards clears the click so the same day can be opened again
    day = ui.picked_day(event)
    if day is not None and day in set(out["Date"]):
        ss[f"pick_{name}"] = ss.get(f"pick_{name}", 0) + 1
        day_card(day)


out = insights.outcomes(store.load())
if out.empty:
    ui.header("Results & records", "How the plan is doing")
    ui.html(f'<div class="greet">{ui.mascot("sleepy", 70, "Nothing recorded yet")}<div class="bubble">No days recorded yet. '
            "Record the meals sold at the end of the day on Today's plan, or add past days from a file below, and I'll "
            "start keeping score.</div></div>")
    with st.container(key="card_upload"):
        st.markdown("#### Add past days from a file")
        upload()
    st.stop()

# ---------- Header with the choice of days ----------
ui.entrance("records", ["card_streak", "card_check", "card_days", "card_table"])
h1, h2 = st.columns([5, 4], vertical_alignment="bottom")
with h1:
    ui.header("Results & records", "How the plan is doing")
PERIODS = {"Week": "This week", "Month": "This month", "All": "All recorded", "Dates": "Choose dates"}
period = PERIODS.get(h2.segmented_control("Days shown", list(PERIODS), default="Month", key="period",
                                          label_visibility="collapsed"), "All recorded")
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
st.caption(f"{rows['Date'].iloc[0]:%a %d %b} to {rows['Date'].iloc[-1]:%a %d %b} · recorded days only. For how the plan "
           "would have done over all past days, open Replay of past days.")

# ---------- Streak and the main numbers ----------
with st.container(key="bento_records"):
    c0, c1, c2, c3 = st.columns([1.4, 1, 1, 1])
    with c0, st.container(key="card_streak"):
        run, best = play.streak(out), play.best_streak(out)
        best_tag = '<span class="sticker">Best so far!</span>' if run and run == best else ""
        ui.html(f'<div class="stat flat"><div class="label">Streak: days in a row with enough food</div>'
                f'<div class="value">{run} day{"s" if run != 1 else ""}{best_tag}</div><div class="sub">best {best}'
                + (" · food ran out on the last day" if not run else "") + '</div></div>')
        open_clicked(ui.chart(ui.streak_dots(out), 28, key=f"streak_{ss.get('pick_streak', 0)}"), "streak")
    with c1:
        ui.stat("Days with enough food", f"{s['enough']} of {s['days']}", f"aim: {ss.get('level', 80)} %", icon="plate")
    with c2:
        ui.stat("Leftover meals", ui.n(s["leftover"]), f"worth about RM {ui.n(s['value'])}", icon="scraps")
    with c3:
        ui.stat("Days food ran out", str(s["ran_out"]), f"of {s['days']} days", icon="pot")
if s["known_days"]:
    st.caption(f"Cooking the same {ui.n(s['fixed'])} meals every day would have left {ui.n(s['fixed_leftover'])} over on the "
               f"{s['known_days']} days food did not run out (the plan: {ui.n(s['known_leftover'])}), and run out on "
               f"{s['fixed_ran_out']} of them.")

# ---------- Things to check ----------
found = insights.alerts(out, ss.get("level", 80) / 100)
warnings = [f for f in found if f[0] == "warning"]
unusual = [f for f in warnings if f[1].startswith("Unusual day")]
if len(unusual) > 1:
    # Several unusual days: one line listing them
    days = ", ".join(t.split(": ")[1] for _, t, _ in unusual)
    warnings = [f for f in warnings if f not in unusual] + [
        ("warning", f"{len(unusual)} unusual days:", f"{days}. Click the day in the chart or calendar to add a note if you "
                                                     "know why, or correct the number if it was typed wrongly.")]
others = [f for f in found if f[0] != "warning"]
with st.container(key="card_check" if warnings else "card_checkok"):
    if not warnings:
        # Nasi peeks over the card when everything is on track
        ui.html(f'<div class="cameo">{ui.mascot("happy", 54, "All on track")}</div>')
    st.markdown(f"#### Things to check ({len(warnings)})" if warnings else "#### Latest days: all on track")
    st.caption("Checks on the most recent recorded days, whichever days are shown: unusual days, food running out too "
               "often, and whether the forecasts are still as accurate as usual.")
    for kind, title, text in warnings + others:
        ui.notice(kind, title, text)

# ---------- Chart or calendar ----------
with st.container(key="card_days"):
    v1, v2 = st.columns([1, 1], vertical_alignment="center")
    with v2, st.container(horizontal=True, horizontal_alignment="right"):
        view = st.segmented_control("View", ["Sales chart", "Leftover calendar"], default="Sales chart", key="days_view",
                                    label_visibility="collapsed") or "Sales chart"
    if view == "Sales chart":
        v1.markdown("#### Meals sold and forecast")
        chart = rows.drop(columns="Forecast").rename(columns={"Sold": "Meals sold", "Expected": "Forecast"})[
            ["Date", "Meals sold", "Forecast", "Low", "High"]]
        # Saved reasons only fit days whose forecast matches the saved past forecast (same sales before them)
        same = (rows["Forecast"].values - rows["Date"].map(model.csv("test_predictions")["Stacking 1"]).values)
        chart["Reasons"] = chart["Date"].map(past_reasons()).where(pd.Series(abs(same) < 1, index=chart.index)).fillna(
            "not available for this day")
        open_clicked(ui.chart(ui.sold_vs_forecast(chart, clickable=True), 400, key=f"chart_{ss.get('pick_chart', 0)}"),
                     "chart")
        st.caption("The shaded band is the expected range. Click a day to open it.")
    else:
        v1.markdown("#### Leftover calendar")
        open_clicked(ui.chart(ui.heatmap(out, store.closed_days()["Date"], today=store.current_day(),
                                         end=model.last_data_day()), 300, key=f"cal_{ss.get('pick_cal', 0)}"), "cal")
        st.caption(f"All recorded days · {int((~out['RanOut']).sum())} of {len(out)} had enough food. Days food ran out are "
                   "marked with a cross. Click a recorded day to open it.")

with st.container(key="card_table"):
    t1, t2 = st.columns([1, 2], vertical_alignment="center")
    t1.subheader("Recorded days", anchor=False)
    with t2.container(horizontal=True, horizontal_alignment="right", gap="small"):
        st.download_button("Download", store.load().to_csv(index=False), "daily_log.csv", "text/csv",
                           icon=":material/download:", key="download_log")
        with st.popover("Add from a file", icon=":material/upload_file:"):
            upload()
        with st.popover("Reset", icon=":material/delete:"):
            st.write("This deletes every recorded day and closed day and starts again from the first day. It cannot be undone.")
            if st.button("Yes, delete everything", type="primary", key="reset"):
                store.reset()
                st.rerun()
    show = rows.assign(Result=["food ran out" if r.RanOut else f"{ui.n(r.Leftover)} left over" for r in rows.itertuples()])
    show = show[["Date", "Period", "Forecast", "Plan", "Prepared", "Sold", "Ran out", "Result", "Note"]].iloc[::-1]
    show["Ran out"] = rows["RanOut"].iloc[::-1].values
    show["Period"] = show["Period"].map(lambda p: p[0] + p[1:].lower() if isinstance(p, str) and p else p)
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
    st.caption("Click a cell to correct meals sold or prepared, tick the days food ran out or add a note. A day with a note "
               "counts as explained.")
    closed = store.closed_days()
    if not closed.empty:
        st.caption("Closed days: " + ", ".join(f"{r.Date:%a %d %b}" + (f" ({r.Reason})" if r.Reason else "")
                                               for r in closed.itertuples()))
