"""PlatePlan, the canteen meal forecast dashboard. Run with: streamlit run dashboard/app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import insights  # noqa: E402
import model  # noqa: E402
import store  # noqa: E402
import ui  # noqa: E402

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title="PlatePlan", page_icon=str(HERE / "assets" / "icon.svg"), layout="wide")
ui.style()
st.logo(str(HERE / "assets" / "logo.svg"), icon_image=str(HERE / "assets" / "icon.svg"), size="large")

pages = [st.Page("views/today.py", title="Today", icon=":material/restaurant:", default=True),
         st.Page("views/records.py", title="Impact", icon=":material/eco:"),
         st.Page("views/what_if.py", title="What-if", icon=":material/tune:"),
         st.Page("views/replay.py", title="Replay", icon=":material/play_circle:"),
         st.Page("views/performance.py", title="Performance", icon=":material/insights:"),
         st.Page("views/kitchen.py", title="Kitchen display", icon=":material/tv:", visibility="hidden")]
nav = st.navigation(pages, position="top")

with st.sidebar:
    st.markdown("**PlatePlan**  \nCampus canteen meal planner · Monday to Saturday")
    st.slider("Chance of having enough food", 50, 95, int(insights.DEFAULT_LEVEL * 100), 5, format="%d%%", key="level",
              help="Higher means fewer days running short, but more leftovers.")
    log = store.load()
    alerts = [a for a in insights.alerts(insights.outcomes(log), st.session_state.level / 100) if a[0] == "warning"]
    last = f"{log['Date'].iloc[-1]:%a %d %b %Y}" if not log.empty else "nothing yet"
    learned = pd.Timestamp(model.meta()["train_dates"][1])
    st.caption(f"**Last recorded:** {last}  \n**Forecasts learned from sales up to:** {learned:%d %b %Y}")
    if alerts:
        st.warning(f"{len(alerts)} alert{'s' if len(alerts) > 1 else ''} on the Impact page.")
    st.info("Demo data: the sales are synthetic, generated for this project.")
    st.toggle("Demo mode", key="demo", help="Shows a button on the Today page that fills in the recorded sales, "
              "for stepping through days quickly in a presentation.")

nav.run()
