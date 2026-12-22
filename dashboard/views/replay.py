"""Replay: the result over all past days, then the days played back one by one as if the canteen had followed the plan."""
import streamlit as st

import insights
import play
import ui

SPEEDS = {"1 day a second": (1.0, 1), "2 days a second": (0.5, 1), "Week by week": (1.0, 6)}


@st.cache_data(show_spinner="Getting the replay ready...")
def load(level):
    return play.replay(level)


@st.cache_data(show_spinner=False)
def past_reasons():
    return play.past_reasons()


reasons = past_reasons()
level = st.session_state.get("level", 80)
out, events = load(level / 100)
episode, titles = play.episodes(out)
last = len(out) - 1
months = round((out["Date"].iloc[-1] - out["Date"].iloc[0]).days / 30.4)
ss = st.session_state
ss.setdefault("playing", False)

ui.header("Replay of past days", f"{months} months in about a minute",
          f"The {len(out)} days from {out['Date'].iloc[0]:%d %b} to {out['Date'].iloc[-1]:%d %b %Y}, played back as if the "
          f"canteen had prepared the amount suggested each day (enough food on about {level} % of days).")

# ---------- Result over all past days ----------
back = play.impact(out)
ui.entrance("replay", ["card_overall"], charts=False)
with st.container(key="card_overall"):
    st.markdown(f"#### Over all {back['days']} past days")
    st.caption(f"If the canteen had prepared the suggested amount every day, compared with cooking the same "
               f"{ui.n(back['fixed'])} meals every day.")
    ui.tiles([{"value": back["waste_reduction"], "decimals": 1, "suffix": " %", "kind": "big",
               "label": "less food thrown away", "icon": "scraps",
               "sub": f"{ui.n(back['meals_saved'])} fewer meals left over ({ui.n(back['leftover'])} instead of "
                      f"{ui.n(back['fixed_leftover'])})"},
              {"value": back["money_reduction"], "decimals": 1, "suffix": " %", "label": "less money lost on leftovers",
               "icon": "coin",
               "sub": f"RM {ui.n(back['money_saved'])} at each day's meal price"},
              {"value": back["ran_out"], "label": "days food ran out", "kind": "gold", "icon": "pot",
               "sub": f"instead of {back['fixed_ran_out']} with the fixed amount"},
              {"value": back["days"] - back["ran_out"], "label": f"of {back['days']} days with enough food", "icon": "plate",
               "sub": "food ran out on the other days"}],
             animate=not ss.get("tiles_seen"), columns="1.5fr 1fr 1fr 1fr", flat=True)
    ss["tiles_seen"] = True
    # Cooking exactly the forecast, with no safety margin, as a second comparison
    bt = insights.backtest(level / 100)
    plan, plain = bt.iloc[0], bt.iloc[1]
    st.markdown(f"Compared with cooking exactly the forecast (no safety margin), the plan leaves "
                f"{ui.n(plan['Leftover meals'] - plain['Leftover meals'])} more meals over ({ui.n(plan['Leftover meals'])} "
                f"instead of {ui.n(plain['Leftover meals'])}), but food runs out on "
                f"{int(len(out) - plan['Days with enough food'])} days instead of {int(len(out) - plain['Days with enough food'])}. "
                "The safety margin trades extra leftovers for far fewer days without enough food.")
    st.caption("Simulated on the synthetic sales used for this demonstration, where every customer is counted even on days "
               "food ran out. Less food waste supports UN Sustainable Development Goal 12.3 (halve food waste by 2030).")

st.markdown("### Day by day")


# Opens on the last day, so the full picture shows before playing from the start
ss.setdefault("replay_i", last)


def toggle():
    if ss.replay_i >= last:
        ss.replay_i = 0
    ss.playing, ss.finale = not ss.playing, False


def restart():
    ss.replay_i, ss.playing, ss.finale = 0, False, False


with st.container(horizontal=True, gap="medium", vertical_alignment="center"):
    st.button("Pause" if ss.playing else "Play from the start" if ss.replay_i >= last else "Play", key="replay_play",
              type="primary", on_click=toggle,
              icon=":material/pause:" if ss.playing else ":material/play_arrow:")
    st.button("Restart", key="replay_restart", on_click=restart, icon=":material/replay:")
    speed = st.segmented_control("Speed", list(SPEEDS), default="2 days a second", key="replay_speed",
                                 label_visibility="collapsed")
interval, step = SPEEDS[speed or "2 days a second"]


def finale():
    # Closing title card after the replay has played through: the result over all past days, counting up
    with st.container(key="dark_finale"):
        ui.html(f'<div class="greet epcard new" style="border:none;padding:0;background:none">{ui.mascot("streak", 90)}<div>'
                f'<div class="ep">Season finale · {back["days"]} days</div>'
                '<div class="t">If the canteen had followed the plan</div></div></div>')
        ui.tiles([{"value": back["waste_reduction"], "decimals": 1, "suffix": " %", "kind": "big", "label": "less food thrown away",
                   "icon": "scraps",
                   "sub": f"{ui.n(back['meals_saved'])} fewer meals left over"},
                  {"value": back["money_saved"], "prefix": "RM ", "label": "less lost on leftovers", "icon": "coin",
                   "sub": f"{back['money_reduction']:.1f} % less"},
                  {"value": back["ran_out"], "label": "days food ran out", "kind": "gold", "icon": "pot",
                   "sub": f"instead of {back['fixed_ran_out']} with the fixed amount"},
                  {"value": back["days"] - back["ran_out"], "label": f"of {back['days']} days with enough food", "icon": "plate"}],
                 animate=True, columns="1.5fr 1fr 1fr 1fr", flat=True)


@st.fragment(run_every=interval if ss.playing else None)
def stage():
    # Moves the replay on by one step each tick while playing, then draws the day reached so far
    if ss.playing:
        if ss.replay_i >= last:
            ss.playing = False
            st.rerun()
        ss.replay_i = min(ss.replay_i + step, last)
        # Playing through to the last day ends with the finale
        ss.finale = ss.replay_i >= last
    i = ss.replay_i
    st.select_slider("Day", options=list(range(last + 1)), key="replay_i", label_visibility="collapsed",
                     format_func=lambda j: f"Ep {episode.iloc[j]} · {out['Date'].iloc[j]:%a %d %b}")
    now = out.iloc[: i + 1]
    r = now.iloc[-1]
    mood, message = play.mood(now, next_plan="The next day's plan")
    # Episode title card; it slides in on the first day of each week
    e = int(episode.iloc[i])
    week = now[episode.iloc[: i + 1] == e]
    new = len(week) == 1
    if ss.get("finale") and i == last:
        finale()
    ui.html(f'<div class="epcard{" new" if new else ""}"><div class="ep">Episode {e} of {episode.max()}</div>'
            f'<div class="t">{titles[e]}</div></div>')
    ui.html(f'<div class="greet">{ui.mascot(mood, 72)}<div><div class="hi">Now showing · day {i + 1} of {len(out)}</div>'
            f'<div class="date" style="font-size:1.7rem">{r["Date"]:%A %d %B}</div>'
            f'<div class="bubble">{message}<br>{play.episode_result(week)}</div></div></div>')
    left, right = st.columns([2, 1], gap="medium")
    with left, st.container(key="card_replay_chart"):
        st.markdown("#### Meals sold and forecast, drawing day by day")
        frame = now.drop(columns="Forecast").rename(columns={"Sold": "Meals sold", "Expected": "Forecast"})[["Date", "Meals sold", "Forecast", "Low", "High"]]
        frame["Reasons"] = frame["Date"].map(reasons)
        ui.chart(ui.sold_vs_forecast(frame, domain=(out["Date"].iloc[0], out["Date"].iloc[-1])), 310)
    with right:
        saved = r["Saved"]
        ui.tiles([{"value": abs(saved), "label": "fewer meals thrown away so far" if saved >= 0 else "more meals left over so far",
                   "sub": f"compared with cooking the same {ui.n(play.fixed_amount())} meals every day", "kind": "big"}],
                 animate=False, columns="1fr")
        ui.stat("Days with enough food", f"{int(r['Enough so far'])} / {i + 1}")
        ui.stat("Streak", f"{int(r['Streak'])} days", "in a row with enough food")
    with st.container(key="card_events"):
        st.markdown("#### What happened")
        seen = [e for e in events if e[0] <= i][-6:][::-1]
        if seen:
            ui.events(seen)
        else:
            st.caption("Unusual days, new terms and close forecasts appear here as the replay runs.")


stage()
st.caption(f"A close forecast means sales within {play.SHARP} meals of the expected number. Unusual days are the ones "
           f"far outside the expected range, about 1 in 20 days. Leftovers and days food ran out use the suggested amount.")
