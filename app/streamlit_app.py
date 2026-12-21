import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ASSETS = Path(__file__).parent / "assets"
LEAD_HOURS = 2

st.set_page_config(page_title="Ride demand risk", layout="wide")


@st.cache_data
def load_predictions() -> pd.DataFrame:
    df = pd.read_parquet(ASSETS / "predictions.parquet")
    zones = pd.read_csv(ASSETS / "zones.csv")
    df = df.merge(zones, on="zone_id", how="left")
    df["period"] = df["period"].astype(str)
    df["target_ts"] = df["hour_ts"] + pd.Timedelta(hours=LEAD_HOURS)
    return df


@st.cache_data
def load_geojson() -> dict:
    return json.loads((ASSETS / "zones.geojson").read_text(encoding="utf-8"))


@st.cache_data
def load_table(name: str) -> pd.DataFrame:
    return pd.read_csv(ASSETS / name)


pred = load_predictions()
geo = load_geojson()
YES_NO = {1: "yes", 0: "no"}

st.title("NYC ride-hailing: which zones will be short of drivers in 2 hours?")
st.caption(
    "Risk = high demand AND long rider waits, compared with the same zone and hour of the "
    "week in the previous 8 weeks. Data: NYC TLC high-volume for-hire trips, Nov 2023 to Aug 2024."
)

tab_map, tab_zone, tab_model, tab_method = st.tabs(
    ["Risk map", "Zone explorer", "Model", "Method and limits"]
)

with tab_map:
    period = st.radio("Period", ["test", "validation"], horizontal=True)
    part = pred[pred["period"] == period]

    events = part.groupby("hour_ts")["actual"].sum().sort_values(ascending=False).head(20)
    options = ["Pick a time manually"] + [
        f"{t:%Y-%m-%d %H:00}  ({int(n)} zones high-risk 2h later)" for t, n in events.items()
    ]
    choice = st.selectbox("Or jump to an eventful hour", options)

    days = sorted(part["hour_ts"].dt.date.unique())
    c1, c2, c3 = st.columns(3)
    day = c1.selectbox("Day", days)
    hour = c2.slider("Forecast made at the end of hour", 0, 23, 18)
    budget = c3.slider("Alert budget (zones)", 1, 20, 15)

    if choice == options[0]:
        ts = pd.Timestamp(day) + pd.Timedelta(hours=hour)
    else:
        ts = events.index[options.index(choice) - 1]

    snap = part[part["hour_ts"] == ts].copy()
    if snap.empty:
        st.warning("No forecast for this hour. Pick another hour or day.")
    else:
        top = snap.nlargest(budget, "score")
        target = ts + pd.Timedelta(hours=LEAD_HOURS)
        st.write(
            f"Forecast made at {ts:%Y-%m-%d %H:00} for {target:%H:00}. "
            f"Of the top {budget} zones, **{int(top['actual'].sum())}** turned out high-risk "
            f"(**{int(snap['actual'].sum())}** zones were high-risk in total)."
        )
        fig = px.choropleth_map(
            snap,
            geojson=geo,
            locations="zone_id",
            color="score",
            color_continuous_scale="YlOrRd",
            range_color=(0, float(part["score"].quantile(0.999))),
            map_style="carto-positron",
            zoom=10,
            center={"lat": 40.70, "lon": -73.95},
            opacity=0.75,
            hover_name="zone",
            hover_data={"borough": True, "score": ":.3f", "zone_id": False},
        )
        fig.update_traces(marker_line_width=0.3)
        fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0}, height=600)
        st.plotly_chart(fig, width="stretch")

        table = top[["zone", "borough", "score", "risk_now", "actual"]].copy()
        table["risk_now"] = table["risk_now"].map(YES_NO)
        table["actual"] = table["actual"].map(YES_NO)
        table = table.rename(
            columns={
                "score": "predicted risk",
                "risk_now": "risky now",
                "actual": "actually high-risk 2h later",
            }
        )
        st.dataframe(table, width="stretch", hide_index=True)

with tab_zone:
    names = pred[["zone_id", "zone", "borough"]].drop_duplicates().sort_values("zone")
    labels = {r.zone_id: f"{r.zone} ({r.borough})" for r in names.itertuples()}
    zone_id = st.selectbox("Zone", list(labels), format_func=labels.get)
    zdf = pred[pred["zone_id"] == zone_id].sort_values("hour_ts")
    starts = sorted(zdf["hour_ts"].dt.date.unique())[::7]
    start = st.selectbox("Week starting", starts)
    begin = pd.Timestamp(start)
    win = zdf[(zdf["hour_ts"] >= begin) & (zdf["hour_ts"] < begin + pd.Timedelta(days=7))]
    fig = px.line(
        win,
        x="target_ts",
        y="score",
        labels={"target_ts": "hour being forecast", "score": "predicted risk"},
    )
    hits = win[win["actual"] == 1]
    fig.add_scatter(
        x=hits["target_ts"],
        y=hits["score"],
        mode="markers",
        marker={"color": "red", "size": 10},
        name="actually high-risk",
    )
    st.plotly_chart(fig, width="stretch")

with tab_model:
    st.subheader("Same number of alerts, different methods")
    st.caption(
        "Persistence = flag zones that are risky right now. At equal total alerts "
        "(15 per hour at most), the model is slightly more precise and finds more risky hours."
    )
    st.dataframe(load_table("matched_volume.csv"), width="stretch", hide_index=True)

    curve = load_table("alert_curve.csv")
    model_curve = curve[curve["model"] == "lightgbm"]
    fig = px.line(
        model_curve,
        x="alerts_per_hour",
        y="recall",
        color="split",
        markers=True,
        labels={"alerts_per_hour": "alerts per hour", "recall": "share of risky zone-hours caught"},
    )
    persist = curve[curve["model"] == "persistence"]
    fig.add_scatter(
        x=persist["alerts_per_hour"],
        y=persist["recall"],
        mode="markers",
        marker={"symbol": "x", "size": 12, "color": "black"},
        name="persistence",
    )
    st.plotly_chart(fig, width="stretch")

with tab_method:
    st.markdown(
        """
**Risk label (ADR 0002).** A zone-hour is high-risk when it has at least 20 requests and at
least 20 valid waits, demand is 1.5 standard deviations above its same-hour-of-week average
of the previous 8 weeks, and the 90th percentile wait is 1.3 times its own baseline.
About 1.7% of eligible zone-hours qualify.

**Forecast task.** At the end of hour t, using only data up to t, predict whether the zone
will be high-risk at hour t+2. Time-based split: train to May 2024, validation June,
test July to August 30, with the last 2 hours of each period purged.

**Data quality (ADR 0001).** About 1% of trips have pickup before request. They count as
demand but are excluded from wait statistics, as are waits over one hour. All 10 monthly
files are validated, and 18 dbt tests pass, including leakage checks.

**Honest limits.**
- The label is an operational definition, not ground truth, so the model partly re-learns the rule.
- Gain over the persistence baseline is modest but consistent (about 1 to 2 precision points
  at equal volume); the test period has about 4,100 positives, so small differences are uncertain.
- Most hours show few or no hits among the top zones. Risk is rare (about 1% of zone-hours).
- Only completed trips are in the data. Unfulfilled requests are invisible, so true demand is understated.
- No weather or event data. Test period is two summer months in one city.
"""
    )
