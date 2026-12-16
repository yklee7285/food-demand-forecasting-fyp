"""What-if: compare the forecast under changed conditions with the forecast under real conditions."""
import altair as alt
import pandas as pd
import streamlit as st

import insights
import model
import store
import ui

LAGS = ["Quantity_last_day", "Quantity_last_two_days", "Quantity_last_week"]


ui.entrance("what_if", ["card_conditions", "card_changed"])
ui.header("What-if", "What if conditions were different?",
          "Change the academic period, the meal price or recent sales and see how the forecast responds.")

today = store.current_day()
day = pd.Timestamp(st.date_input("Day", value=today.date(), min_value=model.test_start().date(), max_value=today.date(),
                                 format="DD/MM/YYYY", help="Today or any recorded day."))
if day.dayofweek == 6:
    st.warning("The canteen is closed on Sundays. Pick another day.")
    st.stop()
log = store.load()
logged = log.loc[log["Date"] == day, "Period"]
period_real = model.period_of(day) or (logged.iloc[0] if len(logged) else st.session_state.get(f"period_{today.date()}"))
real = model.conditions(day, store.sales(), period=period_real)
hist = model.history()
pmin, pmax = float(hist["Price_per_meal"].min()), float(hist["Price_per_meal"].max())
k = f"wi_{day.date()}"


def reset():
    # Put every control back to the real conditions of the chosen day
    st.session_state[f"{k}_period"] = real["Academic_Period"]
    st.session_state[f"{k}_price"] = min(max(round(real["Price_per_meal"], 1), pmin), pmax)
    st.session_state[f"{k}_preset"] = None
    for c in LAGS:
        st.session_state[f"{k}_{c}"] = float(min(max(round(real[c]), hist[c].min()), hist[c].max()))


if f"{k}_period" not in st.session_state:
    reset()


def preset(name):
    # Scenario cards: start from the real conditions and change one thing; tapping the chosen card again goes back
    chosen = st.session_state.get(f"{k}_preset")
    reset()
    if chosen == name:
        return
    st.session_state[f"{k}_preset"] = name
    if name == "break":
        st.session_state[f"{k}_period"] = "Semester Break"
    elif name == "price":
        st.session_state[f"{k}_price"] = min(st.session_state[f"{k}_price"] + 2, pmax)
    else:
        f = 0.8 if name == "quiet" else 1.2
        for c in LAGS:
            st.session_state[f"{k}_{c}"] = float(min(max(round(real[c] * f, -1), hist[c].min()), hist[c].max()))


t1, t2 = st.columns([3, 1], vertical_alignment="bottom")
t1.markdown("#### Try a special")
t1.caption("Tap a card to see how the forecast would change. Tap it again, or press Back to real conditions, to undo.")
t2.button("Back to real conditions", key="wi_back", on_click=reset, icon=":material/undo:", width="stretch")
cards = [("break", "Semester break", "Period set to semester break"), ("price", "Price up RM 2", "Average meal price + RM 2"),
         ("quiet", "Quiet week", "Recent sales 20 % lower"), ("busy", "Busy week", "Recent sales 20 % higher")]
active = st.session_state.get(f"{k}_preset")
for col, (name, title, sub) in zip(st.columns(4), cards):
    hint = "*On the menu now ✓*" if name == active else "*Tap to try →*"
    col.button(f"**{title}**  \n{sub}  \n{hint}", key=f"preset_{name}", on_click=preset, args=(name,), width="stretch",
               type="primary" if name == active else "secondary")


def moved():
    # A control moved by hand: the scenario is no longer one of the cards
    st.session_state[f"{k}_preset"] = None


left, right = st.columns([1, 2], gap="large")
with left, st.container(key="card_conditions"):
    st.markdown("#### Adjust")
    period = st.selectbox("Academic period", model.PERIODS, key=f"{k}_period", on_change=moved,
                          format_func=lambda p: p[0] + p[1:].lower())
    price = st.slider("Average meal price (RM)", pmin, pmax, step=0.1, format="RM %.2f", key=f"{k}_price", on_change=moved)
    lags = {c: st.slider(f"{insights.NAMES[c]} (meals)", float(hist[c].min()), float(hist[c].max()), step=1.0,
                         format="%,d", key=f"{k}_{c}", on_change=moved) for c in LAGS}
    st.caption("Recent sales are limited to the lowest and highest values seen so far.")
    st.button("Reset to real conditions", on_click=reset)

# Controls left at the real conditions (up to slider rounding) keep the exact real value
price = real["Price_per_meal"] if abs(price - real["Price_per_meal"]) < 0.05 else price
lags = {c: real[c] if abs(v - real[c]) < 1 else v for c, v in lags.items()}
scenario = dict(real, Academic_Period=period, Price_per_meal=price, **lags)
real_fc, scen_fc = model.forecast(real), model.forecast(scenario)
with right:
    c1, c2, c3 = st.container(key="bento_whatif").columns(3)
    with c1:
        ui.stat("Real conditions", ui.n(real_fc), "meals")
    # When the scenario changes, its number counts from the previous value to the new one
    before = st.session_state.get("scenario_shown", real_fc)
    moved = abs(before - scen_fc) >= 1
    st.session_state["scenario_shown"] = scen_fc
    with c2:
        ui.stat("Your scenario", ui.n(scen_fc), "meals", count=round(scen_fc) if moved else None, start=round(before))
    with c3:
        diff = round(scen_fc - real_fc)
        arrow = "▲ " if diff > 0 else "▼ " if diff < 0 else ""
        ui.stat("Difference", f"{arrow}{abs(diff):,d}" if diff else "0",
                f"meals {'more' if diff > 0 else 'fewer'} ({diff / real_fc:+.1%})".replace("-", "−") if diff else "meals")
    if moved:
        ui.count_up()
    with st.container(key="card_changed"):
        st.markdown("#### What changed")
        with st.spinner("Comparing your scenario with the real conditions..."):
            _, rc = ui.explain(tuple(real.items()))
            _, sc = ui.explain(tuple(scenario.items()))
        changed = [v for v in rc.index if abs(sc[v] - rc[v]) >= 5]
        show_all = st.toggle("Show all conditions", key="wi_all")
        keep = list(rc.index) if show_all else changed
        if not keep:
            st.caption("Nothing changed yet. Pick a scenario card or change a condition.")
        else:
            st.caption("How much each condition adds to or takes away from a typical day: real day in grey, your scenario "
                       "in purple." + ("" if show_all else " Only the conditions you changed are shown."))
            rc, sc = rc[keep], sc[keep]
            data = pd.concat([pd.DataFrame({"Factor": [insights.NAMES[v] for v in rc.index], "Meals": rc.values, "Case": "Real conditions"}),
                              pd.DataFrame({"Factor": [insights.NAMES[v] for v in sc.index], "Meals": sc.values, "Case": "Your scenario"})])
            order = [insights.NAMES[v] for v in rc.abs().sort_values(ascending=False).index]
            ui.chart(alt.Chart(data).mark_bar().encode(
                y=alt.Y("Factor:N", sort=order, title=None, axis=alt.Axis(labelLimit=260)), yOffset="Case:N",
                x=alt.X("Meals:Q", title="Meals, compared with a typical day"),
                color=alt.Color("Case:N", scale=alt.Scale(range=[ui.GREY, ui.BLUE]), legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["Case", "Factor", alt.Tooltip("Meals:Q", format="+,.0f")]).properties(height=int(1.2 * ui.bar_height(len(rc)))),
                int(1.2 * ui.bar_height(len(rc))) + 80)
ui.notice("explained", "Note:", "The meal price changes the forecast only a little, because the demo data was made without a "
          "price effect. The day of the week, month and weekend follow from the chosen day.")
