"""Checks that the dashboard reproduces the notebook and that the daily loop, advice and pages work."""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))


@pytest.fixture(autouse=True)
def fresh_log(tmp_path, monkeypatch):
    # Every test starts with an empty daily log in a temporary folder
    monkeypatch.setenv("DASHBOARD_LOG", str(tmp_path / "log.csv"))
    monkeypatch.setenv("DASHBOARD_CLOSED", str(tmp_path / "closed.csv"))
    import store
    monkeypatch.setattr(store, "LOG", tmp_path / "log.csv")
    monkeypatch.setattr(store, "CLOSED", tmp_path / "closed.csv")
    yield


import insights  # noqa: E402
import model  # noqa: E402
import play  # noqa: E402
import store  # noqa: E402


def record_recorded_days(k, exact=False):
    # Record the first k test days with their recorded sales, as staff would; returns the forecasts shown. With exact,
    # the full recorded sales are kept by entering enough meals prepared
    shown = []
    for _ in range(k):
        day = store.current_day()
        fc = model.forecast(model.conditions(day, store.sales()))
        shown.append(fc)
        sold, plan = int(model.history().loc[day, model.meta()["target"]]), insights.plan(fc)
        # The canteen can only sell what it prepared: on busier days all the plan is sold and food runs out
        if exact:
            store.save(day, sold, max(sold, plan), fc, plan)
        else:
            store.save(day, min(sold, plan), None, fc, plan, ran_out=sold >= plan)
    return shown


def test_inputs_match_notebook():
    # Inputs built from sales equal the notebook's scaled inputs, including the first day (missing lags) and a Monday
    mi, hist = model.csv("model_inputs"), model.history()
    sales = hist[model.meta()["target"]].astype(float)
    for d in [hist.index[0], hist.index[3], hist[hist.Day_of_Week == "Monday"].index[5], model.test_start(), hist.index[-1]]:
        built = model.inputs(model.conditions(d, sales)).ravel()
        assert np.allclose(built, mi.loc[d, model.meta()["columns"]].to_numpy(float), atol=1e-9), d


def test_parity_all_test_days():
    # Forecasts for every test day equal the notebook's
    hist = model.history()
    sales = hist[model.meta()["target"]].astype(float)
    tp = model.csv("test_predictions")
    fc = np.array([model.forecast(model.conditions(d, sales)) for d in tp.index])
    assert np.abs(fc - tp["Stacking 1"].to_numpy()).max() < 0.5


def test_daily_loop_reproduces_notebook():
    # Recording the recorded sales day by day gives exactly the notebook's forecasts for the next days
    shown = record_recorded_days(8, exact=True)
    assert np.abs(np.array(shown) - model.csv("test_predictions")["Stacking 1"].iloc[:8].to_numpy()).max() < 0.5
    assert store.current_day() == model.csv("test_predictions").index[8]


def test_store_rules():
    day = store.current_day()
    assert day == model.test_start()
    assert store.check(None, None) and store.check(1.5, None) and store.check(10, -1) and not store.check(10, None)
    with pytest.raises(ValueError):
        store.save(model.next_operating_day(day), 100, None, 100, 100)      # cannot skip a day
    store.save(day, 7000, 7500, 7400.0, 7900, -10, "Event")
    assert store.current_day() == model.next_operating_day(day)
    store.set_note(day, "Campus event")
    assert store.load()["Note"].iloc[0] == "Campus event"
    assert store.undo() == day and store.load().empty
    store.save(day, 7000, None, 7400.0, 7900)
    store.reset()
    assert store.load().empty


def test_sundays_skipped_and_calendar_end():
    assert model.next_operating_day(pd.Timestamp("2026-08-08")) == pd.Timestamp("2026-08-10")
    assert model.next_operating_day(model.last_data_day()) == pd.Timestamp("2027-01-01")
    assert model.period_of(pd.Timestamp("2027-01-02")) is None
    cond = model.conditions(pd.Timestamp("2027-01-02"), model.history()[model.meta()["target"]].astype(float), period="Semester Break")
    assert cond["Academic_Period"] == "Semester Break" and cond["Weekend_Status"] == "Weekend"


def test_week_ahead():
    sales = store.sales()
    wa = model.week_ahead(model.test_start(), sales, 6)
    assert len(wa) == 6 and (wa["Date"].dt.dayofweek < 6).all()
    assert abs(wa["Forecast"].iloc[0] - model.csv("test_predictions")["Stacking 1"].iloc[0]) < 0.5


def test_explanation_adds_up():
    cond = model.conditions(model.test_start(), store.sales())
    base, contrib = model.explain(cond)
    assert abs(base + contrib.sum() - model.forecast(cond)) < 1


def test_plan_and_outcomes():
    e = insights.errors()
    assert insights.plan(5000, 0.8) == int(np.ceil((5000 + np.quantile(e, 0.8)) / 10) * 10)
    assert insights.plan(5000, 0.8, -30) < insights.plan(5000, 0.8)
    log = pd.DataFrame({"Date": pd.to_datetime(["2026-08-07", "2026-08-08"]), "Period": ["Teaching"] * 2,
                        "Forecast": [7000.0, 4000.0], "Plan": [7500, 4400], "Adjustment (%)": [0, 0], "Note": ["", ""],
                        "Prepared": [7600, None], "Sold": [7200, 4600]})
    out = insights.outcomes(log)
    assert list(out["Leftover"]) == [400, 0] and list(out["RanOut"]) == [False, True]
    assert "400 meals were left over" in insights.compare(out.iloc[0])
    assert "Food ran out" in insights.compare(out.iloc[1]) and not out["Unusual"].iloc[1]
    assert not out["Counted"].iloc[1]


def test_sold_cannot_exceed_prepared():
    assert store.check(7000, 6900)
    assert store.check(7000, None, 6900)                        # blank prepared means the plan was prepared
    assert not store.check(6900, None, 6900) and not store.check(6900, 7000, 6000)
    with pytest.raises(ValueError):
        store.save(model.test_start(), 7000, 6900, 7000.0, 7500)
    store.save(model.test_start(), 7500, None, 7000.0, 7500, ran_out=True)
    assert bool(store.load()["Ran out"].iloc[0])
    store.set_ran_out(model.test_start(), False)
    out = insights.outcomes(store.load())
    assert not store.load()["Ran out"].iloc[0] and out["RanOut"].iloc[0]   # all of the plan sold still counts as running out
    s = insights.summary(out)
    assert s["ran_out"] == 1 and s["known_days"] == 0


def test_reason_wording():
    cond = {"Day_of_Week": "Saturday", "Weekend_Status": "Weekend", "Academic_Period": "Semester Break", "Month": "September",
            "Price_per_meal": 10.0}
    contrib = pd.Series({"Weekend_Status": -2100.0, "Day_of_Week": -340.0, "Academic_Period": -1890.0, "Month": 30.0})
    s = insights.reason(2030, 6420, contrib, cond)
    assert "it is a Saturday (−2,450)" in s and "it is the semester break (−1,900)" in s and "below a typical day" in s


def fake_log(diffs, adjustment=0, note="", prepared_gap=None, start="2026-08-10"):
    # A log of ordinary weekdays where sales differ from a 7,000-meal forecast by the given amounts
    days = pd.bdate_range(start, periods=len(diffs))
    fc = np.full(len(diffs), 7000.0)
    sold = (fc * (1 + adjustment / 100) + np.array(diffs)).astype(int)
    prepared = None if prepared_gap is None else (sold - np.array(prepared_gap)).astype(float)
    return pd.DataFrame({"Date": days, "Period": "Teaching", "Forecast": fc, "Plan": 7500, "Adjustment (%)": adjustment,
                         "Note": note, "Prepared": prepared if prepared is not None else np.nan, "Sold": sold})


def titles(log, level=0.8):
    return [a[1] for a in insights.alerts(insights.outcomes(log), level)]


def test_limits_from_past_errors():
    limits = insights.unusual_limits()
    assert limits[True][0] < -1000 and limits[True][1] > 1100 and limits[False][1] < limits[True][1]
    size, lean = insights.window_limits()
    assert 700 < size < 850 and 300 < lean < 420
    assert [insights.short_limit(x) for x in (0.5, 0.8, 0.95)] == [None, 4, 2]


def test_unusual_and_explained_days():
    log = fake_log([0, 50, -1500])
    assert titles(log)[0].startswith("Unusual day")
    log.loc[2, "Note"] = "Fire drill"
    assert titles(log)[0].startswith("Explained")
    assert not [t for t in titles(log) if t.startswith("Unusual")]


def test_adjusted_days_compared_with_adjusted_forecast():
    out = insights.outcomes(fake_log([0, 30, -40], adjustment=-20, note="Exam week"))
    assert not out["Unusual"].any() and not out["Counted"].any()
    assert "than the adjusted forecast" in insights.compare(out.iloc[0])


def test_accuracy_drift_and_on_track():
    rng = np.random.default_rng(0)
    assert "Forecasts are on track" in titles(fake_log(rng.normal(0, 300, 14)))
    assert "Forecasts have been too high lately" in titles(fake_log(rng.normal(-450, 150, 14)))
    assert "Forecasts have been too low lately" in titles(fake_log(rng.normal(450, 150, 14)))
    big = fake_log(np.tile([1000, -1000], 7))
    assert "Forecasts need updating" in titles(big)


def test_running_short_warning():
    short4 = fake_log([0] * 7, prepared_gap=[100, 100, 100, 100, -100, -100, -100])
    short3 = fake_log([0] * 7, prepared_gap=[100, 100, 100, -100, -100, -100, -100])
    assert "Food keeps running out" in titles(short4, 0.8)
    assert "Food keeps running out" not in titles(short3, 0.8)
    assert "Food keeps running out" in titles(short3, 0.95)
    assert "Food keeps running out" not in titles(short4, 0.5)


def test_closed_days():
    first = store.current_day()
    store.close(first, "Public holiday")
    assert store.current_day() == model.next_operating_day(first)
    with pytest.raises(ValueError):
        store.close(pd.Timestamp("2026-08-09"))                      # a Sunday
    wa = model.week_ahead(store.current_day(), store.sales(), 6, closed=[pd.Timestamp("2026-08-12")])
    assert pd.Timestamp("2026-08-12") not in set(wa["Date"])
    store.reopen(first)
    assert store.current_day() == first
    day = store.current_day()
    store.save(day, 7000, None, 7000.0, 7500)
    with pytest.raises(ValueError):
        store.close(day)                                             # already recorded


def test_corrections():
    day = store.current_day()
    store.save(day, 750, 8000, 7400.0, 7900)
    store.correct(day, 7500, 8000)
    row = store.load().iloc[0]
    assert row["Sold"] == 7500 and "sold corrected from 750" in row["Note"]
    with pytest.raises(ValueError):
        store.correct(day, -5, None)


def test_special_day_suggestion():
    log = fake_log([0, 0, 0], adjustment=-20, note="Exam week")
    log["Sold"] = [5700, 5600, 5650]
    count, effect = insights.past_effect(log, "Exam week")
    assert count == 3 and -21 < effect < -18
    assert insights.nearest_level(effect) == "Fewer than usual"
    assert insights.past_effect(log, "Campus event") == (0, None)


def test_prep_sheet():
    wa = model.week_ahead(model.test_start(), store.sales(), 6)
    html = insights.prep_sheet(model.test_start(), "Teaching", 7930, 7459, 6690, 8150, "Because.", 0.8, -10, "Event", wa.iloc[1:])
    assert "7,930 meals" in html and "Friday 07 August 2026" in html and "-10 %" in html


# ---------- Pages ----------

STAFF_PAGES = ["views/today.py", "views/records.py", "views/what_if.py", "views/replay.py", "views/kitchen.py"]
JARGON = r"\b(SHAP|LIME|MAE|RMSE|SMAPE|R²|R2|Ridge|regression|algorithm|lag|lags|percentile|out-of-fold|stacking|model|XGBoost|SVR|dataset)\b"


def app_test():
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(HERE / "app.py"), default_timeout=180)


def page_text(at):
    # All text the viewer sees on the page, sidebar included
    parts = []
    for kind in ["markdown", "caption", "title", "header", "subheader", "info", "warning", "success", "error", "button",
                 "number_input", "selectbox", "text_input", "slider", "expander", "radio", "date_input"]:
        for el in getattr(at, kind, []):
            for attr in ["value", "label", "body", "help", "placeholder"]:
                v = getattr(el, attr, None)
                if isinstance(v, str):
                    parts.append(v)
    return " ".join(parts)


def test_staff_pages_load_without_jargon():
    record_recorded_days(8)
    for page in STAFF_PAGES:
        at = app_test()
        at.run()
        if page != STAFF_PAGES[0]:
            at.switch_page(page).run()
        assert not at.exception, (page, at.exception)
        found = re.findall(JARGON, page_text(at), flags=re.IGNORECASE)
        assert not found, (page, sorted(set(found)))


def test_performance_page_loads():
    at = app_test()
    at.run()
    at.switch_page("views/performance.py").run()
    assert not at.exception
    at.button(key="lime").click().run()
    assert not at.exception


def test_record_through_the_page():
    at = app_test()
    at.run()
    assert not [b for b in at.button if b.key == "demo_fill"]          # hidden unless demo mode is on
    at.toggle(key="demo_toggle").set_value(True).run()
    at.button(key="demo_fill").click().run()
    assert at.checkbox(key="same_2026-08-07").value
    at.button(key="save_day").click().run()
    assert not at.exception
    assert store.current_day() == pd.Timestamp("2026-08-08")
    row = store.load().iloc[0]
    assert row["Sold"] <= row["Plan"] and bool(row["Ran out"]) == (row["Sold"] == row["Plan"])
    at.button(key="undo").click().run()                             # confirmed inside the undo pop-up
    assert store.load().empty


def test_impact_measures():
    # Fewer meals thrown away and money saved against cooking the same amount every day, over all past days
    out, events = play.replay()
    imp = play.impact(out)
    assert imp["fixed"] == round(model.csv("oof_residuals")["Actual"].mean())
    assert imp["meals_saved"] == imp["fixed_leftover"] - imp["leftover"] == out["Saved"].iloc[-1]
    assert imp["waste_reduction"] == pytest.approx(100 * imp["meals_saved"] / imp["fixed_leftover"])
    assert imp["prepared"] == imp["eaten"] + imp["leftover"]
    assert 0 < imp["waste_reduction"] < 100 and 0 < imp["money_reduction"] < 100
    assert len(out) == len(model.csv("test_predictions")) and events


def test_streak_and_mood():
    out = insights.outcomes(pd.DataFrame())
    assert play.mood(out)[0] == "hello"
    record_recorded_days(6)
    out = insights.outcomes(store.load())
    expected = 0
    for ran_out in out["RanOut"][::-1]:
        if ran_out:
            break
        expected += 1
    assert play.streak(out) == expected <= play.best_streak(out) <= len(out)
    assert play.mood(out)[0] in {"happy", "okay", "worried"}


def test_tradeoff_between_settings():
    # A higher chance of enough food means food runs out on fewer days but more is left over
    t = play.tradeoff()
    assert t["Days food ran out"].is_monotonic_decreasing and t["Meals left over"].is_monotonic_increasing
    assert t.loc[t["Setting"] == 80, "Days food ran out"].item() == 126 - int(insights.backtest(0.8).iloc[0]["Days with enough food"])


def test_new_pages_work():
    record_recorded_days(8)
    at = app_test()
    at.run()
    at.slider(key="level_pick").set_value(90).run()                     # the safety-margin choice is on the plan card
    assert not at.exception and at.session_state["level"] == 90
    at.switch_page("views/records.py").run()
    assert not at.exception
    at.segmented_control(key="days_view").set_value("Leftover calendar").run()
    at.segmented_control(key="period").set_value("Week").run()
    assert not at.exception
    at.switch_page("views/replay.py").run()
    at.select_slider(key="replay_i").set_value(40).run()
    assert not at.exception
    at.switch_page("views/what_if.py").run()
    for name in ("break", "price", "quiet", "busy"):
        at.button(key=f"preset_{name}").click().run()
        assert not at.exception


def test_upload_checks_then_adds_days():
    import io
    day = store.current_day()
    nxt = model.next_operating_day(day)
    sold = model.history()[model.meta()["target"]]
    good = f"Date,Meals sold,Prepared,Note\n{day:%d/%m/%Y},{sold[day]},,\n{nxt:%Y-%m-%d},{sold[nxt]},7000,event\n"
    with pytest.raises(ValueError, match="expected"):
        store.read_upload(io.StringIO(f"Date,Sold\n{nxt:%Y-%m-%d},5000\n"))     # a gap is refused
    with pytest.raises(ValueError, match="whole number"):
        store.read_upload(io.StringIO(f"Date,Sold\n{day:%Y-%m-%d},12.5\n"))
    with pytest.raises(ValueError, match="Date"):
        store.read_upload(io.StringIO("Day,Sold\n1,2\n"))
    assert store.load().empty                                                  # nothing saved by a bad file
    days = store.read_upload(io.StringIO(good))
    assert days["Date"].tolist() == [day, nxt] and days["Prepared"].tolist()[1] == 7000
    at = app_test()
    at.switch_page("views/records.py").run()
    assert not at.exception


def test_tags_teach_the_special_day_suggestion_and_week_reasons():
    # Days tagged with a reason, adjusted or not, feed the suggestion; days food ran out are left out
    record_recorded_days(3)
    for d in store.load()["Date"]:
        store.set_note(d, "Exam week")
    store.set_ran_out(store.load()["Date"].iloc[0], True)
    count, effect = insights.past_effect(store.load(), "Exam week")
    assert count == 2 and effect is not None
    day, sales = store.current_day(), store.sales()
    week = model.week_ahead(day, sales, 6)
    conds = play.week_conditions(week, sales)
    assert [model.forecast(c) for c in conds.values()] == pytest.approx(week["Forecast"].tolist())
    reasons = play.past_reasons()
    assert len(reasons) == len(model.csv("test_predictions")) and reasons.str.len().gt(0).all()


def test_model_switch_and_date_range():
    record_recorded_days(8)
    at = app_test()
    at.switch_page("views/performance.py").run()
    for name in ("RF", "Seasonal naive", "LSTM"):
        at.segmented_control(key="perf_model").set_value(name).run()
        assert not at.exception
    at.switch_page("views/records.py").run()
    at.segmented_control(key="period").set_value("Choose dates").run()
    assert not at.exception


@pytest.mark.parametrize("level,adjustment", [(80, 0), (95, -20), (50, 10)])
def test_walkthrough_adds_up_to_the_plan(level, adjustment):
    # The cooking-pot steps start at a typical day, pass through the forecast and end exactly at the amount to prepare
    day = store.current_day()
    cond = model.conditions(day, store.sales())
    fc = model.forecast(cond)
    base, contrib = model.explain(cond)
    prepare = insights.plan(fc, level / 100, adjustment)
    steps = insights.plan_steps(fc, base, contrib, cond, prepare, level, adjustment, "Exam week")
    assert steps[0]["total"] == insights.rnd(base, 10)
    assert steps[-1]["total"] == prepare == steps[0]["total"] + sum(s["change"] for s in steps)
    expected = fc * (1 + adjustment / 100)
    margin = next(s for s in steps if s["kind"] == "margin")
    assert margin["change"] == prepare - round(expected, -1)
    assert any(s["kind"] == "special" for s in steps) == bool(adjustment)


def test_replay_episodes_cover_every_week():
    out, _ = play.replay()
    episode, titles = play.episodes(out)
    assert sorted(titles) == list(range(1, episode.max() + 1))
    assert (out.groupby(episode)["Date"].apply(lambda d: d.dt.isocalendar().week.nunique()) == 1).all()
    line = play.episode_result(out[episode == 1])
    assert line.startswith("This week so far:") and line.endswith(".")
