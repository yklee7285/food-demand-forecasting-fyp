"""Performance: accuracy, training time, explanations and limitations, from the notebook's final run."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import binomtest, wilcoxon

import insights
import model
import ui

m = model.meta()
tp = model.csv("test_predictions")
res = model.table("results")
s1 = res.loc[[i for i in res.index if i.startswith("Stacking 1")][0]]
naive = res.loc[[i for i in res.index if i.startswith("Seasonal naive")][0]]
tune = model.table("tuning_comparison").loc["Stacking 1"]

ui.header("Model performance", "How good is the model?",
          f"Test period {pd.Timestamp(m['test_dates'][0]):%d %b} to {pd.Timestamp(m['test_dates'][1]):%d %b %Y}: {len(tp)} days "
          "the model never saw in training. "
          "All figures come from the final run of notebooks/synthetic_canteen/canteen_methodology_improved.ipynb.")

with st.container(key="bento_performance"):
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.stat("Average error (MAE)", ui.n(s1["MAE"]), "meals per day")
    with c2:
        ui.stat("R²", f"{s1['R2']:.3f}", "the noise in the data caps it at about 0.88")
    with c3:
        ui.stat("Better than the baseline by", f"{1 - s1['MAE'] / naive['MAE']:.0%}", f"same weekday last week, MAE {ui.n(naive['MAE'])}")
    with c4:
        ui.stat("Training", f"{tune['Total time (s)'].iloc[0] / tune['Total time (s)'].iloc[1]:.1f}× faster",
                "than tuning the whole stack with a grid search, as reconstructed from Seyam et al. (2025)")

st.markdown("#### What this project adds")
st.caption("It replicates the stacking ensemble of Seyam et al. (2025) on a synthetic university-canteen dataset, then improves "
           "it in three ways (research objectives, RO).")
ui.entrance("performance", ["card_ro1", "card_ro2", "card_ro3"])
r1, r2, r3 = st.columns(3)
with r1, st.container(key="card_ro1"):
    ui.html(f'<div class="stat flat"><div class="label">RO1 · Faster training</div><div class="value">{tune["Total time (s)"].iloc[0] / tune["Total time (s)"].iloc[1]:.1f}× faster</div></div>')
    # Total training time of Stacking 1 with each way of tuning its final step, as a race on the first visit
    first = "race_seen" not in st.session_state
    st.session_state["race_seen"] = True
    ui.race([("Grid search around the whole stack", tune["Total time (s)"].iloc[0], False),
             ("RidgeCV", tune["Total time (s)"].iloc[1], True)], animate=first)
    st.markdown("The stack's final step is tuned with RidgeCV instead of a grid search that retrains the whole stack. "
                "Same forecasts. See the Training time tab.")
with r2, st.container(key="card_ro2"):
    ui.html('<div class="stat flat"><div class="label">RO2 · Other datasets</div><div class="value">3 more datasets</div></div>')
    st.markdown("Canteen waste, meal delivery and restaurant waste, in the project notebooks. The stacks beat every single "
                "model on meal delivery; the canteen-waste data had no pattern any model could learn.")
with r3, st.container(key="card_ro3"):
    ui.html('<div class="stat flat"><div class="label">RO3 · Explanations</div><div class="value">SHAP + LIME</div></div>')
    st.markdown("Show what drives each forecast: the What drives the forecast tab, and the reasons on Today's plan.")
st.caption("Stacking 1 is used because it is the authors' ensemble that the project set out to improve. On this data it is as "
           "accurate as the best single model (Random Forest), because random day-to-day noise limits every model.")

acc, speed, drivers, about = st.tabs(["Accuracy", "Training time", "What drives the forecast", "About and limitations"])

with acc:
    cols = ["MAE", "RMSE", "SMAPE (%)", "R2", "Training time (s)", "Accuracy (%)"]
    show = res[cols].rename(columns={"R2": "R²", "Accuracy (%)": "Accuracy = 100 − MAPE (%)"})
    st.dataframe(show.style.format("{:,.2f}").format("{:.3f}", subset=["R²"]).apply(
        lambda r: ["font-weight:bold;background-color:rgba(109,40,217,.14)" if r.name.startswith("Stacking 1") else "" for _ in r],
        axis=1), width="stretch", column_config={"_index": st.column_config.Column("Model", width=290)})
    st.caption("The dashboard uses Stacking 1 (highlighted). Errors are in meals. Accuracy = 100 − MAPE is the metric used by Seyam et al. (2025), "
               "shown for comparison only. Stacking training times cover the stack only.")
    singles = [c for c in ["RF", "XGBoost", "SVR", "LSTM"] if c in tp]
    err = {c: np.abs(tp["Actual"] - tp[c]) for c in singles + ["Stacking 1"]}
    best = min(singles, key=lambda c: err[c].mean())
    p = wilcoxon(err["Stacking 1"], err[best]).pvalue
    st.write(f"Stacking 1 vs the best single model ({best}): MAE {err['Stacking 1'].mean():,.1f} vs {err[best].mean():,.1f}; "
             f"Wilcoxon signed-rank p = {p:.2f}, so the difference is {'' if p < 0.05 else 'not '}significant at the 5 % level.")
    with st.container(key="models_box"):
        st.markdown("#### Compare the models on the test days")
        names = {c: next(i for i in res.index if i.startswith(c)) for c in tp.columns if c != "Actual"}
        pick = st.segmented_control("Model", list(names), default="Stacking 1", key="perf_model") or "Stacking 1"
        r = res.loc[names[pick]]
        d1, d2, d3, d4 = st.columns(4)
        with d1:
            ui.html(ui.dial(r["MAE"], 1000, "MAE (meals)", ui.n(r["MAE"]), lower_better=True))
        with d2:
            ui.html(ui.dial(r["R2"], 1, "R²", f"{r['R2']:.3f}"))
        with d3:
            ui.html(ui.dial(r["SMAPE (%)"], 20, "SMAPE", f"{r['SMAPE (%)']:.2f} %", lower_better=True))
        with d4:
            ui.stat("Training time", f"{r['Training time (s)']:,.2f} s",
                    "stack only" if pick.startswith("Stacking") else "single model")
        line = "Baseline (same weekday last week)"
        cols = {"Actual": "Meals sold", pick: f"Forecast: {pick}"}
        if pick != "Seasonal naive":
            cols["Seasonal naive"] = line
        chart = tp[list(cols)].rename(columns=cols).rename_axis("Date").reset_index().rename(columns={f"Forecast: {pick}": "Forecast"})
        days = [d.date() for d in chart["Date"]]
        start, end = st.select_slider("Days shown (drag either end)", options=days, value=(days[0], days[min(27, len(days) - 1)]),
                                      format_func=lambda d: f"{d:%d %b}", key="perf_range")
        chart = chart[(chart["Date"] >= pd.Timestamp(start)) & (chart["Date"] <= pd.Timestamp(end))]
        ui.chart(ui.sold_vs_forecast(chart, extra=line if pick != "Seasonal naive" else None), 400)
        st.caption(f"Orange dashed line: {names[pick]}. Dial scales: MAE 0 to 1,000 meals, R² 0 to 1, SMAPE 0 to 20 %; "
                   "a fuller dial is better. The dashboard itself always uses Stacking 1.")
    st.markdown("**Preparation plan on the test days** (safety margin from the out-of-fold errors on the training days)")
    level = st.session_state.get("level", 80) / 100
    bt = insights.backtest(level)
    st.dataframe(bt.style.format("{:,.0f}"), width="stretch")
    st.caption(f"Days with enough food under the plan: {bt.iloc[0]['Days with enough food'] / len(tp):.0%} (aim {level:.0%}). "
               "Unmet demand is estimated: it can be counted only because the synthetic sales stand for full demand. In a real "
               "canteen, sales stop when food runs out, so only the days food ran out can be counted.")
    lo, hi = zip(*[insights.likely_range(f) for f in tp["Stacking 1"]])
    inside = (tp["Actual"] >= lo) & (tp["Actual"] <= hi)
    test = binomtest(int(inside.sum()), len(tp), insights.RANGE[1] - insights.RANGE[0])
    ci = test.proportion_ci()
    st.caption(f"Check of the \"most likely\" range (10th to 90th percentile of the out-of-fold errors, aimed at 80 % of days): "
               f"actual sales fell inside on {inside.sum()} of {len(tp)} test days ({inside.mean():.0%}), "
               f"{int((tp['Actual'] < lo).sum())} below and {int((tp['Actual'] > hi).sum())} above. Binomial test against "
               f"80 %: p = {test.pvalue:.2f}, 95 % confidence interval {ci.low:.0%} to {ci.high:.0%}, so the range is consistent "
               "with its stated coverage.")

with speed:
    t = tune.reset_index()[["Meta-learner tuning", "alpha", "MAE", "R2", "Stacking time (s)", "Total time (s)"]].rename(columns={"R2": "R²"})
    st.dataframe(t.style.format({"alpha": "{:g}", "MAE": "{:,.1f}", "R²": "{:.3f}", "Stacking time (s)": "{:.1f}",
                                 "Total time (s)": "{:.1f}"}), hide_index=True, width="stretch")
    st.caption("RidgeCV chooses the Ridge alpha from one fit of the stack instead of refitting it for every candidate alpha. "
               "Total time includes the base models' grid searches. Times are single measurements.")

with drivers:
    imp = model.table("global_importance")
    g = pd.DataFrame({"Input": [insights.NAMES.get(v, v) for v in imp.index],
                      "Meals": imp[("Mean |SHAP| (meals)", "Stacking 1")].values, "Share": imp[("Share (%)", "Stacking 1")].values})
    g = g[g.Meals > 0].sort_values("Meals", ascending=False)
    g["Label"] = [f"{v:.1f} %" for v in g.Share]
    bars = alt.Chart(g).mark_bar(color=ui.BLUE).encode(
        x=alt.X("Meals:Q", title="Mean absolute SHAP value (meals)"), y=alt.Y("Input:N", sort=list(g.Input), title=None,
                                                                           axis=alt.Axis(labelLimit=260)),
        tooltip=["Input", alt.Tooltip("Meals:Q", format=",.1f"), alt.Tooltip("Share:Q", format=".1f")])
    ui.chart((bars + bars.mark_text(align="left", dx=3, color="#333").encode(text="Label:N")).properties(
        height=ui.bar_height(len(g))), ui.bar_height(len(g)) + 80)
    st.caption("Global SHAP importance over the test days. Weekend status and day of the week carry the same Saturday "
               "information and should be read together.")
    st.markdown("**LIME for one test day**")
    lday = st.date_input("Test day", value=tp.index[0].date(), min_value=tp.index[0].date(), max_value=tp.index[-1].date(),
                         format="DD/MM/YYYY", key="lime_day")
    if pd.Timestamp(lday).dayofweek == 6:
        st.warning("Sunday is not an operating day.")
    elif st.button("Run LIME", key="lime"):
        hist = model.history()
        cond = model.conditions(lday, hist.loc[hist.index < pd.Timestamp(lday), m["target"]].astype(float))
        with st.spinner("Running LIME for this day (a few seconds)...", show_time=True):
            st.dataframe(model.lime_table(cond).round(1), hide_index=True, width="stretch")
        st.caption("LIME changes each one-hot column on its own, so its conditions use the scaled inputs and only its top "
                   "variables are compared with SHAP's.")

with about:
    err = model.csv("oof_residuals")["Error"]
    q = err.quantile(insights.DEFAULT_LEVEL)
    excess = (err[err > q] - q).mean()
    st.markdown(f"""
**Project.** Final-year project *Machine Learning-Based Food Demand Forecast System*: forecast daily meal demand so that a
canteen prepares closer to what it sells and wastes less food.

**Data.** Synthetic daily meals sold, Monday to Saturday, {pd.Timestamp(m['train_dates'][0]):%d %b %Y} to {pd.Timestamp(m['test_dates'][1]):%d %b %Y}, generated from
assumed day-of-week and academic-period effects plus random variation. Not recorded sales.

**Model.** Stacking 1: Random Forest, XGBoost and SVR, combined by a Ridge regression (alpha chosen by RidgeCV). Trained on
days up to {pd.Timestamp(m['train_dates'][1]):%d %b %Y}; evaluated on the days after. The dashboard loads the model saved by the notebook and never
retrains it. Recorded days only update the recent-sales inputs.

**Explanations.** The reason on the Today's plan page comes from SHAP values (permutation explainer, 100 reference training days):
each forecast is split into a typical day plus one contribution per input. LIME, a second method, is in the What drives the forecast tab.

**Limitations.**
- The data is synthetic, so accuracy figures do not describe a real canteen.
- Accuracy is close to the limit set by the random noise in the data (R² about 0.88); all models score about the same.
- Forecasts are one day ahead; the week-ahead view feeds forecasts back in and is a rough guide only.
- The preparation plan assumes future forecast errors look like the training ones.
- Censored demand: when food runs out, meals sold are lower than demand. The dashboard marks these days, leaves them out
  of the accuracy and unusual-day checks, and counts days food ran out rather than meals short. Their sales still feed the
  next forecasts unchanged, which can pull forecasts down after several sell-outs in a row (a downward spiral). In real use,
  demand on a sell-out day could be estimated as the amount prepared plus the average excess beyond the safety margin in
  the training errors (about {round(float(excess), -1):,.0f} meals at the {insights.DEFAULT_LEVEL:.0%} level) before it is used as an input.
- Price has no effect in the generated data. Days after 31 December 2026 need the academic period entered by hand.
""")
    v = m["versions"]
    st.caption(f"Model exported {m['exported']} · Python {v['python']} · scikit-learn {v['scikit-learn']} · XGBoost {v['xgboost']} "
               f"· SHAP {v['shap']}")
