import html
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
    "test": "Jul to Aug 2024 (test, never trained on)",
    "validation": "Jun 2024 (validation)",
}
MOMENTS = ["Busy hour", "Citywide surge", "Pick my own"]
TRANSPARENT = [[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]]

THEMES = {
    "dark": {
        "bg": "#0F1419",
        "card": "#171E26",
        "card2": "#1A2330",
        "text": "#E8EDF2",
        "soft": "#CBD5E1",
        "muted": "#94A3B8",
        "border": "#222C37",
        "border2": "#243140",
        "row": "#1E2833",
        "hover": "#1B2530",
        "accent": "#38BDF8",
        "accent2": "#A78BFA",
        "on-accent": "#0F1419",
        "ring": "#38BDF8",
        "good": "#34D399",
        "good-bg": "rgba(52,211,153,0.15)",
        "warn": "#FBBF24",
        "warn-bg": "rgba(251,191,36,0.15)",
        "bad": "#FB7185",
        "bad-bg": "rgba(244,63,94,0.12)",
        "calm-bg": "rgba(148,163,184,0.15)",
        "foot": "#64748B",
    },
    "light": {
        "bg": "#F4F7FB",
        "card": "#FFFFFF",
        "card2": "#F8FAFC",
        "text": "#0F172A",
        "soft": "#334155",
        "muted": "#64748B",
        "border": "#E2E8F0",
        "border2": "#E2E8F0",
        "row": "#EEF2F7",
        "hover": "#F1F5F9",
        "accent": "#0284C7",
        "accent2": "#7C3AED",
        "on-accent": "#FFFFFF",
        "ring": "#0369A1",
        "good": "#047857",
        "good-bg": "rgba(5,150,105,0.12)",
        "warn": "#B45309",
        "warn-bg": "rgba(217,119,6,0.14)",
        "bad": "#BE123C",
        "bad-bg": "rgba(225,29,72,0.10)",
        "calm-bg": "rgba(100,116,139,0.14)",
        "foot": "#94A3B8",
    },
}
PLOT = {
    "dark": {
        "template": "plotly_dark",
        "map": "carto-darkmatter",
        "line": "#0F1419",
        "font": "#E8EDF2",
        "scale": [
            [0.0, "#1C2733"],
            [0.25, "#1E4A7A"],
            [0.55, "#38BDF8"],
            [0.8, "#FBBF24"],
            [1.0, "#F43F5E"],
        ],
    },
    "light": {
        "template": "plotly_white",
        "map": "carto-positron",
        "line": "#FFFFFF",
        "font": "#0F172A",
        "scale": [
            [0.0, "#EEF2F7"],
            [0.25, "#BAE6FD"],
            [0.55, "#38BDF8"],
            [0.8, "#F59E0B"],
            [1.0, "#E11D48"],
        ],
    },
}

st.set_page_config(
    page_title="RideRisk NYC", page_icon="\U0001F695",
    layout="wide",
    initial_sidebar_state="collapsed",
)

theme_name = "light" if st.session_state.get("light_mode", False) else "dark"
T = THEMES[theme_name]
P = PLOT[theme_name]

BASE_CSS = """
.stApp {background: var(--bg);}
.block-container {padding-top: 1.2rem; max-width: 1280px;}
#MainMenu, footer, header {visibility: hidden;}
.brand {font-size: 1.9rem; font-weight: 800; letter-spacing: -0.02em; color: var(--text);}
.brand span {color: var(--accent);}
.tagline {color: var(--muted); font-size: 1.02rem; margin: 2px 0 6px 0;}
.q {font-weight: 700; color: var(--text); margin-bottom: 6px; font-size: 0.95rem;}
.q span {display: inline-block; width: 22px; height: 22px; line-height: 22px; text-align: center;
  border-radius: 50%; background: var(--accent); color: var(--on-accent); font-size: 0.78rem; margin-right: 8px;}
.when {font-size: 1.05rem; color: var(--soft); margin: 6px 0 12px 0;}
.when b {color: var(--accent);}
.section {font-size: 1.05rem; font-weight: 700; color: var(--text); margin: 18px 0 10px 0;}
.stats {display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px;}
.stat {background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px 18px;}
.stat-label {font-size: 0.74rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em;}
.stat-value {font-size: 1.5rem; font-weight: 700; color: var(--text); margin-top: 2px;}
.stat-note {font-size: 0.78rem; color: var(--muted); margin-top: 2px;}
.cards {display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px;}
.card {background: linear-gradient(160deg, var(--card2), var(--card)); border: 1px solid var(--border2);
  border-radius: 16px; padding: 16px 18px; position: relative;}
.card .rank {position: absolute; top: 14px; right: 16px; font-weight: 800; color: var(--accent2); font-size: 1.1rem;}
.card .zone {font-size: 1.15rem; font-weight: 700; padding-right: 36px; color: var(--text);}
.card .sub {color: var(--muted); font-size: 0.85rem; margin-bottom: 8px;}
.card .risk {font-size: 2rem; font-weight: 800; color: var(--accent);}
.card .risk small {font-size: 0.8rem; color: var(--muted); font-weight: 500;}
.bar {height: 6px; background: var(--border2); border-radius: 99px; margin: 8px 0 12px 0; overflow: hidden;}
.bar > div {height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent2)); border-radius: 99px;}
.badge {display: inline-block; font-size: 0.74rem; padding: 3px 9px; border-radius: 99px;
  margin-right: 6px; font-weight: 600;}
.badge.warn {background: var(--warn-bg); color: var(--warn);}
.badge.calm {background: var(--calm-bg); color: var(--muted);}
.badge.hit {background: var(--good-bg); color: var(--good);}
.badge.miss {background: var(--bad-bg); color: var(--bad);}
.tablewrap {max-height: 560px; overflow-y: auto; border: 1px solid var(--border); border-radius: 14px;
  background: var(--card);}
table.rank {width: 100%; border-collapse: collapse; font-size: 0.88rem; color: var(--text);}
table.rank th {text-align: left; color: var(--muted); font-weight: 600; padding: 10px 12px;
  border-bottom: 1px solid var(--border2); position: sticky; top: 0; background: var(--card);}
table.rank td {padding: 9px 12px; border-bottom: 1px solid var(--row); vertical-align: middle;}
table.rank tr:hover td {background: var(--hover);}
.muted {color: var(--muted); font-size: 0.78rem;}
.minibar {height: 5px; width: 90px; background: var(--border2); border-radius: 99px; margin-bottom: 4px; overflow: hidden;}
.minibar > div {height: 100%; background: var(--accent); border-radius: 99px;}
.legend {color: var(--muted); font-size: 0.82rem; margin-top: 6px;}
.dot {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin: 0 5px 0 12px;}
.ring {display: inline-block; width: 12px; height: 12px; border-radius: 3px; border: 2px solid var(--ring);
  margin: 0 5px 0 0; vertical-align: -2px;}
.notes {display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px;}
.note {background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px;
  color: var(--soft); font-size: 0.92rem; line-height: 1.5;}
.note h4 {margin: 0 0 8px 0; color: var(--accent); font-size: 1rem;}
.note ul {padding-left: 18px; margin: 0;}
.about h4 {margin: 16px 0 6px 0; color: var(--accent); font-size: 1.02rem;}
.about p, .about li {color: var(--soft); line-height: 1.55; font-size: 0.95rem;}
.about ul, .about ol {padding-left: 20px; margin: 0;}
.foot {color: var(--foot); font-size: 0.82rem; margin-top: 24px; border-top: 1px solid var(--border); padding-top: 12px;}
.foot a {color: var(--accent);}
.stButton > button {border-radius: 999px; border: 1px solid var(--accent); background: transparent;
  color: var(--accent); font-weight: 600;}
.stButton > button:hover {background: var(--accent); color: var(--on-accent); border-color: var(--accent);}
.stButton > button p {color: inherit !important;}
"""

LIGHT_FIXES = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {
  background: var(--bg) !important; color: var(--text) !important;}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {color: var(--text);}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {color: var(--muted) !important;}
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label {color: var(--text) !important;}
[data-testid="stRadio"] label p, [data-testid="stToggle"] label p {color: var(--text) !important;}
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"],
[data-testid="stTickBarMin"], [data-testid="stTickBarMax"] {color: var(--text) !important;}
[data-baseweb="select"] > div {background: var(--card) !important; border-color: var(--border) !important;}
[data-baseweb="select"] * {color: var(--text) !important;}
[data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"] {background: var(--card) !important;}
[data-baseweb="menu"] li, ul[role="listbox"] li {color: var(--text) !important;}
button[data-baseweb="tab"] p {color: var(--muted) !important;}
button[data-baseweb="tab"][aria-selected="true"] p {color: var(--accent) !important;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color: var(--border) !important; background: var(--card);}
[data-testid="stExpander"] details {background: var(--card) !important; border-color: var(--border) !important;}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * {color: var(--text) !important;}
div[role="dialog"] {background: var(--card) !important;}
div[role="dialog"] h2, div[role="dialog"] h3 {color: var(--text) !important;}
div[role="dialog"] button svg {color: var(--text) !important;}
"""

root_vars = ":root {" + "".join(f"--{k}: {v};" for k, v in T.items()) + "}"
extra_css = LIGHT_FIXES if theme_name == "light" else ""
st.markdown(f"<style>{root_vars}{BASE_CSS}{extra_css}</style>", unsafe_allow_html=True)

ABOUT_HTML = (
    '<div class="about">'
    "<h4>What is RideRisk NYC?</h4>"
    "<p>Ride apps like Uber and Lyft work best when drivers are in the right places. Sometimes a "
    "neighbourhood suddenly gets busy and riders wait much longer than usual. RideRisk studies about "
    "200 million past trips in New York City, learns the warning signs, and predicts which taxi zones "
    "are at risk of high demand and long waits <b>2 hours from now</b>.</p>"
    "<h4>Words used on this site</h4>"
    "<ul>"
    "<li><b>Stressed zone</b>: far more ride requests than usual <i>and</i> riders waiting much "
    "longer than usual, compared with the same zone at the same time of the week.</li>"
    "<li><b>Predicted risk</b>: the model's chance (in percent) that a zone will be stressed 2 hours later.</li>"
    "<li><b>Zones your team can handle</b>: how many zones you can act on in one hour.</li>"
    "</ul>"
    "<h4>How to use it</h4>"
    "<ol>"
    "<li>Pick the months. The test months were never used for training.</li>"
    "<li>Pick a moment. Start with <b>Busy hour</b>, or choose your own day and hour.</li>"
    "<li>Set how many zones your team can handle.</li>"
    "<li>Read <b>Top picks</b> first: these are the zones to check first. On the map, a coloured "
    "outline marks zones we would alert on and a red dot marks zones that really became stressed. "
    "The list shows the same zones with their risk.</li>"
    "<li>Use the other tabs to see one zone over time, how good the forecast is, and its limits.</li>"
    "</ol>"
    "<h4>Good to know</h4>"
    "<ul>"
    "<li>This is a <b>replay</b> on past data (Nov 2023 to Aug 2024), not live traffic.</li>"
    "<li>The forecast is useful but modest: with 15 alerts per hour it finds about 1 in 5 stressed "
    "zone-hours. Stress is rare, so most hours catch only a few zones.</li>"
    "<li>Only completed trips are in the data, and there is no weather or event information.</li>"
    "</ul>"
    "</div>"
)


ABOUT_CSS = """
<style>
div[role="dialog"],
div[role="dialog"] > div {
    background: var(--bg) !important;
}
div[role="dialog"] h2,
div[role="dialog"] button {
    color: var(--text) !important;
}
.about {
    background: var(--bg);
    color: var(--soft);
}
</style>
"""


@st.dialog("About RideRisk NYC", width="large")
def about_dialog() -> None:
    st.markdown(ABOUT_CSS + ABOUT_HTML, unsafe_allow_html=True)


@st.cache_data
def load_predictions() -> pd.DataFrame:
    df = pd.read_parquet(ASSETS / "predictions.parquet")
    zones = pd.read_csv(ASSETS / "zones.csv")
    df = df.merge(zones, on="zone_id", how="left")
    df["period"] = df["period"].astype(str)
    df["target_ts"] = df["hour_ts"] + pd.Timedelta(hours=LEAD_HOURS)
    return df


def centroid(geometry: dict) -> tuple[float, float]:
    polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    outer = max((poly[0] for poly in polys), key=len)
    lon = sum(pt[0] for pt in outer) / len(outer)
    lat = sum(pt[1] for pt in outer) / len(outer)
    return lon, lat


@st.cache_data
def load_geo() -> tuple[dict, dict]:
    geo = json.loads((ASSETS / "zones.geojson").read_text(encoding="utf-8"))
    centers = {int(f["id"]): centroid(f["geometry"]) for f in geo["features"]}
    return geo, centers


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


def pick_events(part: pd.DataFrame, citywide: bool) -> pd.Series:
    counts = part.groupby("hour_ts")["actual"].sum()
    if not citywide:
        moderate = counts[(counts >= 5) & (counts <= 60)]
        if len(moderate) > 0:
            counts = moderate
    return counts.sort_values(ascending=False).head(20)


def q_label(num: str, text: str) -> None:
    st.markdown(f'<div class="q"><span>{num}</span>{text}</div>', unsafe_allow_html=True)


def stat(label: str, value: str, note: str = "") -> str:
    return (
        f'<div class="stat"><div class="stat-label">{label}</div>'
        f'<div class="stat-value">{value}</div><div class="stat-note">{note}</div></div>'
    )


def stats_row(*items: str) -> str:
    return '<div class="stats">' + "".join(items) + "</div>"


def badge(text: str, kind: str) -> str:
    return f'<span class="badge {kind}">{text}</span>'


def card(rank: int, r, cap: float) -> str:
    width = min(100.0, 100.0 * float(r.score) / cap)
    now = badge("Already stressed", "warn") if r.risk_now == 1 else badge("Not stressed yet", "calm")
    out = badge("Became stressed", "hit") if r.actual == 1 else badge("Stayed normal", "miss")
    return (
        '<div class="card">'
        f'<div class="rank">#{rank}</div>'
        f'<div class="zone">{html.escape(r.zone)}</div>'
        f'<div class="sub">{html.escape(r.borough)}</div>'
        f'<div class="risk">{float(r.score):.1%} <small>predicted risk</small></div>'
        f'<div class="bar"><div style="width:{width:.0f}%"></div></div>'
        f"{now}{out}"
        "</div>"
    )


def ranked_table(top: pd.DataFrame, cap: float) -> str:
    rows = []
    for i, r in enumerate(top.itertuples(), start=1):
        width = min(100.0, 100.0 * float(r.score) / cap)
        now = "yes" if r.risk_now == 1 else "no"
        out = badge("yes", "hit") if r.actual == 1 else badge("no", "miss")
        rows.append(
            f"<tr><td>{i}</td>"
            f'<td>{html.escape(r.zone)}<div class="muted">{html.escape(r.borough)}</div></td>'
            f'<td><div class="minibar"><div style="width:{width:.0f}%"></div></div>{float(r.score):.1%}</td>'
            f"<td>{now}</td><td>{out}</td></tr>"
        )
    head = (
        "<tr><th>#</th><th>Zone</th><th>Predicted risk</th>"
        "<th>Stressed now</th><th>Stressed 2h later</th></tr>"
    )
    return '<div class="tablewrap"><table class="rank">' + head + "".join(rows) + "</table></div>"


def fmt(value) -> str:
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def plain_table(df: pd.DataFrame) -> str:
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(fmt(v))}</td>" for v in row) + "</tr>"
        for row in df.itertuples(index=False)
    )
    return f'<div class="tablewrap"><table class="rank"><tr>{head}</tr>{body}</table></div>'


def style_fig(fig, height: int | None = None):
    fig.update_layout(
        template=P["template"],
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 0, "r": 0, "t": 10, "b": 0},
        font={"color": P["font"]},
    )
    if height:
        fig.update_layout(height=height)
    return fig


pred = load_predictions()
geo, centers = load_geo()

bar_left, bar_theme, bar_about = st.columns([7, 1.7, 1.1], vertical_alignment="center")
with bar_left:
    st.markdown(
        '<div class="brand">Ride<span>Risk</span> NYC</div>'
        '<div class="tagline">Know which zones are at risk of high demand and long waits, '
        "2 hours ahead.</div>",
        unsafe_allow_html=True,
    )
with bar_theme:
    st.toggle("Appearance", key="light_mode", help="Off = dark, on = light")
with bar_about:
    if st.button("About", key="about_btn", width="stretch"):
        about_dialog()

with st.container(border=True):
    qa, qb, qc = st.columns([1.1, 2.3, 1.2], gap="large")
    with qa:
        q_label("1", "Which months?")
        period = st.radio(
            "Period", list(PERIODS), format_func=PERIODS.get, label_visibility="collapsed"
        )
    part = pred[pred["period"] == period]
    with qb:
        q_label("2", "Which moment should we look at?")
        mode = st.radio("Moment", MOMENTS, horizontal=True, label_visibility="collapsed")
        if mode == "Pick my own":
            d1, d2 = st.columns(2)
            days = sorted(part["hour_ts"].dt.date.unique())
            day = d1.selectbox("Day", days, format_func=lambda d: f"{d:%a %d %b %Y}")
            hour = d2.slider("Forecast made at", 0, 23, 18, format="%d:00")
            ts = pd.Timestamp(day) + pd.Timedelta(hours=hour)
        else:
            events = pick_events(part, mode == "Citywide surge")
            labels = {
                f"{t:%a %d %b, %H:00}  -  {int(n)} zones stressed": t for t, n in events.items()
            }
            ts = labels[st.selectbox("Event", list(labels), label_visibility="collapsed")]
        st.caption("Events are picked by what really happened, not by the model's guesses.")
    with qc:
        q_label("3", "How many zones can your team handle?")
        budget = st.slider("Zones", 1, 20, 15, label_visibility="collapsed")
        st.caption("The forecast ranks all 263 zones; you can only act on this many.")

typ_caught, typ_total = typical_hits(pred, period, budget)

tab_forecast, tab_zone, tab_model, tab_method = st.tabs(
    ["Forecast", "Zone history", "How good is it?", "How it works and limits"]
)

with tab_forecast:
    snap = part[part["hour_ts"] == ts].copy()
    if snap.empty:
        st.warning("No forecast for this hour. Pick another moment above.")
    else:
        top = snap.nlargest(budget, "score")
        stressed = snap[snap["actual"] == 1]
        target = ts + pd.Timedelta(hours=LEAD_HOURS)
        cap = max(float(top["score"].max()), 1e-9)

        st.markdown(
            f'<div class="when">Forecast made at <b>{ts:%a %d %b, %H:00}</b> '
            f"for <b>{target:%H:00}</b></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            stats_row(
                stat("Zones to act on", str(budget), "your team's capacity"),
                stat(
                    "Stressed zones caught",
                    f"{int(top['actual'].sum())} of {len(stressed)}",
                    "zones that really got stressed 2h later",
                ),
                stat(
                    "A typical hour",
                    f"{typ_caught:.1f} of {typ_total:.1f}",
                    "average over this whole period",
                ),
                stat(
                    "Highest risk",
                    html.escape(top.iloc[0]["zone"]),
                    f"{float(top.iloc[0]['score']):.1%} predicted risk",
                ),
            ),
            unsafe_allow_html=True,
        )

        st.markdown('<div class="section">Top picks: check these first</div>', unsafe_allow_html=True)
        picks = list(top.head(3).itertuples())
        st.markdown(
            '<div class="cards">'
            + "".join(card(i, r, cap) for i, r in enumerate(picks, start=1))
            + "</div>",
            unsafe_allow_html=True,
        )

        left, right = st.columns([3, 2], gap="large")
        with left:
            st.markdown('<div class="section">Map</div>', unsafe_allow_html=True)
            fig = px.choropleth_map(
                snap,
                geojson=geo,
                locations="zone_id",
                color="score",
                color_continuous_scale=P["scale"],
                range_color=(0, float(part["score"].quantile(0.999))),
                map_style=P["map"],
                zoom=9.6,
                center={"lat": 40.71, "lon": -73.95},
                opacity=0.8,
                hover_name="zone",
                hover_data={"borough": True, "score": ":.1%", "zone_id": False},
            )
            fig.update_traces(marker_line_width=0.3, marker_line_color=P["line"])
            fig.add_trace(
                go.Choroplethmap(
                    geojson=geo,
                    locations=top["zone_id"].tolist(),
                    z=[1] * len(top),
                    colorscale=TRANSPARENT,
                    showscale=False,
                    marker={"line": {"width": 2.5, "color": T["ring"]}},
                    hoverinfo="skip",
                )
            )
            if len(stressed) > 0:
                pts = [centers[int(z)] for z in stressed["zone_id"]]
                fig.add_trace(
                    go.Scattermap(
                        lon=[p[0] for p in pts],
                        lat=[p[1] for p in pts],
                        mode="markers",
                        marker={"size": 9, "color": "#F43F5E", "opacity": 0.95},
                        hovertext=stressed["zone"].tolist(),
                        hoverinfo="text",
                    )
                )
            fig.update_coloraxes(colorbar_title="Risk", colorbar_tickformat=".0%")
            style_fig(fig, 560)
            fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
            st.plotly_chart(fig, width="stretch")
            st.markdown(
                '<div class="legend"><span class="ring"></span>Zones we would alert on'
                '<span class="dot" style="background:#F43F5E"></span>Zones that really became '
                "stressed 2 hours later</div>",
                unsafe_allow_html=True,
            )
        with right:
            st.markdown('<div class="section">Your alert list</div>', unsafe_allow_html=True)
            st.markdown(ranked_table(top, cap), unsafe_allow_html=True)
            st.markdown(
                '<div class="legend">Stress is rare (about 1 in 100 zone-hours), '
                "so most hours catch only a few zones.</div>",
                unsafe_allow_html=True,
            )

with tab_zone:
    st.markdown('<div class="section">How risky is one zone over time?</div>', unsafe_allow_html=True)
    names = pred[["zone_id", "zone", "borough"]].drop_duplicates().sort_values("zone")
    zone_labels = {r.zone_id: f"{r.zone} ({r.borough})" for r in names.itertuples()}
    zone_ids = list(zone_labels)
    busiest = int(pred.groupby("zone_id")["actual"].sum().idxmax())
    zone_id = st.selectbox(
        "Zone", zone_ids, index=zone_ids.index(busiest), format_func=zone_labels.get
    )
    zdf = pred[pred["zone_id"] == zone_id].sort_values("hour_ts")
    st.markdown(
        stats_row(
            stat("Stressed hours", str(int(zdf["actual"].sum())), "Jun to Aug 2024"),
            stat("Share of hours stressed", f"{zdf['actual'].mean():.1%}", "Jun to Aug 2024"),
        ),
        unsafe_allow_html=True,
    )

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
    fig.update_traces(line={"color": T["accent"], "width": 2})
    hits = win[win["actual"] == 1]
    fig.add_scatter(
        x=hits["target_ts"],
        y=hits["score"],
        mode="markers",
        marker={"color": "#F43F5E", "size": 11},
        name="Really became stressed",
    )
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_fig(fig), width="stretch")
    st.markdown(
        '<div class="legend">Red dots are hours that really became stressed. '
        "Ideally the line is high there.</div>",
        unsafe_allow_html=True,
    )

with tab_model:
    st.markdown('<div class="section">Is the forecast any good?</div>', unsafe_allow_html=True)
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
    d_prec = (model1["precision"] - simple["precision"]) * 100
    d_rec = (model1["recall"] - simple["recall"]) * 100
    st.markdown(
        stats_row(
            stat(
                "Alerts that were right",
                f"{model1['precision']:.1%}",
                f"{d_prec:+.1f} pts vs simple rule, at {simple['alerts_per_hour']:.1f} alerts per hour",
            ),
            stat(
                "Stressed zone-hours found",
                f"{model1['recall']:.1%}",
                f"{d_rec:+.1f} pts vs simple rule, same alerts",
            ),
            stat(
                "Found with 15 alerts per hour",
                f"{at15['recall']:.0%}",
                "the simple rule cannot reach this",
            ),
        ),
        unsafe_allow_html=True,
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
        marker={"symbol": "x", "size": 12, "color": "#F59E0B"},
        name="Simple rule",
    )
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(style_fig(fig), width="stretch")
    st.markdown(
        '<div class="legend">More alerts find more stressed zones. The simple rule only works '
        "at the one volume it produces on its own (orange cross).</div>",
        unsafe_allow_html=True,
    )
    with st.expander("Full comparison table"):
        st.markdown(plain_table(mv), unsafe_allow_html=True)

with tab_method:
    st.markdown('<div class="section">How it works and where it falls short</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="notes">'
        '<div class="note"><h4>What we predict</h4>'
        "A zone-hour is <b>stressed</b> when demand is well above normal <b>and</b> riders wait much "
        "longer than normal, compared with the same zone and hour of the week over the previous 8 "
        "weeks. About 1.7% of eligible zone-hours qualify. At the end of each hour, the model "
        "forecasts which zones will be stressed 2 hours later.</div>"
        '<div class="note"><h4>How we checked it</h4>'
        "Trained on data up to May 2024, tuned on June, tested on July and August. The last 2 hours "
        "of each period are removed so nothing leaks across periods. About 1% of trips have pickup "
        "before request; they count as demand but are excluded from wait statistics. 18 automated "
        "data tests pass, including checks that no feature looks ahead.</div>"
        '<div class="note"><h4>Be careful with</h4><ul>'
        "<li>The stress label is our own definition, not ground truth.</li>"
        "<li>The gain over the simple rule is modest but consistent; the test period has only about "
        "4,100 stressed zone-hours, so small differences are uncertain.</li>"
        "<li>Most hours catch only a few stressed zones.</li>"
        "<li>Unfulfilled requests are missing from the data.</li>"
        "<li>No weather or event data, one city, two summer test months.</li></ul></div>"
        "</div>",
        unsafe_allow_html=True,
    )

st.markdown(
    f'<div class="foot">Built by Shrey from about 200 million NYC TLC trips (Nov 2023 to Aug 2024). '
    f'Code, tests and design decisions on <a href="{REPO_URL}">GitHub</a>.</div>',
    unsafe_allow_html=True,
)



# The About popup is drawn outside the page, so it keeps Streamlit's base (dark) colours.
# Give it the same background and text colour as the active theme (works for dark and light).
st.markdown(
    """
    <style>
    div[data-testid="stDialog"] div[role="dialog"] {
        background: var(--bg) !important;
    }
    div[data-testid="stDialog"] div[role="dialog"] h1,
    div[data-testid="stDialog"] div[role="dialog"] h2,
    div[data-testid="stDialog"] div[role="dialog"] button {
        color: var(--text) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
