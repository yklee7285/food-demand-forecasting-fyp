"""Daily log of meals sold and prepared (data/daily_log.csv) and the days the canteen is closed (data/closed_days.csv)."""
import os
from pathlib import Path

import pandas as pd

import model

DATA = Path(__file__).resolve().parent / "data"
LOG = Path(os.environ.get("DASHBOARD_LOG", DATA / "daily_log.csv"))
CLOSED = Path(os.environ.get("DASHBOARD_CLOSED", DATA / "closed_days.csv"))
GUESSES = Path(os.environ.get("DASHBOARD_GUESSES", DATA / "guesses.csv"))
COLUMNS = ["Date", "Period", "Forecast", "Plan", "Adjustment (%)", "Note", "Prepared", "Sold", "Ran out"]
MAX_MEALS = 50_000      # entries above this are refused as typing mistakes


# ---------- Recorded days ----------

def load():
    # All recorded days, oldest first
    if not LOG.exists():
        return pd.DataFrame(columns=COLUMNS)
    log = pd.read_csv(LOG, parse_dates=["Date"])
    log["Note"] = log["Note"].fillna("").astype(str)
    log["Prepared"] = pd.to_numeric(log["Prepared"], errors="coerce")
    log["Adjustment (%)"] = log["Adjustment (%)"].fillna(0).astype(int)
    log["Ran out"] = (log["Ran out"] if "Ran out" in log else False)
    log["Ran out"] = log["Ran out"].astype(str).str.lower().isin(["true", "1", "yes"])
    return log.sort_values("Date").reset_index(drop=True)


def _write(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, date_format="%Y-%m-%d")


def sales():
    # Meals sold per open day: the dataset before the log starts, then the recorded days
    hist = model.history()
    before = hist.loc[hist.index < model.test_start(), model.meta()["target"]].astype(float)
    log = load()
    return pd.concat([before, pd.Series(log["Sold"].astype(float).values, index=pd.DatetimeIndex(log["Date"]))])


def check(sold, prepared, plan=None):
    # Problems with an entry, in plain words (empty if it can be saved). Meals sold cannot be more than meals prepared;
    # when meals prepared is left empty the plan counts as prepared
    problems = []
    if sold is None or pd.isna(sold):
        problems.append("Enter the number of meals sold.")
    elif not float(sold).is_integer() or not 0 <= sold <= MAX_MEALS:
        problems.append(f"Meals sold must be a whole number from 0 to {MAX_MEALS:,}.")
    if prepared is not None and not pd.isna(prepared) and (not float(prepared).is_integer() or not 0 <= prepared <= MAX_MEALS):
        problems.append(f"Meals prepared must be a whole number from 0 to {MAX_MEALS:,}.")
    if not problems and sold is not None:
        if prepared is not None and not pd.isna(prepared) and sold > prepared:
            problems.append("Meals sold can't be more than meals prepared. Check both numbers.")
        elif (prepared is None or pd.isna(prepared)) and plan is not None and sold > plan:
            problems.append(f"Meals sold is more than the plan ({int(plan):,}). Enter how many meals were actually prepared.")
    return problems


def save(day, sold, prepared, forecast, plan, adjustment=0, note="", period=None, ran_out=False):
    # Record the current day; other days cannot be recorded, so none are skipped or entered twice
    day = pd.Timestamp(day)
    if day != current_day():
        raise ValueError(f"Only {current_day():%A %d %B %Y} can be recorded now.")
    problems = check(sold, prepared, plan)
    if problems:
        raise ValueError(" ".join(problems))
    row = {"Date": day, "Period": period or model.period_of(day), "Forecast": round(forecast, 1), "Plan": int(plan),
           "Adjustment (%)": int(adjustment), "Note": note, "Prepared": None if prepared is None else int(prepared),
           "Sold": int(sold), "Ran out": bool(ran_out)}
    log = load()
    _write(pd.DataFrame([row], columns=COLUMNS) if log.empty else pd.concat([log, pd.DataFrame([row])], ignore_index=True), LOG)


def set_note(day, note):
    # Add or change the note of a recorded day
    log = load()
    log.loc[log["Date"] == pd.Timestamp(day), "Note"] = note.strip()
    _write(log, LOG)


def correct(day, sold, prepared):
    # Correct the meals sold or prepared of a recorded day; the note keeps the old values
    log = load()
    i = log.index[log["Date"] == pd.Timestamp(day)][0]
    problems = check(sold, prepared, log.at[i, "Plan"])
    if problems:
        raise ValueError(" ".join(problems))
    old_sold, old_prep = log.at[i, "Sold"], log.at[i, "Prepared"]
    changes = []
    if int(sold) != old_sold:
        changes.append(f"sold corrected from {old_sold:,}")
    new_prep = None if prepared is None or pd.isna(prepared) else int(prepared)
    if (new_prep is None) != pd.isna(old_prep) or (new_prep is not None and new_prep != old_prep):
        changes.append(f"prepared corrected from {'blank' if pd.isna(old_prep) else f'{int(old_prep):,}'}")
    if not changes:
        return
    log.at[i, "Sold"], log.at[i, "Prepared"] = int(sold), new_prep
    note = log.at[i, "Note"]
    log.at[i, "Note"] = "; ".join([n for n in [note, ", ".join(changes)] if n])
    _write(log, LOG)


def set_ran_out(day, ran_out):
    # Mark whether food ran out before closing on a recorded day
    log = load()
    log.loc[log["Date"] == pd.Timestamp(day), "Ran out"] = bool(ran_out)
    _write(log, LOG)


def undo():
    # Remove the last recorded day; returns its date, or None if nothing was recorded
    log = load()
    if log.empty:
        return None
    _write(log.iloc[:-1], LOG)
    return log["Date"].iloc[-1]


# ---------- Closed days ----------

def closed_days():
    # Days the canteen is closed (for example public holidays), with the reason
    if not CLOSED.exists():
        return pd.DataFrame(columns=["Date", "Reason"])
    frame = pd.read_csv(CLOSED, parse_dates=["Date"])
    frame["Reason"] = frame["Reason"].fillna("").astype(str)
    return frame.sort_values("Date").reset_index(drop=True)


def close(day, reason=""):
    # Mark a day as closed; recorded days and Sundays cannot be closed
    day = pd.Timestamp(day)
    log = load()
    if day.dayofweek == 6:
        raise ValueError("The canteen is already closed on Sundays.")
    if not log.empty and day <= log["Date"].iloc[-1]:
        raise ValueError("Days that are already recorded cannot be marked as closed.")
    frame = closed_days()
    frame = frame[frame["Date"] != day]
    _write(pd.concat([frame, pd.DataFrame([{"Date": day, "Reason": reason.strip()}])], ignore_index=True), CLOSED)


def reopen(day):
    # Remove a day from the closed days
    frame = closed_days()
    _write(frame[frame["Date"] != pd.Timestamp(day)], CLOSED)


# ---------- Beat the forecast ----------

def guesses():
    # Staff guesses of a day's meals sold, one per day
    if not GUESSES.exists():
        return pd.DataFrame(columns=["Date", "Guess"])
    frame = pd.read_csv(GUESSES, parse_dates=["Date"])
    return frame.sort_values("Date").reset_index(drop=True)


def save_guess(day, guess):
    # Store or replace the staff guess for a day that is not yet recorded
    if guess is None or not float(guess).is_integer() or not 0 <= guess <= MAX_MEALS:
        raise ValueError(f"A guess must be a whole number from 0 to {MAX_MEALS:,}.")
    frame = guesses()
    frame = frame[frame["Date"] != pd.Timestamp(day)]
    _write(pd.concat([frame, pd.DataFrame([{"Date": pd.Timestamp(day), "Guess": int(guess)}])], ignore_index=True), GUESSES)


# ---------- Today ----------

def current_day():
    # The next open day to plan and record: the first test day, or the open day after the last recorded one
    log, closed = load(), closed_days()["Date"]
    if log.empty:
        day = model.test_start()
        return model.next_operating_day(day - pd.Timedelta(days=1), closed) if day in set(closed) else day
    return model.next_operating_day(log["Date"].iloc[-1], closed)


def reset():
    # Delete every recorded day, closed day and guess
    for path in (LOG, CLOSED, GUESSES):
        if path.exists():
            path.unlink()


# ---------- Adding days from a file ----------

UPLOAD_NAMES = {"date": "Date", "sold": "Sold", "meals sold": "Sold", "prepared": "Prepared", "meals prepared": "Prepared",
                "note": "Note", "period": "Period", "academic period": "Period", "ran out": "Ran out", "sold out": "Ran out"}
UPLOAD_MAX = 400


def read_upload(file):
    # Read and check a file of past days (Date, Sold, optional Prepared, Note and Period) before anything is saved;
    # the days must follow on from the current day without gaps, skipping Sundays and closed days
    try:
        raw = pd.read_csv(file, dtype=str, keep_default_na=False)
    except Exception:
        raise ValueError("The file could not be read. Save it as a CSV file (comma separated) and try again.")
    raw = raw.rename(columns=lambda c: UPLOAD_NAMES.get(str(c).strip().lower(), str(c).strip()))
    missing = [c for c in ("Date", "Sold") if c not in raw]
    if missing:
        raise ValueError(f"The file needs a {' and a '.join(missing)} column. The first row should hold the column names.")
    if raw.empty:
        raise ValueError("The file has no days in it.")
    if len(raw) > UPLOAD_MAX:
        raise ValueError(f"The file has {len(raw)} days; add at most {UPLOAD_MAX} at a time.")
    for c in ("Prepared", "Note", "Period", "Ran out"):
        if c not in raw:
            raw[c] = ""
    problems, rows = [], []
    # Dates as 2026-08-07 (year first) or 07/08/2026 (day first)
    text = raw["Date"].str.strip()
    iso = text.str.match(r"^\d{4}-\d{1,2}-\d{1,2}")
    dates = pd.Series([pd.to_datetime(t, errors="coerce", format="ISO8601" if i else "%d/%m/%Y") for t, i in zip(text, iso)])
    expected = current_day()
    closed = set(closed_days()["Date"])
    for i, (r, day) in enumerate(zip(raw.itertuples(), dates), start=2):
        if pd.isna(day):
            problems.append(f"Row {i}: '{r.Date}' is not a date.")
            break
        day = day.normalize()
        if day != expected:
            problems.append(f"Row {i}: expected {expected:%a %d %b %Y} next, found {day:%a %d %b %Y}. "
                            "Days must follow on from the last recorded day, one row per open day, in order.")
            break
        sold = pd.to_numeric(r.Sold.replace(",", ""), errors="coerce")
        prepared = pd.to_numeric(r.Prepared.replace(",", ""), errors="coerce") if r.Prepared.strip() else None
        period = r.Period.strip() or model.period_of(day)
        if period not in model.PERIODS:
            problems.append(f"Row {i}: {day:%d %b %Y} is after the saved calendar, so the Period column must say one of: "
                            f"{', '.join(model.PERIODS)}.")
            break
        problems += [f"Row {i}: {p}" for p in check(None if pd.isna(sold) else sold, prepared if prepared is None or not pd.isna(prepared) else -1)]
        rows.append({"Date": day, "Sold": None if pd.isna(sold) else int(sold),
                     "Prepared": None if prepared is None or pd.isna(prepared) else int(prepared),
                     "Note": r.Note.strip(), "Period": period,
                     "Ran out": str(r[list(raw.columns).index("Ran out") + 1]).strip().lower() in ("true", "1", "yes", "y")})
        expected = model.next_operating_day(day, closed)
    if problems:
        raise ValueError(" ".join(problems[:5]) + (f" (and {len(problems) - 5} more)" if len(problems) > 5 else ""))
    return pd.DataFrame(rows)


def upload_template():
    # Example file with the expected columns, starting at the current day
    day = current_day()
    return f"Date,Sold,Prepared,Ran out,Note\n{day:%Y-%m-%d},6500,7000,no,\n"
