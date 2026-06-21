"""
Kyiv Air Raid Alert Analysis Dashboard
Data source: kyiv.digital/storage/air-alert/stats.html (no API key)
Theme: Light, clean, modern
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from pathlib import Path
import importlib

import database as _database
importlib.reload(_database)
from database import AlertDatabase, fetch_alerts, fetch_total_count
import models as _models
importlib.reload(_models)
from models import forecast_daily_alerts, TimeSeriesAnalyzer
from config import STREAMLIT_CONFIG, FORECAST_PERIODS
from data_collector import get_collector
from preprocessor import DataPreprocessor

# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="Kyiv Air Raid Alerts",
    page_icon="🔔",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================================
# LIGHT THEME CSS
# ============================================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Main background */
.stApp {
    background-color: #F0F4F8;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
[data-testid="stSidebar"] * {
    color: #2D3748;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    padding: 20px 24px;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
[data-testid="stMetricValue"] {
    font-size: 32px !important;
    font-weight: 700 !important;
    color: #1A202C !important;
}
[data-testid="stMetricLabel"] {
    font-size: 13px !important;
    font-weight: 500 !important;
    color: #718096 !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
[data-testid="stMetricDelta"] {
    font-size: 13px !important;
}

/* Alert banner */
.alert-banner-active {
    background: linear-gradient(135deg, #FFF5F5, #FED7D7);
    border: 2px solid #FC8181;
    border-radius: 12px;
    padding: 16px 24px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 12px;
}
.alert-banner-clear {
    background: linear-gradient(135deg, #F0FFF4, #C6F6D5);
    border: 2px solid #68D391;
    border-radius: 12px;
    padding: 16px 24px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 12px;
}
.alert-banner-text {
    font-size: 16px;
    font-weight: 600;
    color: #1A202C;
}
.alert-banner-sub {
    font-size: 13px;
    color: #4A5568;
    margin-top: 2px;
}

/* Section headers */
.section-title {
    font-size: 18px;
    font-weight: 600;
    color: #1A202C;
    margin: 28px 0 16px 0;
    padding-bottom: 8px;
    border-bottom: 2px solid #E2E8F0;
}

/* Card containers */
.card {
    background: #FFFFFF;
    border-radius: 12px;
    border: 1px solid #E2E8F0;
    padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}

/* Data table */
.stDataFrame {
    border-radius: 12px !important;
    border: 1px solid #E2E8F0 !important;
}

/* Buttons */
.stButton > button {
    background: #3B82F6;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 10px 20px;
    font-weight: 600;
    font-size: 14px;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: #2563EB;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(59,130,246,0.3);
}

/* No data */
.no-data-box {
    background: #FFFBEB;
    border: 1px solid #F6E05E;
    border-radius: 12px;
    padding: 24px;
    text-align: center;
    color: #744210;
}

/* Navigation */
[data-testid="stRadio"] label {
    font-size: 14px;
    font-weight: 500;
    color: #4A5568;
}

/* Divider */
hr {
    border: none;
    border-top: 1px solid #E2E8F0;
    margin: 16px 0;
}
</style>
""", unsafe_allow_html=True)

# ============================================================================
# PLOTLY LIGHT THEME CONFIG
# ============================================================================

CHART_THEME = "plotly_white"
PRIMARY_COLOR = "#3B82F6"
DANGER_COLOR = "#EF4444"
SUCCESS_COLOR = "#10B981"
WARNING_COLOR = "#F59E0B"
PURPLE_COLOR = "#8B5CF6"

CHART_LAYOUT = dict(
    template=CHART_THEME,
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    font=dict(family="Inter", color="#2D3748"),
    title_font=dict(size=16, color="#1A202C", family="Inter"),
    margin=dict(l=10, r=10, t=50, b=10),
    xaxis=dict(
        gridcolor="#F0F4F8",
        linecolor="#E2E8F0",
        tickfont=dict(size=11, color="#718096"),
        title_font=dict(size=12, color="#4A5568"),
    ),
    yaxis=dict(
        gridcolor="#F0F4F8",
        linecolor="#E2E8F0",
        tickfont=dict(size=11, color="#718096"),
        title_font=dict(size=12, color="#4A5568"),
    ),
)


def chart_layout(**overrides) -> dict:
    """Merge CHART_LAYOUT with overrides; axis dicts are deep-merged."""
    layout = {k: v for k, v in CHART_LAYOUT.items() if k not in ("xaxis", "yaxis")}
    xaxis = dict(CHART_LAYOUT["xaxis"])
    yaxis = dict(CHART_LAYOUT["yaxis"])

    xaxis_overrides = overrides.pop("xaxis", {})
    yaxis_overrides = overrides.pop("yaxis", {})
    if "xaxis_title" in overrides:
        xaxis["title"] = overrides.pop("xaxis_title")
    if "yaxis_title" in overrides:
        yaxis["title"] = overrides.pop("yaxis_title")

    xaxis.update(xaxis_overrides)
    yaxis.update(yaxis_overrides)
    layout["xaxis"] = xaxis
    layout["yaxis"] = yaxis
    layout.update(overrides)
    return layout


# ============================================================================
# CACHED RESOURCES
# ============================================================================

@st.cache_resource
def init_collector():
    return get_collector()

@st.cache_resource
def init_db():
    return init_collector().get_db()

@st.cache_data(ttl=600)
def load_all_data() -> pd.DataFrame:
    """Load all Kyiv alert data from database."""
    return fetch_alerts(days=0, region="Kyiv")

@st.cache_data(ttl=600)
def load_data_days(days: int) -> pd.DataFrame:
    """Load data for specific time window."""
    return fetch_alerts(days=days, region="Kyiv")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def enrich_df(df: pd.DataFrame) -> pd.DataFrame:
    """Add time-based columns for analysis."""
    if df.empty:
        return df
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.day_name()
    df["month"] = df["timestamp"].dt.to_period("M")
    df["year"] = df["timestamp"].dt.year
    df["week"] = df["timestamp"].dt.to_period("W")
    return df

def get_db_count() -> int:
    """Get total records in database."""
    try:
        return fetch_total_count()
    except Exception:
        return 0

def show_no_data():
    """Show a message when no data is available."""
    st.markdown("""
    <div class="no-data-box">
        <h3>📭 No Data in Database</h3>
        <p>Click <strong>"Fetch Data from kyiv.digital"</strong> in the sidebar to load real alert history.</p>
        <p style="font-size:13px;margin-top:8px;">Source: <a href="https://kyiv.digital/storage/air-alert/stats.html" target="_blank">kyiv.digital</a></p>
    </div>
    """, unsafe_allow_html=True)

# ============================================================================
# SIDEBAR
# ============================================================================

def render_sidebar():
    with st.sidebar:
        st.markdown("## 🔔 Kyiv Alerts")
        st.markdown("---")

        # Data fetch button
        st.markdown("### 📥 Data Source")
        st.markdown("**[kyiv.digital](https://kyiv.digital/storage/air-alert/stats.html)**")
        st.caption("Full history since Feb 24, 2022 · No API key needed")

        if st.button("🔄 Fetch Data from kyiv.digital", use_container_width=True):
            with st.spinner("Scraping kyiv.digital..."):
                collector = init_collector()
                count = collector.collect_all_history()
                if count > 0:
                    load_all_data.clear()
                    load_data_days.clear()
                    st.success(f"✅ Loaded {count:,} alerts")
                    st.rerun()
                else:
                    st.error("Failed to fetch data. Check internet connection.")

        # Show record count
        total = get_db_count()
        if total > 0:
            st.info(f"📊 Database: **{total:,}** alerts")

        st.markdown("---")

        # Navigation
        st.markdown("### 📍 Navigation")
        page = st.radio(
            "Navigate",
            ["🏠 Dashboard", "📈 Forecast", "📊 Analysis", "📋 Data"],
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.caption("Air Raid Alert Analysis · Kyiv · Since Feb 2022")

    return page

# ============================================================================
# CURRENT STATUS BANNER
# ============================================================================

def render_status_banner():
    """Show current alert status by checking the latest record in DB."""
    try:
        df = load_all_data()
        if df.empty:
            return

        # Get most recent record
        last_row = df.iloc[-1]
        last_ts = pd.to_datetime(last_row["timestamp"])
        last_all_clear = last_row.get("all_clear_time")

        # If last alert has no all_clear_time → potentially still active
        if pd.isna(last_all_clear) or last_all_clear == "" or last_all_clear is None:
            since_str = last_ts.strftime("%H:%M on %d %b %Y")
            st.markdown(f"""
            <div class="alert-banner-active">
                <span style="font-size:28px">🔴</span>
                <div>
                    <div class="alert-banner-text">AIR RAID ALERT — KYIV</div>
                    <div class="alert-banner-sub">Active since {since_str}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            # Last recorded alert is complete — all clear
            all_clear_dt = pd.to_datetime(last_all_clear)
            ago_h = int((datetime.now() - all_clear_dt).total_seconds() // 3600)
            ago_text = f"{ago_h}h ago" if ago_h > 0 else "recently"
            last_alert_str = last_ts.strftime("%H:%M, %d %b %Y")
            st.markdown(f"""
            <div class="alert-banner-clear">
                <span style="font-size:28px">✅</span>
                <div>
                    <div class="alert-banner-text">No Active Alert — Kyiv</div>
                    <div class="alert-banner-sub">Last alert: {last_alert_str} · All clear {ago_text}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        pass

# ============================================================================
# PAGE: DASHBOARD
# ============================================================================

def page_dashboard():
    st.markdown("# 🔔 Kyiv Air Raid Alerts — Live Dashboard")
    st.markdown("Historical data from [kyiv.digital](https://kyiv.digital/storage/air-alert/stats.html) · Since Feb 24, 2022")

    render_status_banner()

    df_all = load_all_data()
    if df_all.empty:
        show_no_data()
        return

    df_all = enrich_df(df_all)
    df_valid = df_all[df_all["duration_minutes"] > 0].copy()

    # ── KEY METRICS ──────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">Key Statistics — All Time</div>', unsafe_allow_html=True)

    total_alerts = len(df_all)
    avg_dur = df_valid["duration_minutes"].mean() if not df_valid.empty else 0
    max_dur = df_valid["duration_minutes"].max() if not df_valid.empty else 0
    total_hours = df_valid["duration_minutes"].sum() / 60 if not df_valid.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Alerts (since Feb 2022)", f"{total_alerts:,}")
    with col2:
        st.metric("Average Duration", f"{avg_dur:.0f} min")
    with col3:
        st.metric("Longest Alert", f"{max_dur:.0f} min")
    with col4:
        st.metric("Total Hours Under Threat", f"{total_hours:,.0f} h")

    st.markdown("")

    # ── TIME SERIES: DAILY ALERT COUNT ────────────────────────────────────
    st.markdown('<div class="section-title">📈 Daily Alert Frequency</div>', unsafe_allow_html=True)

    daily = df_all.groupby("date").size().reset_index(name="count")
    daily["date"] = pd.to_datetime(daily["date"])
    daily = daily.sort_values("date")

    # 30-day rolling average
    daily["ma30"] = daily["count"].rolling(30, min_periods=1).mean()

    fig_ts = go.Figure()
    fig_ts.add_trace(go.Bar(
        x=daily["date"],
        y=daily["count"],
        name="Daily Alerts",
        marker_color=PRIMARY_COLOR,
        marker_opacity=0.6,
        hovertemplate="%{x|%b %d, %Y}: %{y} alerts<extra></extra>",
    ))
    fig_ts.add_trace(go.Scatter(
        x=daily["date"],
        y=daily["ma30"],
        name="30-Day Average",
        line=dict(color=DANGER_COLOR, width=2.5),
        hovertemplate="%{x|%b %d}: avg %{y:.1f}<extra></extra>",
    ))
    fig_ts.update_layout(**chart_layout(
        height=350,
        xaxis_title="Date",
        yaxis_title="Alerts per Day",
        hovermode="x unified",
        legend=dict(orientation="h", y=1.1, x=0),
    ))
    st.plotly_chart(fig_ts, use_container_width=True)

    # ── HOURLY + DAY-OF-WEEK HEATMAP ────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown('<div class="section-title">⏰ Alerts by Hour of Day</div>', unsafe_allow_html=True)
        hourly = df_all.groupby("hour").size().reset_index(name="count")
        fig_h = go.Figure(go.Bar(
            x=hourly["hour"],
            y=hourly["count"],
            marker_color=[DANGER_COLOR if h in range(0, 6) else PRIMARY_COLOR for h in hourly["hour"]],
            hovertemplate="Hour %{x}:00 — %{y} alerts<extra></extra>",
        ))
        fig_h.update_layout(**chart_layout(
            height=300,
            xaxis=dict(tickmode="linear", dtick=3, title="Hour"),
            yaxis_title="Alerts",
            showlegend=False,
        ))
        st.plotly_chart(fig_h, use_container_width=True)

    with col_right:
        st.markdown('<div class="section-title">📅 Alerts by Day of Week</div>', unsafe_allow_html=True)
        dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        dow = df_all.groupby("day_of_week").size().reindex(dow_order, fill_value=0).reset_index()
        dow.columns = ["day", "count"]
        fig_dow = go.Figure(go.Bar(
            x=dow["day"],
            y=dow["count"],
            marker_color=PURPLE_COLOR,
            marker_opacity=0.75,
            hovertemplate="%{x}: %{y} alerts<extra></extra>",
        ))
        fig_dow.update_layout(**chart_layout(
            height=300,
            xaxis_title="",
            yaxis_title="Alerts",
            showlegend=False,
        ))
        st.plotly_chart(fig_dow, use_container_width=True)

    # ── DURATION DISTRIBUTION ────────────────────────────────────────────
    st.markdown('<div class="section-title">⌛ Alert Duration Distribution</div>', unsafe_allow_html=True)

    dur_valid = df_valid[df_valid["duration_minutes"] <= 300]  # cap at 5h for readability
    fig_dur = go.Figure(go.Histogram(
        x=dur_valid["duration_minutes"],
        nbinsx=50,
        marker_color=WARNING_COLOR,
        marker_opacity=0.8,
        hovertemplate="Duration %{x:.0f} min: %{y} alerts<extra></extra>",
    ))
    fig_dur.update_layout(**chart_layout(
        height=280,
        xaxis_title="Duration (minutes)",
        yaxis_title="Count",
        showlegend=False,
    ))
    st.plotly_chart(fig_dur, use_container_width=True)

    # ── RECENT ALERTS TABLE ──────────────────────────────────────────────
    st.markdown('<div class="section-title">📋 Recent Alerts (Last 30)</div>', unsafe_allow_html=True)

    recent = df_all.tail(30)[["timestamp", "duration_minutes", "all_clear_time"]].copy()
    recent = recent.sort_values("timestamp", ascending=False)
    recent["timestamp"] = pd.to_datetime(recent["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
    recent["all_clear_time"] = pd.to_datetime(
        recent["all_clear_time"], errors="coerce"
    ).dt.strftime("%H:%M").fillna("—")
    recent["duration_minutes"] = recent["duration_minutes"].apply(
        lambda x: f"{x:.0f} min" if pd.notna(x) and x > 0 else "—"
    )
    recent.columns = ["Alert Start", "Duration", "All Clear"]
    st.dataframe(recent, use_container_width=True, hide_index=True)


# ============================================================================
# PAGE: FORECAST
# ============================================================================

def page_forecast():
    st.markdown("# 📈 Alert Frequency Forecast — Kyiv")
    st.caption("Simple forecast based on recent daily alert patterns")

    with st.sidebar:
        st.markdown("### ⚙️ Forecast Settings")
        days_window = st.slider("History window (days)", 30, 500, 180, step=30)
        forecast_key = st.radio(
            "Forecast horizon",
            list(FORECAST_PERIODS.keys()),
            format_func=lambda k: f"{k.capitalize()} ({FORECAST_PERIODS[k]} days)",
        )

    with st.expander("How the forecast works"):
        st.markdown("""
        **Simple algorithm** (no ML training):

        1. **Recent level** — average alerts over the last 7 days
        2. **Long-term level** — average over the last 30 days
        3. **Baseline** — `70% × recent + 30% × long-term`
        4. **Weekday pattern** — adjust up/down based on how that weekday usually behaves (Mon–Sun)
        5. **Range** — typical low/high = forecast ± historical variation for that weekday

        This is a rough estimate, not a guarantee. Alert activity depends on real-world events.
        """)

    df = load_data_days(days_window)
    if df.empty:
        show_no_data()
        return

    df = enrich_df(df)

    # Aggregate to daily counts
    daily = df.groupby("date").size().reset_index(name="alert_count")
    daily.index = pd.to_datetime(daily["date"])
    daily = daily[["alert_count"]]
    daily = daily.asfreq("D", fill_value=0)

    if len(daily) < 7:
        st.warning("Need at least 7 days of data for forecasting.")
        return

    with st.spinner("Computing forecast..."):
        try:
            forecast_df = forecast_daily_alerts(
                daily["alert_count"],
                periods=FORECAST_PERIODS[forecast_key],
            )
        except Exception as e:
            st.error(f"Forecast failed: {e}")
            return

    if forecast_df is None or forecast_df.empty:
        st.error(f"Could not compute forecast ({len(daily)} days of history loaded).")
        return

    # Reset index and ensure date column
    forecast_df = forecast_df.reset_index()
    if forecast_df.columns[0] != "timestamp":
        forecast_df.columns = ["timestamp", "forecast", "lower_ci", "upper_ci"]
    forecast_df["forecast"] = forecast_df["forecast"].clip(lower=0)

    # ── METRICS ──────────────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Forecast Total", f"{int(forecast_df['forecast'].sum())} alerts")
    with col2:
        st.metric("Peak Day", f"{int(forecast_df['forecast'].max())} alerts")
    with col3:
        st.metric("Daily Average", f"{forecast_df['forecast'].mean():.1f} alerts")

    # ── CHART ─────────────────────────────────────────────────────────────
    fig_fc = go.Figure()

    # Historical
    daily_plot = daily.reset_index()
    daily_plot.columns = ["date", "alert_count"]
    fig_fc.add_trace(go.Scatter(
        x=daily_plot["date"], y=daily_plot["alert_count"],
        name="Historical",
        mode="lines",
        line=dict(color=PRIMARY_COLOR, width=1.5),
        opacity=0.8,
    ))

    # Confidence band
    fig_fc.add_trace(go.Scatter(
        x=pd.concat([forecast_df["timestamp"], forecast_df["timestamp"][::-1]]),
        y=pd.concat([forecast_df["upper_ci"], forecast_df["lower_ci"][::-1]]),
        fill="toself",
        fillcolor="rgba(239,68,68,0.12)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Typical range",
        hoverinfo="skip",
    ))

    # Forecast line
    fig_fc.add_trace(go.Scatter(
        x=forecast_df["timestamp"], y=forecast_df["forecast"],
        name="Forecast",
        mode="lines",
        line=dict(color=DANGER_COLOR, width=2.5, dash="dash"),
    ))

    fig_fc.update_layout(**chart_layout(
        height=430,
        xaxis_title="Date",
        yaxis_title="Alerts per Day",
        hovermode="x unified",
        legend=dict(orientation="h", y=1.05),
    ))
    st.plotly_chart(fig_fc, use_container_width=True)

    # ── FORECAST TABLE ────────────────────────────────────────────────────
    with st.expander("View Detailed Forecast Table"):
        ft = forecast_df.copy()
        ft["timestamp"] = ft["timestamp"].dt.strftime("%Y-%m-%d")
        ft["forecast"] = ft["forecast"].round(1)
        ft["lower_ci"] = ft["lower_ci"].clip(lower=0).round(1)
        ft["upper_ci"] = ft["upper_ci"].round(1)
        ft.columns = ["Date", "Forecast", "Low", "High"]
        st.dataframe(ft, use_container_width=True, hide_index=True)


# ============================================================================
# PAGE: ANALYSIS
# ============================================================================

def page_analysis():
    st.markdown("# 📊 Deep Analysis — Kyiv Air Raid Alerts")
    st.caption("All data since Feb 24, 2022")

    df_all = load_all_data()
    if df_all.empty:
        show_no_data()
        return

    df = enrich_df(df_all)
    df_valid = df[df["duration_minutes"] > 0].copy()

    # ── YEARLY STATS ──────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📅 Alerts by Year</div>', unsafe_allow_html=True)

    yearly = df.groupby("year").agg(
        alerts=("timestamp", "count"),
        avg_dur=("duration_minutes", "mean"),
        total_hours=("duration_minutes", "sum"),
    ).reset_index()
    yearly["total_hours"] = (yearly["total_hours"] / 60).round(1)
    yearly["avg_dur"] = yearly["avg_dur"].round(1)

    col_y1, col_y2 = st.columns(2)

    with col_y1:
        fig_yr = go.Figure(go.Bar(
            x=yearly["year"].astype(str),
            y=yearly["alerts"],
            marker_color=PRIMARY_COLOR,
            text=yearly["alerts"],
            textposition="outside",
            hovertemplate="%{x}: %{y} alerts<extra></extra>",
        ))
        fig_yr.update_layout(**chart_layout(
            height=300,
            xaxis_title="Year",
            yaxis_title="Alert Count",
            showlegend=False,
            title="Total Alerts per Year",
        ))
        st.plotly_chart(fig_yr, use_container_width=True)

    with col_y2:
        fig_hr = go.Figure(go.Bar(
            x=yearly["year"].astype(str),
            y=yearly["total_hours"],
            marker_color=WARNING_COLOR,
            text=yearly["total_hours"],
            textposition="outside",
            hovertemplate="%{x}: %{y}h<extra></extra>",
        ))
        fig_hr.update_layout(**chart_layout(
            height=300,
            xaxis_title="Year",
            yaxis_title="Hours",
            showlegend=False,
            title="Total Hours Under Threat per Year",
        ))
        st.plotly_chart(fig_hr, use_container_width=True)

    # ── MONTHLY BREAKDOWN ────────────────────────────────────────────────
    st.markdown('<div class="section-title">📆 Monthly Alert Count</div>', unsafe_allow_html=True)

    df["month_str"] = df["timestamp"].dt.to_period("M").astype(str)
    monthly = df.groupby("month_str").size().reset_index(name="count")
    monthly = monthly.sort_values("month_str")

    fig_monthly = go.Figure(go.Bar(
        x=monthly["month_str"],
        y=monthly["count"],
        marker_color=PURPLE_COLOR,
        marker_opacity=0.8,
        hovertemplate="%{x}: %{y} alerts<extra></extra>",
    ))
    fig_monthly.update_layout(**chart_layout(
        height=320,
        xaxis=dict(title="Month", tickangle=-45),
        yaxis_title="Alerts",
        showlegend=False,
    ))
    st.plotly_chart(fig_monthly, use_container_width=True)

    # ── HOUR × DAY HEATMAP ───────────────────────────────────────────────
    st.markdown('<div class="section-title">🌡️ Alert Intensity Heatmap (Hour × Day)</div>', unsafe_allow_html=True)

    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    heatmap_data = df.groupby(["day_of_week", "hour"]).size().reset_index(name="count")
    heatmap_pivot = heatmap_data.pivot_table(
        index="day_of_week", columns="hour", values="count", fill_value=0
    ).reindex(dow_order)

    fig_hm = go.Figure(go.Heatmap(
        z=heatmap_pivot.values,
        x=[f"{h:02d}:00" for h in heatmap_pivot.columns],
        y=heatmap_pivot.index.tolist(),
        colorscale=[
            [0, "#FFFFFF"],
            [0.25, "#DBEAFE"],
            [0.5, "#93C5FD"],
            [0.75, "#F87171"],
            [1, "#B91C1C"],
        ],
        hovertemplate="%{y} %{x}: %{z} alerts<extra></extra>",
    ))
    fig_hm.update_layout(**chart_layout(
        height=320,
        xaxis_title="Hour of Day",
        yaxis_title="",
    ))
    st.plotly_chart(fig_hm, use_container_width=True)

    # ── TOP 10 LONGEST ALERTS ─────────────────────────────────────────────
    st.markdown('<div class="section-title">🏆 Top 10 Longest Alerts</div>', unsafe_allow_html=True)

    top10 = df_valid.nlargest(10, "duration_minutes")[
        ["timestamp", "duration_minutes", "all_clear_time"]
    ].copy()
    top10["timestamp"] = pd.to_datetime(top10["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
    top10["all_clear_time"] = pd.to_datetime(top10["all_clear_time"], errors="coerce").dt.strftime("%H:%M").fillna("—")
    top10["duration_minutes"] = top10["duration_minutes"].apply(lambda x: f"{x:.0f} min ({x/60:.1f}h)")
    top10.columns = ["Alert Start", "Duration", "All Clear"]
    st.dataframe(top10, use_container_width=True, hide_index=True)

    # ── TIME SERIES DECOMPOSITION ─────────────────────────────────────────
    st.markdown('<div class="section-title">🔬 Time Series Decomposition (Last 365 Days)</div>', unsafe_allow_html=True)

    df_365 = load_data_days(365)
    if not df_365.empty:
        df_365 = enrich_df(df_365)
        daily_365 = df_365.groupby("date").size().reset_index(name="alert_count")
        daily_365.index = pd.to_datetime(daily_365["date"])
        daily_365 = daily_365[["alert_count"]].asfreq("D", fill_value=0)

        analyzer = TimeSeriesAnalyzer()
        decomp = analyzer.decompose(daily_365["alert_count"])

        if decomp:
            col_d1, col_d2 = st.columns(2)
            with col_d1:
                stat_test = analyzer.test_stationarity(daily_365["alert_count"])
                st.metric("Stationarity", stat_test.get("message", "N/A"))
                st.metric("P-value", f"{stat_test.get('p_value', 0):.4f}")
            with col_d2:
                fig_decomp = go.Figure()
                fig_decomp.add_trace(go.Scatter(
                    y=decomp["trend"], name="Trend",
                    line=dict(color=DANGER_COLOR, width=2)
                ))
                fig_decomp.add_trace(go.Scatter(
                    y=decomp["observed"], name="Observed",
                    line=dict(color=PRIMARY_COLOR, width=1, dash="dot"),
                    opacity=0.5,
                ))
                fig_decomp.update_layout(**chart_layout(
                    height=260,
                    showlegend=True,
                    title="Trend vs Observed",
                ))
                st.plotly_chart(fig_decomp, use_container_width=True)


# ============================================================================
# PAGE: DATA MANAGEMENT
# ============================================================================

def page_data():
    st.markdown("# 📋 Data Management")
    st.caption("Manage the Kyiv alert database")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🌐 Data Source")
        st.markdown("""
        | | |
        |---|---|
        | **URL** | [kyiv.digital/storage/air-alert/stats.html](https://kyiv.digital/storage/air-alert/stats.html) |
        | **Type** | HTML table scraping |
        | **API key** | ❌ Not required |
        | **Coverage** | Feb 24, 2022 → Present |
        | **Region** | Kyiv only |
        """)

        st.markdown("### 🔄 Fetch New Data")
        if st.button("🔄 Scrape kyiv.digital Now", use_container_width=True):
            with st.spinner("Fetching from kyiv.digital..."):
                collector = init_collector()
                count = collector.collect_all_history()
                if count > 0:
                    load_all_data.clear()
                    load_data_days.clear()
                    st.success(f"✅ {count:,} alert records loaded")
                else:
                    st.error("❌ Fetch failed — check internet connection")

    with col2:
        st.markdown("### 📊 Database Statistics")
        df_all = load_all_data()
        if not df_all.empty:
            df_all = enrich_df(df_all)
            df_valid = df_all[df_all["duration_minutes"] > 0]

            st.metric("Total Records", f"{len(df_all):,}")
            if not df_all.empty:
                st.metric("Date Range",
                    f"{df_all['timestamp'].min().strftime('%Y-%m-%d')} → "
                    f"{df_all['timestamp'].max().strftime('%Y-%m-%d')}"
                )
            if not df_valid.empty:
                st.metric("Avg Duration", f"{df_valid['duration_minutes'].mean():.1f} min")
                st.metric(
                    "Data Quality",
                    f"{(1 - df_all.isnull().sum().sum() / (df_all.shape[0] * df_all.shape[1])) * 100:.1f}%"
                )
        else:
            st.info("No data in database yet. Click Fetch to load data.")

    # Full data preview
    st.markdown("---")
    st.markdown("### 🔍 Data Preview")

    df_all = load_all_data()
    if not df_all.empty:
        sample = df_all[["timestamp", "duration_minutes", "all_clear_time", "source"]].copy()
        sample = sample.sort_values("timestamp", ascending=False).head(100)
        sample["timestamp"] = pd.to_datetime(sample["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
        sample["all_clear_time"] = pd.to_datetime(
            sample["all_clear_time"], errors="coerce"
        ).dt.strftime("%Y-%m-%d %H:%M").fillna("—")
        sample["duration_minutes"] = sample["duration_minutes"].apply(
            lambda x: f"{x:.0f}" if pd.notna(x) and x > 0 else "—"
        )
        sample.columns = ["Alert Start", "Duration (min)", "All Clear", "Source"]
        st.dataframe(sample, use_container_width=True, hide_index=True)
    else:
        show_no_data()


# ============================================================================
# MAIN
# ============================================================================

def main():
    page = render_sidebar()

    if page == "🏠 Dashboard":
        page_dashboard()
    elif page == "📈 Forecast":
        page_forecast()
    elif page == "📊 Analysis":
        page_analysis()
    elif page == "📋 Data":
        page_data()


if __name__ == "__main__":
    main()
