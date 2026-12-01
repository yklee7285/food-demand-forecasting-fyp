"""Impact measures, streaks, rings, badges, mascot mood, Beat the forecast, week in review and replay data."""
import numpy as np
import pandas as pd

import insights
import model

LOW_WASTE = 0.05      # a low-waste day leaves at most 5 % of what was prepared and does not run short
LOW_LEFTOVER = 0.10   # the weekly ring counts days that leave at most 10 % of what was prepared
SHARP = 50            # a sharpshooter day sells within 50 meals of the expected number


def fixed_amount():
    # Meals a canteen without forecasts would cook every day: the training average
    return round(model.csv("oof_residuals")["Actual"].mean())


# ---------- Impact: food waste reduction and financial loss reduction ----------

def impact(out):
    # Leftovers and their value under the plan compared with cooking the same amount every day
    if out.empty:
        return None
    fixed = fixed_amount()
    price = out["Date"].map(model.price_of)
    fixed_left = (fixed - out["Sold"]).clip(lower=0)
    fixed_short = (out["Sold"] - fixed).clip(lower=0)
    left, left_value, fixed_value = out["Leftover"].sum(), out["Value"].sum(), (fixed_left * price).sum()
    return {"days": len(out), "fixed": fixed, "leftover": left, "fixed_leftover": fixed_left.sum(),
            "short": out["Short"].sum(), "fixed_short": fixed_short.sum(),
            "meals_saved": fixed_left.sum() - left, "money_saved": fixed_value - left_value,
            "waste_reduction": 100 * (1 - left / fixed_left.sum()) if fixed_left.sum() else None,
            "money_reduction": 100 * (1 - left_value / fixed_value) if fixed_value else None,
            "prepared": out["Used"].sum(), "eaten": (out["Used"] - out["Leftover"]).sum()}


# ---------- Streaks, rings and mood ----------

def low_waste(out):
    return (out["Short"] == 0) & (out["Leftover"] <= LOW_WASTE * out["Used"])


def streak(out):
    # Days in a row, up to the last recorded day, with enough food
    count = 0
    for short in out["Short"].iloc[::-1]:
        if short > 0:
            break
        count += 1
    return count


def rings(out):
    # This week's progress: days with enough food, days with low leftovers, days recorded, out of the open days so far
    week = insights.period_rows(out, "This week")
    if week.empty:
        return None
    start = week["Date"].iloc[0] - pd.Timedelta(days=week["Date"].iloc[0].dayofweek)
    open_days = 6 - sum(1 for d in model_closed_in(start) if d.dayofweek < 6)
    return {"enough": int((week["Short"] == 0).sum()), "low": int((week["Leftover"] <= LOW_LEFTOVER * week["Used"]).sum()),
            "recorded": len(week), "open_days": max(open_days, len(week))}


def model_closed_in(start):
    # Closed days in the week starting on the given Monday
    import store
    closed = store.closed_days()["Date"]
    return [d for d in closed if start <= d < start + pd.Timedelta(days=7)]


def mood(out):
    # Mascot mood and greeting from the last recorded day
    if out.empty:
        return "hello", "Hello! Record today's sales at the end of the day and I'll keep score."
    last = out.iloc[-1]
    day = f"{last['Date']:%A}"
    if last["Short"] > 0:
        return "worried", f"{day} ran short by {insights.n(last['Short'])} meals. Today's plan has the usual safety margin."
    if last["Leftover"] <= LOW_LEFTOVER * last["Used"]:
        return "happy", f"{day} went well: only {insights.n(last['Leftover'])} meals left over."
    return "okay", f"{day} had {insights.n(last['Leftover'])} meals left over. Let's aim lower today."


# ---------- Beat the forecast ----------

def beat(out, guesses):
    # For recorded days with a staff guess: who was closer, the team or the forecast
    if out.empty or guesses.empty:
        return pd.DataFrame(columns=["Date", "Guess", "Sold", "Expected", "Winner"])
    joined = out.merge(guesses, on="Date")
    team, fc = (joined["Guess"] - joined["Sold"]).abs(), (joined["Expected"] - joined["Sold"]).abs()
    joined["Winner"] = np.where(team < fc, "Team", np.where(team > fc, "Forecast", "Tie"))
    return joined[["Date", "Guess", "Sold", "Expected", "Winner"]]


def beat_score(results, month_of=None):
    # Wins this month (the month of the last recorded day) for the team and the forecast
    if results.empty:
        return {"team": 0, "forecast": 0, "tie": 0}
    last = month_of or results["Date"].iloc[-1]
    month = results[(results["Date"].dt.year == last.year) & (results["Date"].dt.month == last.month)]
    counts = month["Winner"].value_counts()
    return {"team": int(counts.get("Team", 0)), "forecast": int(counts.get("Forecast", 0)), "tie": int(counts.get("Tie", 0))}


# ---------- Badges ----------

def _weeks(out):
    return out.groupby(out["Date"] - pd.to_timedelta(out["Date"].dt.dayofweek, unit="D"))


def badges(out):
    # The four badges: name, what earns it, short mark, earned or not, progress
    fixed = fixed_amount()
    weeks = list(_weeks(out)) if not out.empty else []
    week_saved = max([((fixed - w["Sold"]).clip(lower=0).sum() - w["Leftover"].sum()) for _, w in weeks], default=0)
    zero_short = any(len(w) >= 5 and (w["Short"] == 0).all() for _, w in weeks)
    low = int(low_waste(out).sum()) if not out.empty else 0
    explained = int((out["Unusual"] & out["Explained"]).sum()) if not out.empty else 0
    rows = [("Low-waste five", "5 days with at most 5 % left over and enough food", "5×", low >= 5, f"{min(low, 5)}/5"),
            ("Zero-shortage week", "A full week with enough food every day", "0", zero_short, "done" if zero_short else "not yet"),
            ("Big saver", "1,000 fewer meals thrown away in one week", "1k", week_saved >= 1000,
             f"best week {insights.n(max(week_saved, 0))}"),
            ("Detective", "Explain 5 unusual days with a note", "i", explained >= 5, f"{min(explained, 5)}/5")]
    return [dict(zip(["name", "rule", "mark", "earned", "progress"], r)) for r in rows]


# ---------- Week in review ----------

def week_review(out, results, monday):
    # Highlights of one Monday-to-Saturday week
    week = out[(out["Date"] >= monday) & (out["Date"] < monday + pd.Timedelta(days=7))]
    if week.empty:
        return None
    gap = (week["Sold"] - week["Expected"]).abs()
    busiest, sharpest = week.loc[week["Sold"].idxmax()], week.loc[gap.idxmin()]
    fixed = fixed_amount()
    score = beat_score(results[(results["Date"] >= monday) & (results["Date"] < monday + pd.Timedelta(days=7))], monday) \
        if not results.empty else {"team": 0, "forecast": 0, "tie": 0}
    return {"monday": monday, "days": len(week), "sold": week["Sold"].sum(), "daily": list(week["Sold"]),
            "labels": [f"{d:%a}" for d in week["Date"]], "busiest": busiest, "sharpest": sharpest,
            "sharp_gap": float(gap.min()), "enough": int((week["Short"] == 0).sum()), "leftover": week["Leftover"].sum(),
            "saved": (fixed - week["Sold"]).clip(lower=0).sum() - week["Leftover"].sum(), "score": score}


# ---------- Replay ----------

def replay(level=insights.DEFAULT_LEVEL):
    # The test period day by day as if the canteen had followed the plan: outcomes, running totals and events
    tp = model.csv("test_predictions")
    hist = model.history()
    log = pd.DataFrame({"Date": tp.index, "Period": hist.loc[tp.index, "Academic_Period"].values,
                        "Forecast": tp["Stacking 1"].values, "Plan": [insights.plan(f, level) for f in tp["Stacking 1"]],
                        "Adjustment (%)": 0, "Note": "", "Prepared": np.nan, "Sold": tp["Actual"].values})
    out = insights.outcomes(log)
    fixed = fixed_amount()
    out["Saved"] = ((fixed - out["Sold"]).clip(lower=0) - out["Leftover"]).cumsum()
    out["Enough so far"] = (out["Short"] == 0).cumsum()
    run, streaks = 0, []
    for short in out["Short"]:
        run = 0 if short > 0 else run + 1
        streaks.append(run)
    out["Streak"] = streaks
    events = []
    for i, r in out.iterrows():
        if r["Unusual"]:
            events.append((i, "warning", f"{r['Date']:%a %d %b} · unusual day ({'more' if r['Difference'] > 0 else 'fewer'} than expected)"))
        if i and r["Period"] != out.at[i - 1, "Period"]:
            events.append((i, "period", f"{r['Date']:%a %d %b} · {r['Period'].lower()} starts"))
        if abs(r["Sold"] - r["Expected"]) <= SHARP:
            events.append((i, "badge", f"{r['Date']:%a %d %b} · sharpshooter day ({abs(r['Sold'] - r['Expected']):.0f} meals off)"))
    return out, events


# ---------- Reason chips ----------

PERIOD_CHIP = {"Teaching": "Teaching week", "Mid-Semester Break": "Mid-semester break", "Semester Break": "Semester break"}


def reason_chips(contrib, cond):
    # The main reasons as short labels with their effect in meals, largest first (day effects combined)
    c = contrib.drop(["Weekend_Status", "Day_of_Week"], errors="ignore")
    c["Day"] = contrib.get("Weekend_Status", 0.0) + contrib.get("Day_of_Week", 0.0)
    c = c.reindex(c.abs().sort_values(ascending=False).index)
    label = {"Day": cond["Day_of_Week"], "Academic_Period": PERIOD_CHIP.get(cond["Academic_Period"], cond["Academic_Period"]),
             "Month": cond["Month"], "Price_per_meal": f"Meal price RM {cond['Price_per_meal']:.2f}"}
    chips = []
    for k, v in c.items():
        if abs(v) >= insights.THRESHOLD and len(chips) < 3:
            name = label.get(k) or f"{insights.NAMES[k]} {'higher' if v > 0 else 'lower'}"
            chips.append((f"{name} {insights.signed(v)}", "up" if v > 0 else "down"))
    return chips


def reason_text(contrib, cond):
    # The main reasons as one line, for hover text
    return " · ".join(t for t, _ in reason_chips(contrib, cond)) or "close to a typical day"


def past_reasons():
    # Main reasons behind each past forecast, from the saved explanations of the past days
    shap = model.csv("shap_test_stacking1")
    hist = model.history()
    out = {}
    for day, row in shap.iterrows():
        if day in hist.index:
            out[day] = reason_text(row.drop("base_value"), hist.loc[day].to_dict())
    return pd.Series(out, dtype=object)


def recent(out, days=14, short_days=7):
    # Headline numbers for the last ordinary days: average size of the miss and days that ran short
    ordinary = out[out["Counted"]] if not out.empty else out
    miss = ordinary.tail(days)
    short = ordinary.tail(short_days)
    return {"miss": float((miss["Sold"] - miss["Expected"]).abs().mean()) if len(miss) else None, "miss_days": len(miss),
            "short": int((short["Short"] > 0).sum()), "short_days": len(short)}


def week_conditions(frame, sales, period=None):
    # Conditions behind each day of the week ahead, built the same way as the week-ahead forecasts
    sales = sales.copy()
    conds = {}
    for r in frame.itertuples():
        conds[r.Date] = model.conditions(r.Date, sales, period=period if model.period_of(r.Date) is None else None)
        sales.loc[r.Date] = r.Forecast
    return conds
