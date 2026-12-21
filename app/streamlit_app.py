import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ASSETS = Path(__file__).parent / "assets"
LEAD_HOURS = 2
REPO_URL = "https://github.com/Shrey1418/ride-demand-risk"
PERIODS = {
    "test": "Test: Jul to Aug 2024 (never used for training)",
    "validation": "Validation: Jun 2024",
}
TRANSPARENT = [[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]]

st.set_page_config(
    page_title="Ride demand risk",
    page_icon="??",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
.block-container {padding-top: 2rem; max-width: 1300px;}
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
.hero h1 {font-size: 2.1rem; margin-bottom: 0.2rem;}
.hero p {color: #475467; font-size: 1.05rem; max-width: 56rem;}
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
    padding: 14px 18px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, 0.06);
}
div[data-testid="stMetricLabel"] p {font-size: 0.85rem; color: #667085;}
</style>
""",
    unsafe_allow_html=True,
)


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


@st.cache_data
def typical_hits(_df: pd.DataFrame, period: str, budget: int) -> tuple[float, float]:
    part = _df[_df["period"] == period]
    rank = part.groupby("hour_ts")["score"].rank(method="first", ascending=False)
    caught = part.loc[rank <= budget].groupby("hour_ts")["actual"].sum()
    total = part.groupby("hour_ts")["actual"].sum()
    return float(caught.mean()), float(total.mean())


pred = load_predictions()
geo = load_geojson()

st.markdown(
    """
<div class="hero">
  <h1>?? Where will riders wait too long in 2 hours?</h1>
  <p>A risk forecast for every NYC taxi zone, built from about 200 million Uber and Lyft
  trips. Pick a moment, see which zones need drivers first, and check what really happened.</p>
</div>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Controls")
    period = st.radio("Data period", list(PERIODS), format_func=PERIODS.get)
    part = pred[pred["period"] == period]
    budget = st.slider(
        "Zones your team can act on each hour",
        1,
        20,
        15,
        help="The forecast ranks all 263 zones. Your team can only act on this many.",
    )
    mode = st.radio(
        "Which moment?",
        ["A busy stress hour", "I will choose"],
        help="Busy hours are picked by what really happened, not by the model's guesses.",
    )
    if mode == "A busy stress hour":
        events = part.groupby("hour_ts")["actual"].sum().sort_values(ascending=False).head(20)
        event_map = {
            f"{t:%a %d %b, %H:00}: {int(n)} zones stressed": t for t, n in events.items()
        }
        ts = event_map[st.selectbox("Stress event", list(event_map))]
    else:
        days = sorted(part["hour_ts"].dt.date.unique())
        day = st.selectbox("Day", days, format_func=lambda d: f"{d:%a %d %b %Y}")
        hour = st.slider("Forecast made at", 0, 23, 18, format="%d:00")
        ts = pd.Timestamp(day) + pd.Timedelta(hours=hour)
    st.caption("The forecast looks 2 hours ahead using only data available at that time.")

typ_caught, typ_total = typical_hits(pred, period, budget)

tab_map, tab_zone, tab_model, tab_method = st.tabs(
    ["Where to look", "Zone history", "How good is it?", "How it works and limits"]
)

with tab_map:
    snap = part[part["hour_ts"] == ts].copy()
    if snap.empty:
        st.warning("No forecast for this hour. Pick another hour or day in the sidebar.")
    else:
        top = snap.nlargest(budget, "score")
        stressed = snap[snap["actual"] == 1]
        target = ts + pd.Timedelta(hours=LEAD_HOURS)
        st.markdown(
            f"#### Forecast made at **{ts:%a %d %b, %H:00}** for **{target:%H:00}**"
        )

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Zones to watch", budget)
        k2.metric(
            "Stressed zones caught",
            f"{int(top['actual'].sum())} of {len(stressed)}",
            help="Of the zones that really became stressed 2 hours later, how many were in our top list.",
        )
        k3.metric(
            "Typical hour: caught",
            f"{typ_caught:.1f} of {typ_total:.1f}",
            help="Average over every hour in this period, so you can judge this hour against normal.",
        )
        k4.metric("Top-ranked zone", top.iloc[0]["zone"])

        left, right = st.columns([3, 2], gap="large")
        with left:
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
                hover_data={"borough": True, "score": ":.1%", "zone_id": False},
            )
            if len(stressed) > 0:
                fig.add_trace(
                    go.Choroplethmap(
                        geojson=geo,
                        locations=stressed["zone_id"].tolist(),
                        z=[1] * len(stressed),
                        colorscale=TRANSPARENT,
                        showscale=False,
                        marker={"line": {"width": 4, "color": "#DC2626"}},
                        hoverinfo="skip",
                    )
                )
            fig.add_trace(
                go.Choroplethmap(
                    geojson=geo,
                    locations=top["zone_id"].tolist(),
                    z=[1] * len(top),
                    colorscale=TRANSPARENT,
                    showscale=False,
                    marker={"line": {"width": 2, "color": "#111827"}},
                    hoverinfo="skip",
                )
            )
            fig.update_coloraxes(colorbar_title="Predicted risk", colorbar_tickformat=".0%")
            fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0}, height=620)
            st.plotly_chart(fig, width="stretch")
            st.caption(
                "Dark outline = zones we would alert on. "
                "Red outline = zones that really became stressed 2 hours later."
            )
        with right:
            st.markdown("##### Zones to check first")
            max_pct = float(part["score"].quantile(0.999)) * 100
            table = pd.DataFrame(
                {
                    "#": range(1, len(top) + 1),
                    "Zone": top["zone"].tolist(),
                    "Borough": top["borough"].tolist(),
                    "Predicted risk (%)": (top["score"] * 100).tolist(),
                    "Stressed 2h later?": ["? yes" if a == 1 else "no" for a in top["actual"]],
                }
            )
            st.dataframe(
                table,
                hide_index=True,
                width="stretch",
                height=560,
                column_config={
                    "#": st.column_config.NumberColumn("#", width="small"),
                    "Predicted risk (%)": st.column_config.ProgressColumn(
                        "Predicted risk (%)", min_value=0.0, max_value=max_pct, format="%.1f"
                    ),
                },
            )
            st.caption(
                "Stress is rare (about 1 in 100 zone-hours), so most hours catch only a few."
            )

with tab_zone:
    st.markdown("### How risky is one zone over time?")
    names = pred[["zone_id", "zone", "borough"]].drop_duplicates().sort_values("zone")
    labels = {r.zone_id: f"{r.zone} ({r.borough})" for r in names.itertuples()}
    zone_ids = list(labels)
    busiest = int(pred.groupby("zone_id")["actual"].sum().idxmax())
    zone_id = st.selectbox(
        "Zone", zone_ids, index=zone_ids.index(busiest), format_func=labels.get
    )
    zdf = pred[pred["zone_id"] == zone_id].sort_values("hour_ts")

    z1, z2 = st.columns(2)
    z1.metric("Stressed hours (Jun to Aug 2024)", int(zdf["actual"].sum()))
    z2.metric("Share of hours stressed", f"{zdf['actual'].mean():.1%}")

    starts = sorted(zdf["hour_ts"].dt.date.unique())[::7]

    def week_hits(day) -> int:
        begin = pd.Timestamp(day)
        in_week = (zdf["hour_ts"] >= begin) & (zdf["hour_ts"] < begin + pd.Timedelta(days=7))
        return int(zdf.loc[in_week, "actual"].sum())

    best_week = max(range(len(starts)), key=lambda i: week_hits(starts[i]))
    start = st.selectbox(
        "Week starting", starts, index=best_week, format_func=lambda d: f"{d:%a %d %b %Y}"
    )
    begin = pd.Timestamp(start)
    win = zdf[(zdf["hour_ts"] >= begin) & (zdf["hour_ts"] < begin + pd.Timedelta(days=7))]
    fig = px.line(
        win,
        x="target_ts",
        y="score",
        labels={"target_ts": "Hour being forecast", "score": "Predicted risk"},
    )
    fig.update_traces(line={"color": "#D9480F", "width": 2})
    hits = win[win["actual"] == 1]
    fig.add_scatter(
        x=hits["target_ts"],
        y=hits["score"],
        mode="markers",
        marker={"color": "#DC2626", "size": 11, "line": {"width": 1, "color": "white"}},
        name="Really became stressed",
    )
    fig.update_yaxes(tickformat=".0%")
    fig.update_layout(template="plotly_white", margin={"l": 0, "r": 0, "t": 10, "b": 0})
    st.plotly_chart(fig, width="stretch")
    st.caption("Red dots are hours that really became stressed. Ideally the line is high there.")

with tab_model:
    st.markdown("### Is the forecast any good?")
    st.write(
        "We compare the model with a simple rule: flag zones that are stressed right now. "
        "Both are judged on July to August 2024, months the model never saw, "
        "using the same number of alerts."
    )
    mv = load_table("matched_volume.csv")
    ac = load_table("alert_curve.csv")
    test_mv = mv[mv["split"] == "test"]
    simple = test_mv[test_mv["model"] == "persistence"].iloc[0]
    model1 = test_mv[(test_mv["model"] == "lightgbm") & (test_mv["volume_x"] == 1)].iloc[0]
    at15 = ac[(ac["split"] == "test") & (ac["model"] == "lightgbm") & (ac["k"] == 15)].iloc[0]

    m1, m2, m3 = st.columns(3)
    m1.metric(
        f"Alerts that were right ({simple['alerts_per_hour']:.1f} alerts per hour)",
        f"{model1['precision']:.1%}",
        f"{(model1['precision'] - simple['precision']) * 100:+.1f} pts vs simple rule",
    )
    m2.metric(
        "Stressed zone-hours found (same alerts)",
        f"{model1['recall']:.1%}",
        f"{(model1['recall'] - simple['recall']) * 100:+.1f} pts vs simple rule",
    )
    m3.metric(
        "Found with 15 alerts per hour",
        f"{at15['recall']:.0%}",
        "the simple rule cannot reach this",
        delta_color="off",
    )

    curve = ac[ac["model"] == "lightgbm"]
    fig = px.line(
        curve,
        x="alerts_per_hour",
        y="recall",
        color="split",
        markers=True,
        labels={
            "alerts_per_hour": "Alerts per hour",
            "recall": "Share of stressed zone-hours found",
            "split": "Period",
        },
    )
    persist = ac[ac["model"] == "persistence"]
    fig.add_scatter(
        x=persist["alerts_per_hour"],
        y=persist["recall"],
        mode="markers",
        marker={"symbol": "x", "size": 12, "color": "black"},
        name="Simple rule",
    )
    fig.update_yaxes(tickformat=".0%")
    fig.update_layout(template="plotly_white", margin={"l": 0, "r": 0, "t": 10, "b": 0})
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "More alerts find more stressed zones. The simple rule only works at the one "
        "volume it produces on its own (black cross)."
    )
    with st.expander("Full comparison table"):
        st.dataframe(mv, width="stretch", hide_index=True)

with tab_method:
    st.markdown("### How it works and where it falls short")
    c1, c2, c3 = st.columns(3)
    with c1, st.container(border=True):
        st.markdown(
            """
**What we predict**

A zone-hour is *stressed* when demand is well above normal **and** riders wait
much longer than normal, compared with the same zone and hour of the week over
the previous 8 weeks. About 1.7% of eligible zone-hours qualify.

At the end of each hour, the model forecasts which zones will be stressed 2 hours later.
"""
        )
    with c2, st.container(border=True):
        st.markdown(
            """
**How we checked it**

Trained on data up to May 2024, tuned on June, tested on July and August, and the last
2 hours of each period are removed so nothing leaks across periods.
About 1% of trips have pickup before request. They count as demand but are excluded from
wait statistics. 18 automated data tests pass, including checks that no feature looks ahead.
"""
        )
    with c3, st.container(border=True):
        st.markdown(
            """
**Be careful with**

- The stress label is our own definition, not ground truth.
- The gain over the simple rule is modest but consistent; the test period has
  only about 4,100 stressed zone-hours, so small differences are uncertain.
- Most hours catch only a few stressed zones.
- Unfulfilled requests are missing from the data.
- No weather or event data, one city, two summer test months.
"""
        )

st.divider()
st.caption(f"Built by Shrey. Code, tests and design decisions on [GitHub]({REPO_URL}).")
