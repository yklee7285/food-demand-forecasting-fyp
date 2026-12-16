"""PlatePlan, the canteen meal forecast dashboard. Run with: streamlit run dashboard/app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
st.set_page_config(page_title="PlatePlan · Canteen meal forecast", page_icon=str(HERE / "assets" / "icon.svg"), layout="wide",
                   initial_sidebar_state="collapsed")
# The first visit loads the libraries and the saved model behind a message; later visits reuse them and show no message
with st.spinner("Getting PlatePlan ready: loading the forecast model..."):
    import insights  # noqa: E402
    import model  # noqa: E402
    import store  # noqa: E402
    import ui  # noqa: E402
    model.base_models()
ui.style()
st.logo(str(HERE / "assets" / "logo.svg"), icon_image=str(HERE / "assets" / "icon.svg"), size="large")

pages = [st.Page("views/today.py", title="Today's plan", icon=":material/rice_bowl:", default=True),
         st.Page("views/records.py", title="Results & records", icon=":material/set_meal:"),
         st.Page("views/what_if.py", title="What-if", icon=":material/soup_kitchen:"),
         st.Page("views/replay.py", title="Replay of past days", icon=":material/bento:"),
         st.Page("views/performance.py", title="Model performance", icon=":material/scale:"),
         st.Page("views/kitchen.py", title="Kitchen display", icon=":material/skillet:", visibility="hidden")]
nav = st.navigation(pages, position="top")

with st.sidebar:
    st.markdown("**PlatePlan**  \nCampus canteen meal planner · Monday to Saturday")
    log = store.load()
    alerts = [a for a in insights.alerts(insights.outcomes(log), st.session_state.get("level", 80) / 100) if a[0] == "warning"]
    last = f"{log['Date'].iloc[-1]:%a %d %b %Y}" if not log.empty else "nothing yet"
    learned = pd.Timestamp(model.meta()["train_dates"][1])
    st.caption(f"**Last recorded:** {last}  \nPatterns learned from sales up to {learned:%d %b %Y}; days recorded since then "
               "are used as recent sales.")
    if alerts:
        st.warning(f"{len(alerts)} alert{'s' if len(alerts) > 1 else ''} on the Results & records page.")
    st.info("Demo data: the sales are synthetic, generated for this project.")

nav.run()
