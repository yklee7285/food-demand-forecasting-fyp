"""Impact and records: food and money saved, leftover calendar, badges, week in review, alerts and the recorded days."""
import pandas as pd
import streamlit as st

import insights
import play
import store
import ui


@st.cache_data(show_spinner=False)
def looking_back(level):
    # The same measures over all past days, as if the canteen had followed the plan
    return play.impact(play.replay(level)[0])


@st.dialog("Week in review", width="large")
def review(rev):
    svg = ui.review_svg(rev)
    ui.html(f'<div style="display:flex;justify-content:center">{svg}</div>')
    st.download_button("Save as image", svg, file_name=f"week_in_review_{rev['monday']:%Y-%m-%d}.svg", mime="image/svg+xml",
                       key="save_review")


ui.header("Impact & records", "What the plan is saving")
out = insights.outcomes(store.load())
if out.empty:
    st.info("No days recorded yet. Record the meals sold at the end of the day on the Today page.")
    st.stop()

period = st.segmented_control("Show", ["This week", "This month", "All recorded"], default="This month", key="period")
rows = insights.period_rows(out, period or "All recorded")
s = insights.summary(rows)

for kind, title, text in insights.alerts(out, st.session_state.get("level", 80) / 100):
    ui.notice(kind, title, text)

imp = play.impact(rows)
since = f"Since {rows['Date'].iloc[0]:%d %B}, compared with cooking the same {ui.n(imp['fixed'])} meals every day"
fewer_short = imp["fixed_short"] - imp["short"]
short_text = (f"and {ui.n(fewer_short)} fewer meals short" if fewer_short >= 0 else f"and {ui.n(-fewer_short)} more meals short")
if imp["meals_saved"] >= 0:
    big = {"value": imp["meals_saved"], "label": "fewer meals thrown away", "sub": f"{short_text}. {since}.", "kind": "big",
           "art": "happy"}
else:
    big = {"value": -imp["meals_saved"], "label": "more meals left over", "kind": "big",
           "sub": f"{short_text}. The plan cooks a little extra on purpose so food runs out less often. {since}.",
           "art": "okay"}
money = imp["money_saved"]
pct = lambda v: abs(v) if v is not None else None
ui.tiles([big,
          {"value": abs(money), "prefix": "RM ", "label": "worth of food not wasted" if money >= 0 else "more food value left over",
           "sub": "at each day's meal price" + (". This period's leftovers fell on days with higher meal prices."
                                                 if money < 0 <= imp["meals_saved"] else "")},
          {"value": pct(imp["waste_reduction"]), "decimals": 1, "suffix": " %", "kind": "gold",
           "label": "less food thrown away" if (imp["waste_reduction"] or 0) >= 0 else "more food thrown away"},
          {"value": pct(imp["money_reduction"]), "decimals": 1, "suffix": " %",
           "label": "less money lost on leftovers" if (imp["money_reduction"] or 0) >= 0 else "more money lost on leftovers"},
          {"value": 12.3, "decimals": 1, "prefix": "Goal ", "kind": "gold", "static": True, "label": "UN Sustainable Development Goal",
           "sub": "Halve food waste by 2030. Every meal not thrown away counts towards it."}],
         animate=not st.session_state.get("tiles_seen"))
st.session_state["tiles_seen"] = True
back = looking_back(st.session_state.get("level", 80) / 100)
st.caption(f"Looking back over all {back['days']} past days, following the plan would have cut the food thrown away by "
           f"{back['waste_reduction']:.1f} % and the money lost on it by {back['money_reduction']:.1f} % "
           f"(RM {ui.n(back['money_saved'])}). Short periods can differ: on some days the plan leaves more on purpose.")

h1, h2 = st.columns([3, 2], gap="medium")
with h1, st.container(key="card_heatmap"):
    st.markdown("#### Leftover calendar")
    st.caption(f"One square per recorded day · {int((out['Short'] == 0).sum())} of {len(out)} days had enough food. "
               "Point at a square to see the day.")
    ui.heatmap(out, store.closed_days()["Date"])
with h2, st.container(key="card_flow"):
    st.markdown("#### Where the food went")
    ui.flow(imp)

results = play.beat(out, store.guesses())
earned = play.badges(out, results)
with st.container(key="card_badges"):
    b1, b2 = st.columns([3, 1], vertical_alignment="center")
    b1.markdown(f"#### Badges · {sum(b['earned'] for b in earned)} of {len(earned)}")
    monday = out["Date"].iloc[-1] - pd.Timedelta(days=out["Date"].iloc[-1].dayofweek)
    if b2.button("Week in review", key="open_review", icon=":material/auto_awesome:"):
        review(play.week_review(out, results, monday))
    ui.badge_grid(earned)

c1, c2, c3, c4 = st.columns(4)
with c1:
    ui.stat("Days with enough food", f"{s['enough']} of {s['days']}", f"aim: {st.session_state.get('level', 80)} %")
with c2:
    ui.stat("Leftover meals", ui.n(s["leftover"]), f"worth about RM {ui.n(s['value'])}")
with c3:
    ui.stat("Meals short", ui.n(s["short"]), f"on {s['short_days']} day{'s' if s['short_days'] != 1 else ''}")
with c4:
    ui.stat("Average difference", ui.n(s["difference"]), "meals a day off the forecast")

with st.container(border=True):
    st.subheader("Compared with preparing the same amount every day", anchor=False)
    st.table({"": ["Following the plan", f"Same amount every day ({ui.n(s['fixed'])} meals)"],
              "Leftover meals": [ui.n(s["leftover"]), ui.n(s["fixed_leftover"])],
              "Meals short": [ui.n(s["short"]), ui.n(s["fixed_short"])]})
    st.caption("Uses the meals prepared where they were entered, otherwise the plan shown that day.")

with st.container(border=True):
    st.subheader("Meals sold and forecast", anchor=False)
    chart = rows.drop(columns="Forecast").rename(columns={"Sold": "Meals sold", "Expected": "Forecast"})[
        ["Date", "Meals sold", "Forecast", "Low", "High"]]
    ui.chart(ui.sold_vs_forecast(chart), 400)
    st.caption("The shaded band is the expected range for each day. On special days the forecast includes the adjustment.")

with st.container(border=True):
    st.subheader("Recorded days", anchor=False)
    show = rows.assign(Result=[f"{ui.n(r.Leftover)} left over" if r.Leftover else (f"{ui.n(r.Short)} short" if r.Short else "exact")
                               for r in rows.itertuples()])
    show = show[["Date", "Period", "Forecast", "Plan", "Prepared", "Sold", "Result", "Note"]].iloc[::-1]
    edited = st.data_editor(show, hide_index=True, width="stretch", key="log_table",
                            disabled=[c for c in show.columns if c not in ("Sold", "Prepared", "Note")], column_config={
        "Date": st.column_config.DateColumn(format="ddd D MMM YYYY"),
        "Forecast": st.column_config.NumberColumn(format="%,.0f"), "Plan": st.column_config.NumberColumn(format="%,d"),
        "Prepared": st.column_config.NumberColumn(format="%,d", min_value=0, max_value=store.MAX_MEALS, step=1),
        "Sold": st.column_config.NumberColumn(format="%,d", min_value=0, max_value=store.MAX_MEALS, step=1, required=True),
        "Note": st.column_config.TextColumn(help="Click to add or change a note, for example an event or a closure.")})
    for (_, old), (_, new) in zip(show.iterrows(), edited.iterrows()):
        sold_changed = old["Sold"] != new["Sold"]
        prep_changed = not (pd.isna(old["Prepared"]) and pd.isna(new["Prepared"])) and old["Prepared"] != new["Prepared"]
        if sold_changed or prep_changed:
            try:
                store.correct(old["Date"], new["Sold"], new["Prepared"])
                st.rerun()
            except ValueError as err:
                st.error(f"{old['Date']:%a %d %b}: {err}")
        elif (old["Note"] or "") != (new["Note"] or ""):
            store.set_note(old["Date"], new["Note"] or "")
            st.rerun()
    st.caption("Click a cell to add a note or correct meals sold or prepared. Corrections are written into the note. "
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
