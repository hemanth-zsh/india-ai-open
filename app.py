import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Executive Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Theme-Adaptive Minimal CSS (Light, Dark & System Mode Safe)
# Uses Streamlit theme CSS variables + neutral translucent borders
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
      /* Let Streamlit control .stApp and sidebar backgrounds natively */
      .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
      }

      /* Clean minimal header — adapts automatically to Light / Dark / System */
      .hero-banner {
        background: var(--secondary-background-color);
        padding: 20px 24px;
        border-radius: 10px;
        color: var(--text-color);
        margin-bottom: 18px;
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-left: 4px solid #3B82F6;
      }
      .hero-kicker {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #3B82F6;
        margin-bottom: 4px;
      }
      .hero-title {
        font-size: 25px;
        font-weight: 700;
        margin: 0 0 4px 0;
        letter-spacing: -0.02em;
        color: var(--text-color);
      }
      .hero-sub {
        font-size: 13px;
        opacity: 0.78;
        margin: 0;
        color: var(--text-color);
      }

      /* Minimal KPI cards */
      .kpi-card {
        background: var(--secondary-background-color);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 10px;
        padding: 14px 16px;
        border-top: 3px solid #3B82F6;
        height: 100%;
      }
      .kpi-card.pos { border-top-color: #10B981; }
      .kpi-card.neg { border-top-color: #EF4444; }
      .kpi-card.teal { border-top-color: #14B8A6; }
      .kpi-card.amber { border-top-color: #F59E0B; }
      .kpi-label {
        font-size: 11px;
        font-weight: 600;
        color: var(--text-color);
        opacity: 0.68;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
      }
      .kpi-value {
        font-size: 22px;
        font-weight: 700;
        color: var(--text-color);
        font-variant-numeric: tabular-nums;
        line-height: 1.2;
      }
      .kpi-value.pos { color: #10B981; }
      .kpi-value.neg { color: #EF4444; }
      .kpi-sub {
        font-size: 11.5px;
        color: var(--text-color);
        opacity: 0.65;
        margin-top: 5px;
      }

      /* Subtle callouts with tinted translucent fill (readable in Light & Dark) */
      .callout {
        background: var(--secondary-background-color);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-left: 4px solid #3B82F6;
        border-radius: 8px;
        padding: 13px 16px;
        margin: 10px 0 16px 0;
        color: var(--text-color);
        font-size: 13.5px;
        line-height: 1.5;
      }
      .callout.danger {
        border-left-color: #EF4444;
        background: rgba(239, 68, 68, 0.08);
        border-color: rgba(239, 68, 68, 0.25);
      }
      .callout.success {
        border-left-color: #10B981;
        background: rgba(16, 185, 129, 0.08);
        border-color: rgba(16, 185, 129, 0.25);
      }

      .section-card {
        background: var(--secondary-background-color);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 10px;
        padding: 16px 18px;
        margin-bottom: 14px;
        color: var(--text-color);
      }

      /* Clean theme-adaptive tabs */
      .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: transparent;
        border-bottom: 1px solid rgba(148, 163, 184, 0.28);
        padding: 0 0 6px 0;
      }
      .stTabs [data-baseweb="tab"] {
        height: 36px;
        border-radius: 7px;
        padding: 0 14px;
        font-weight: 600;
        font-size: 13px;
        color: var(--text-color);
        opacity: 0.72;
        background: transparent;
      }
      .stTabs [data-baseweb="tab"]:hover {
        opacity: 1;
        background: rgba(148, 163, 184, 0.12);
      }
      .stTabs [aria-selected="true"] {
        opacity: 1 !important;
        background: var(--secondary-background-color) !important;
        color: var(--text-color) !important;
        border: 1px solid rgba(148, 163, 184, 0.28) !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# Balanced accent tokens (high contrast in both Light and Dark modes)
NAVY = "#64748B"        # neutral reference / zero line
SLATE_BLUE = "#3B82F6"  # primary accent blue
TEAL = "#14B8A6"
EMERALD = "#10B981"
CRIMSON = "#EF4444"
AMBER = "#F59E0B"
MUTED = "#94A3B8"
GRID = "rgba(148, 163, 184, 0.22)"

# ---------------------------------------------------------------------------
# Load Pre-Aggregated Cube (instant load on Streamlit Community Cloud)
# ---------------------------------------------------------------------------
DATA_PATH = Path(__file__).parent / "dashboard_data.json"
with open(DATA_PATH, "r", encoding="utf-8") as f:
    raw = json.load(f)

df = pd.DataFrame(raw["cube"])
repeat_by_city = raw["repeat_by_city"]
assigned_users = raw["assigned_users"]
STORE_COST_PER_CITY_WEEK = float(raw["store_cost_per_city_per_week"])  # ₹64,400


def fmt_inr(v: float) -> str:
    sign = "-₹" if v < 0 else "₹"
    av = abs(v)
    if av >= 1e7:
        return f"{sign}{av/1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}{av/1e5:.2f} L"
    return f"{sign}{av:,.0f}"


def kpi_html(label: str, value: str, sub: str, tone: str = "", val_tone: str = "") -> str:
    return (
        f'<div class="kpi-card {tone}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value {val_tone}">{value}</div>'
        f'<div class="kpi-sub">{sub}</div>'
        f"</div>"
    )


def style_plotly(fig, height: int = 330):
    fig.update_layout(
        height=height,
        margin=dict(l=18, r=18, t=38, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12),
        xaxis=dict(gridcolor=GRID, linecolor="rgba(148, 163, 184, 0.35)"),
        yaxis=dict(gridcolor=GRID, linecolor="rgba(148, 163, 184, 0.35)"),
    )
    return fig


# ---------------------------------------------------------------------------
# Sidebar Filters (global across Tab 1)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🦉 Zippto Night Owl")
    st.caption("Midnight–4 AM Delivery Analysis\n28 Sep – 22 Nov 2026 (IST)")
    st.divider()
    st.markdown("#### Live Dashboard Filters")

    f_city = st.selectbox(
        "City",
        ["All 4 Cities", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
    )
    f_band = st.selectbox(
        "Hour Band (IST)",
        [
            "All Hours",
            "Night (00–04)",
            "Day (All except 00–04)",
            "00-04 (Night)",
            "06-12 (Morning)",
            "12-17 (Afternoon)",
            "17-22 (Evening Peak)",
            "22-24 (Late Evening)",
        ],
    )
    f_week = st.selectbox(
        "Launch Week",
        ["All Launch Weeks (9–16)"] + [str(w) for w in range(9, 17)],
    )
    groups_map = {
        "Both Groups": "ALL",
        "Free Delivery (Treatment)": "free_delivery",
        "₹25 Fee (Control)": "control",
    }
    f_group_label = st.selectbox("Experiment Group", list(groups_map.keys()))
    f_group = groups_map[f_group_label]

    st.divider()
    st.caption("Cost Assumptions (`cost_sheet.json`)")
    st.caption("• Gross margin: **22%** of (GMV − disc)\n• Packaging: **₹7 / order**\n• Rider cost: **₹58 night · ₹42 late · ₹34 day**\n• Night store cost: **₹2,300 / store-night**")

# Apply filters
filtered = df.copy()
if f_city != "All 4 Cities":
    filtered = filtered[filtered["city"] == f_city]

if f_band == "Night (00–04)":
    filtered = filtered[filtered["hour_band"] == "00-04 (Night)"]
elif f_band == "Day (All except 00–04)":
    filtered = filtered[filtered["hour_band"] != "00-04 (Night)"]
elif f_band != "All Hours":
    filtered = filtered[filtered["hour_band"] == f_band]

if f_week != "All Launch Weeks (9–16)":
    filtered = filtered[filtered["week_num"] == int(f_week)]

if f_group != "ALL":
    filtered = filtered[filtered["experiment_group"] == f_group]

# Compute filtered KPIs
orders = int(filtered["orders"].sum())
gmv = float(filtered["gmv"].sum())
net_gmv = float(filtered["net_gmv"].sum())
refund_gmv = float(filtered["refund_gmv"].sum())
var_cm = float(filtered["var_cm"].sum())
on_time_orders = int(filtered["on_time_orders"].sum())

includes_night = f_band in ("All Hours", "Night (00–04)", "00-04 (Night)")
n_cities = 4 if f_city == "All 4 Cities" else 1
n_weeks = 8 if f_week == "All Launch Weeks (9–16)" else 1
group_factor = 1.0 if f_group == "ALL" else 0.5
night_store_cost = n_cities * n_weeks * STORE_COST_PER_CITY_WEEK * group_factor if includes_night else 0.0

total_cm = var_cm - night_store_cost
cm_per_order = total_cm / orders if orders else 0.0
aov = gmv / orders if orders else 0.0
on_time_pct = (on_time_orders / orders * 100) if orders else 0.0
refund_pct = (refund_gmv / gmv * 100) if gmv else 0.0

rep_key = "ALL" if f_city == "All 4 Cities" else f_city
rep_info = repeat_by_city[rep_key]
repeat_pct = rep_info["repeat"] / rep_info["cust"] * 100

# ---------------------------------------------------------------------------
# Hero Header
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-banner">
      <div class="hero-kicker">Zippto Quick-Commerce · Executive Case Study</div>
      <div class="hero-title">Night Owl: Are Late-Night Orders Making or Losing Money?</div>
      <div class="hero-sub">End-to-end audit of 340,249 raw orders (16 weeks) · 8-week launch window (28 Sep – 22 Nov 2026, IST) · 4 cities · Free-delivery A/B test</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Tabs covering M1, M2, M4, M5, M6/M7
# ---------------------------------------------------------------------------
tab_live, tab_dq, tab_ue, tab_exp, tab_memo = st.tabs([
    "📊 Live Dashboard",
    "🧹 Data Quality (M1)",
    "💰 Unit Economics (M2)",
    "🧪 Experiment Readout (M4)",
    "📝 CFO Memo & Insights",
])

# ===========================================================================
# TAB 1: LIVE DASHBOARD (M5)
# ===========================================================================
with tab_live:
    # Active filter badge
    st.markdown(
        f'<div class="callout"><strong>Active View:</strong> {f_city} &nbsp;|&nbsp; {f_band} &nbsp;|&nbsp; '
        f'Week: {f_week} &nbsp;|&nbsp; Group: {f_group_label} '
        f'{"&nbsp;·&nbsp;<em>Includes ₹2,300/store-night fixed store cost</em>" if includes_night else "&nbsp;·&nbsp;<em>No night store cost allocated</em>"}'
        f"</div>",
        unsafe_allow_html=True,
    )

    # 6 Core KPI Cards
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.markdown(kpi_html("Delivered Orders", f"{orders:,}", f"Gross GMV: {fmt_inr(gmv)}", "teal"), unsafe_allow_html=True)
    with c2:
        st.markdown(kpi_html("Net GMV", fmt_inr(net_gmv), f"Refund rate: {refund_pct:.2f}%", "amber"), unsafe_allow_html=True)
    with c3:
        st.markdown(kpi_html("AOV (GMV)", f"₹{aov:,.2f}", "Per delivered order", ""), unsafe_allow_html=True)
    with c4:
        tone = "pos" if cm_per_order >= 0 else "neg"
        st.markdown(
            kpi_html(
                "Margin / Order",
                f"{'-₹' if cm_per_order < 0 else '+₹'}{abs(cm_per_order):.2f}",
                f"Total CM: {fmt_inr(total_cm)}",
                tone,
                tone,
            ),
            unsafe_allow_html=True,
        )
    with c5:
        st.markdown(kpi_html("On-Time %", f"{on_time_pct:.1f}%", f"{on_time_orders:,} within SLA", "teal"), unsafe_allow_html=True)
    with c6:
        st.markdown(kpi_html("Night Repeat Rate", f"{repeat_pct:.2f}%", f"{rep_info['repeat']:,} / {rep_info['cust']:,} cust", "pos"), unsafe_allow_html=True)

    st.write("")

    # Charts Row 1
    col_l, col_r = st.columns(2)
    with col_l:
        city_rows = []
        for c in (["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"] if f_city == "All 4 Cities" else [f_city]):
            cr = filtered[filtered["city"] == c]
            o = int(cr["orders"].sum())
            sc = (n_weeks * STORE_COST_PER_CITY_WEEK * group_factor) if includes_night else 0.0
            cm_ord = (float(cr["var_cm"].sum()) - sc) / o if o else 0.0
            city_rows.append({"City": c, "CM / Order (₹)": round(cm_ord, 2), "Orders": o})
        city_df = pd.DataFrame(city_rows).sort_values("CM / Order (₹)")
        fig_city = go.Figure(
            go.Bar(
                x=city_df["City"],
                y=city_df["CM / Order (₹)"],
                marker_color=[EMERALD if v >= 0 else CRIMSON for v in city_df["CM / Order (₹)"]],
                text=[f"{v:+.2f}" for v in city_df["CM / Order (₹)"]],
                textposition="outside",
                hovertemplate="<b>%{x}</b><br>CM/Order: ₹%{y:.2f}<extra></extra>",
            )
        )
        fig_city.add_hline(y=0, line_color=NAVY, line_width=1)
        fig_city.update_layout(title="Contribution Margin / Order by City (₹)", yaxis_title="₹ / Order")
        st.plotly_chart(style_plotly(fig_city, 330), use_container_width=True)

    with col_r:
        hb = filtered.groupby("hour_band", as_index=False).agg(
            orders=("orders", "sum"),
            var_cm=("var_cm", "sum"),
            on_time=("on_time_orders", "sum"),
        )
        hb["store_cost"] = hb["hour_band"].apply(
            lambda b: (n_cities * n_weeks * STORE_COST_PER_CITY_WEEK * group_factor) if b == "00-04 (Night)" else 0.0
        )
        hb["CM / Order"] = (hb["var_cm"] - hb["store_cost"]) / hb["orders"]
        hb["On-Time %"] = hb["on_time"] / hb["orders"] * 100
        fig_hb = go.Figure()
        fig_hb.add_trace(
            go.Bar(
                x=hb["hour_band"],
                y=hb["CM / Order"],
                name="CM / Order (₹)",
                marker_color=[EMERALD if v >= 0 else CRIMSON for v in hb["CM / Order"]],
                text=[f"{v:+.0f}" for v in hb["CM / Order"]],
                textposition="outside",
            )
        )
        fig_hb.add_trace(
            go.Scatter(
                x=hb["hour_band"],
                y=hb["On-Time %"],
                name="On-Time %",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color=TEAL, width=2.5),
                marker=dict(size=7),
            )
        )
        fig_hb.update_layout(
            title="CM / Order vs On-Time % by Hour Band",
            yaxis=dict(title="CM / Order (₹)"),
            yaxis2=dict(title="On-Time %", overlaying="y", side="right", range=[50, 95], showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_plotly(fig_hb, 330), use_container_width=True)

    # Interactive Drill-Down Section
    st.subheader("Interactive Drill-Down")
    drill_level = st.radio(
        "Group rows by:",
        ["City × Hour Band", "City × Week", "City × Experiment Group", "Full (City × Hour Band × Week)"],
        horizontal=True,
    )
    group_cols_map = {
        "City × Hour Band": ["city", "hour_band"],
        "City × Week": ["city", "week_num"],
        "City × Experiment Group": ["city", "experiment_group"],
        "Full (City × Hour Band × Week)": ["city", "hour_band", "week_num"],
    }
    gcols = group_cols_map[drill_level]
    drill = filtered.groupby(gcols, as_index=False).agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        net_rev=("net_rev", "sum"),
        rider_cost=("rider_cost", "sum"),
        pkg_cost=("pkg_cost", "sum"),
        var_cm=("var_cm", "sum"),
        on_time_orders=("on_time_orders", "sum"),
    )

    def alloc_sc(row):
        if "hour_band" in row.index and row["hour_band"] != "00-04 (Night)":
            return 0.0
        if not includes_night and "hour_band" not in row.index:
            return 0.0
        wk_mult = 1 if "week_num" in row.index else n_weeks
        grp_mult = 0.5 if ("experiment_group" in row.index or f_group != "ALL") else 1.0
        return STORE_COST_PER_CITY_WEEK * wk_mult * grp_mult

    drill["store_cost"] = drill.apply(alloc_sc, axis=1)
    drill["AOV (₹)"] = (drill["gmv"] / drill["orders"]).round(2)
    drill["Net Rev/Ord (₹)"] = (drill["net_rev"] / drill["orders"]).round(2)
    drill["Rider+Pkg/Ord (₹)"] = ((drill["rider_cost"] + drill["pkg_cost"]) / drill["orders"]).round(2)
    drill["CM/Ord (₹)"] = ((drill["var_cm"] - drill["store_cost"]) / drill["orders"]).round(2)
    drill["Total CM (₹)"] = (drill["var_cm"] - drill["store_cost"]).round(0)
    drill["On-Time %"] = (drill["on_time_orders"] / drill["orders"] * 100).round(2)
    drill["Refund %"] = (drill["refund_gmv"] / drill["gmv"] * 100).round(2)

    show_cols = gcols + ["orders", "net_gmv", "AOV (₹)", "Net Rev/Ord (₹)", "Rider+Pkg/Ord (₹)", "CM/Ord (₹)", "Total CM (₹)", "On-Time %", "Refund %"]
    styled_drill = (
        drill[show_cols]
        .rename(columns={"city": "City", "hour_band": "Hour Band", "week_num": "Week", "experiment_group": "Group", "orders": "Orders", "net_gmv": "Net GMV (₹)"})
        .style.map(
            lambda v: f"color: {EMERALD}; font-weight: 700;" if isinstance(v, (int, float)) and v >= 0 else (f"color: {CRIMSON}; font-weight: 700;" if isinstance(v, (int, float)) else ""),
            subset=["CM/Ord (₹)", "Total CM (₹)"],
        )
        .format({"Net GMV (₹)": "₹{:,.0f}", "Total CM (₹)": "₹{:,.0f}", "CM/Ord (₹)": "{:+.2f}", "AOV (₹)": "₹{:.2f}", "Net Rev/Ord (₹)": "₹{:.2f}", "Rider+Pkg/Ord (₹)": "₹{:.2f}", "On-Time %": "{:.1f}%", "Refund %": "{:.2f}%"})
    )
    st.dataframe(styled_drill, use_container_width=True, hide_index=True)

    csv_bytes = drill[show_cols].to_csv(index=False).encode("utf-8")
    st.download_button("⬇ Download Filtered Drill-Down (CSV)", csv_bytes, file_name="zippto_filtered_drilldown.csv", mime="text/csv")


# ===========================================================================
# TAB 2: DATA QUALITY AUDIT (M1)
# ===========================================================================
with tab_dq:
    st.markdown(
        '<div class="callout"><strong>Why cleaning order matters:</strong> Cross-system duplicates appear once in <code>app</code> (IST) '
        "and once in <code>legacy_pos</code> (UTC) with different city casing. Converting UTC→IST and normalizing city names "
        "<strong>before</strong> deduplicating prevents missing 2,569 duplicates and flipping 17,469 rows across midnight.</div>",
        unsafe_allow_html=True,
    )

    dq1, dq2, dq3, dq4 = st.columns(4)
    with dq1:
        st.markdown(kpi_html("Raw Rows", "340,249", "16 weeks (3 Aug–22 Nov)", ""), unsafe_allow_html=True)
    with dq2:
        st.markdown(kpi_html("UTC Timestamps", "102,224", "30.04% of raw (`legacy_pos`)", "amber"), unsafe_allow_html=True)
    with dq3:
        st.markdown(kpi_html("Duplicates Removed", "3,702", "2,569 missed by exact-row dedup", "neg"), unsafe_allow_html=True)
    with dq4:
        st.markdown(kpi_html("Clean Delivered", "316,981", "0 store-city mismatches", "pos", "pos"), unsafe_allow_html=True)

    st.write("")
    wf_col, tbl_col = st.columns([1.05, 1.35])
    with wf_col:
        stages = ["Raw Rows", "Deduped<br>(−3,702)", "Non-Test<br>(−900)", "Refunds<br>(−10,005)", "Cancelled<br>(−8,661)", "Clean<br>Delivered"]
        fig_dq = go.Figure(
            go.Waterfall(
                x=stages,
                measure=["absolute", "relative", "relative", "relative", "relative", "total"],
                y=[340249, -3702, -900, -10005, -8661, 0],
                text=["340,249", "−3,702", "−900", "−10,005", "−8,661", "316,981"],
                textposition="outside",
                increasing=dict(marker=dict(color=EMERALD)),
                decreasing=dict(marker=dict(color=CRIMSON)),
                totals=dict(marker=dict(color=SLATE_BLUE)),
            )
        )
        fig_dq.update_layout(title="Row-Count Cleaning Waterfall", yaxis=dict(range=[290000, 355000], title="Rows"))
        st.plotly_chart(style_plotly(fig_dq, 360), use_container_width=True)

    with tbl_col:
        dq_table = pd.DataFrame([
            ("UTC vs IST mixed timestamps", "102,224 raw (30.04%)", "Parsed legacy_pos ('Z') as UTC → Asia/Kolkata (+5:30).", "17,469 rows flip between Night & Day."),
            ("City spelling / case / spaces", "102,359 raw", "Trim, lowercase, alias map (BLR/Bangalore, Bombay, Gurgaon, Hyd).", "Splits city rankings & store joins."),
            ("Duplicate order_id pairs", "3,702 removed", "Keep first per order_id (3,477 deliv, 123 ref, 102 canc).", "Exact-row dedup catches only 1,133."),
            ("QA test orders", "917 raw / 900 dedup", "Dropped is_test = True (100% customer_id = C_TEST_QA).", "Distorts volume, AOV & conversion."),
            ("Negative refund rows", "10,005 unique (-R)", "Linked base order_id to delivered orders (mean 60.0% of GMV).", "Corrupts order counts & Net GMV."),
            ("Cancelled orders", "8,661 unique", "Excluded from delivered KPIs (null delivered_minutes).", "Distorts on-time % & unit economics."),
        ], columns=["Data Quality Issue", "Rows Affected", "Fix Applied", "Impact if Skipped"])
        st.subheader("Audit Log & Remediation Rules")
        st.dataframe(dq_table, use_container_width=True, hide_index=True, height=315)


# ===========================================================================
# TAB 3: UNIT ECONOMICS (M2)
# ===========================================================================
with tab_ue:
    st.markdown(
        '<div class="callout danger"><strong>Core Finding:</strong> Night orders burn <strong>−₹21.52/order (−₹631,513 total)</strong> '
        "vs <strong>+₹97.17/order (+₹1.40 Cr)</strong> during the day. Fixed dark-store overhead (₹2,300/store-night) averages "
        "<strong>₹70.23/night order</strong>, hitting Hyderabad (₹101.80) and Gurugram (₹98.34) twice as hard as Bengaluru (₹51.16).</div>",
        unsafe_allow_html=True,
    )

    u_l, u_r = st.columns(2)
    with u_l:
        # Night CM per-order waterfall
        fig_wf = go.Figure(
            go.Waterfall(
                x=["Net Revenue<br>(22% GMV+fee)", "Rider Cost<br>(Night)", "Packaging", "Night Store<br>(₹2,300/s-n)", "Night CM<br>/ Order"],
                measure=["absolute", "relative", "relative", "relative", "total"],
                y=[113.71, -58.00, -7.00, -70.23, 0],
                text=["₹113.71", "−₹58.00", "−₹7.00", "−₹70.23", "−₹21.52"],
                textposition="outside",
                increasing=dict(marker=dict(color=EMERALD)),
                decreasing=dict(marker=dict(color=CRIMSON)),
                totals=dict(marker=dict(color=CRIMSON)),
            )
        )
        fig_wf.update_layout(title="Night Order Margin Build-Up (₹ / Order)", yaxis=dict(range=[-40, 140], title="₹ / Order"))
        st.plotly_chart(style_plotly(fig_wf, 340), use_container_width=True)

    with u_r:
        # Actual vs Steady-State Control (₹25 fee) by city
        cf_df = pd.DataFrame({
            "City": ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
            "Actual (50% free del.)": [-1.77, -9.41, -50.65, -52.14],
            "Steady-State Control (₹25 fee)": [7.64, -1.11, -46.43, -43.29],
            "Orders / Store-Night (Ctrl)": [42.44, 36.48, 21.39, 21.58],
        })
        fig_cf = go.Figure()
        fig_cf.add_trace(go.Bar(x=cf_df["City"], y=cf_df["Actual (50% free del.)"], name="Actual (50% Free Del.)", marker_color="#94A3B8"))
        fig_cf.add_trace(
            go.Bar(
                x=cf_df["City"],
                y=cf_df["Steady-State Control (₹25 fee)"],
                name="Steady-State Control (₹25 Fee)",
                marker_color=[EMERALD if v >= 0 else CRIMSON for v in cf_df["Steady-State Control (₹25 fee)"]],
                text=[f"{v:+.2f}" for v in cf_df["Steady-State Control (₹25 fee)"]],
                textposition="outside",
            )
        )
        fig_cf.add_hline(y=0, line_color=NAVY, line_width=1)
        fig_cf.update_layout(
            barmode="group",
            title="Night CM/Order: Actual vs Restored ₹25 Fee",
            yaxis=dict(range=[-65, 22], title="₹ / Order"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_plotly(fig_cf, 340), use_container_width=True)

    # Break-even orders per store-night vs actual
    be_df = pd.DataFrame({
        "City": ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
        "Actual Orders / Store-Night": [44.96, 40.06, 23.39, 22.59],
        "Control Steady-State": [42.44, 36.48, 21.39, 21.58],
        "Break-Even (at ₹25 fee)": [36.71, 37.29, 37.52, 36.64],
    })
    fig_be = go.Figure()
    fig_be.add_trace(go.Bar(x=be_df["City"], y=be_df["Actual Orders / Store-Night"], name="Actual Orders/Store-Night", marker_color=SLATE_BLUE))
    fig_be.add_trace(go.Bar(x=be_df["City"], y=be_df["Control Steady-State"], name="Control-Only Run Rate", marker_color=TEAL))
    fig_be.add_trace(go.Scatter(x=be_df["City"], y=be_df["Break-Even (at ₹25 fee)"], name="Break-Even (~37)", mode="lines+markers", line=dict(color=CRIMSON, width=2.5, dash="dash")))
    fig_be.update_layout(barmode="group", title="Orders per Store-Night vs Break-Even Threshold (~37 orders/store-night)", yaxis_title="Orders / Store-Night")
    st.plotly_chart(style_plotly(fig_be, 310), use_container_width=True)


# ===========================================================================
# TAB 4: EXPERIMENT READOUT (M4)
# ===========================================================================
with tab_exp:
    st.markdown(
        '<div class="callout danger"><strong>Novelty Trap Caught:</strong> Pooled 8-week orders/user rose <strong>+14.85%</strong> '
        "(p = 1.66×10⁻¹⁰), making free delivery look like a win—but weekly lift decayed from <strong>+36.6% in Week 9 to −0.03% by Week 16</strong>, "
        "while destroying <strong>−₹24.73/order (−39.9%)</strong> in variable margin.</div>",
        unsafe_allow_html=True,
    )

    e1, e2, e3, e4 = st.columns(4)
    with e1:
        st.markdown(kpi_html("SRM Check (50/50)", "p = 0.339", "21,098 vs 20,902 · PASS", "pos"), unsafe_allow_html=True)
    with e2:
        st.markdown(kpi_html("City Balance", "p = 0.493", "χ² = 2.41 · PASS", "pos"), unsafe_allow_html=True)
    with e3:
        st.markdown(kpi_html("Pre-Launch Balance", "p = 0.826", "3.41 vs 3.41 ord/user · PASS", "pos"), unsafe_allow_html=True)
    with e4:
        st.markdown(kpi_html("Week 16 Lift", "−0.03%", "Down from +36.57% in W9", "neg", "neg"), unsafe_allow_html=True)

    st.write("")
    night_all = df[df["hour_band"] == "00-04 (Night)"]
    wk_grp = night_all.groupby(["week_num", "experiment_group"])["orders"].sum().unstack(fill_value=0)
    wk_t = wk_grp["free_delivery"] / assigned_users["free_delivery"]
    wk_c = wk_grp["control"] / assigned_users["control"]
    wk_lift = (wk_t - wk_c) / wk_c * 100

    xl, xr = st.columns(2)
    with xl:
        fig_wk = go.Figure()
        fig_wk.add_trace(go.Scatter(x=wk_grp.index, y=wk_t, name="Free Delivery (n=21,098)", mode="lines+markers", line=dict(color=TEAL, width=2.8), marker=dict(size=7)))
        fig_wk.add_trace(go.Scatter(x=wk_grp.index, y=wk_c, name="Control ₹25 Fee (n=20,902)", mode="lines+markers", line=dict(color=MUTED, width=2.4, dash="dash"), marker=dict(size=7)))
        fig_wk.update_layout(title="Night Orders per Assigned User (Weekly)", xaxis_title="Week (Launch = W9)", yaxis_title="Orders / User", legend=dict(orientation="h", y=1.08, x=0))
        st.plotly_chart(style_plotly(fig_wk, 330), use_container_width=True)

    with xr:
        fig_lift = go.Figure(
            go.Bar(
                x=[f"W{w}" for w in wk_lift.index],
                y=wk_lift.values,
                marker_color=[CRIMSON if v <= 0 else SLATE_BLUE for v in wk_lift.values],
                text=[f"{v:+.1f}%" for v in wk_lift.values],
                textposition="outside",
            )
        )
        fig_lift.add_hline(y=0, line_color=NAVY, line_width=1)
        fig_lift.update_layout(title="Weekly % Lift (Free Delivery vs Control)", yaxis=dict(range=[-8, 44], title="% Lift"))
        st.plotly_chart(style_plotly(fig_lift, 330), use_container_width=True)

    st.subheader("Full Statistical Readout (Welch's t-test, 95% CI)")
    exp_tbl = pd.DataFrame([
        ("Night conversion rate (ITT)", "21.53%", "21.18%", "+0.35 pp [−0.43, +1.14]", "+1.67%", "0.377 (NS)"),
        ("Night orders / assigned user (ITT)", "0.7467", "0.6501", "+0.0966 [+0.0670, +0.1262]", "+14.85%", "1.66 × 10⁻¹⁰"),
        ("Frequency (orders / converter)", "3.4685", "3.0703", "+0.3982 [+0.3291, +0.4674]", "+12.97%", "2.17 × 10⁻²⁹"),
        ("AOV (GMV / night order)", "₹475.54", "₹474.54", "+₹0.99 [−₹4.19, +₹6.18]", "+0.21%", "0.707 (NS)"),
        ("Variable CM / night order", "₹37.26", "₹61.99", "−₹24.73 [−₹25.86, −₹23.59]", "−39.89%", "< 10⁻³⁰⁰"),
        ("Variable CM / assigned user (ITT)", "₹27.82", "₹40.30", "−₹12.48 [−₹14.16, −₹10.80]", "−30.96%", "5.50 × 10⁻⁴⁸"),
        ("Day orders / assigned user (halo)", "3.4539", "3.4213", "+0.0326 [−0.0260, +0.0912]", "+0.95%", "0.275 (NS)"),
    ], columns=["Metric", "Free Delivery", "Control (₹25)", "Diff (95% CI)", "% Lift", "p-value"])
    st.dataframe(exp_tbl, use_container_width=True, hide_index=True)


# ===========================================================================
# TAB 5: CFO MEMO, AI JUDGMENT & BONUS
# ===========================================================================
with tab_memo:
    st.markdown(
        '<div class="callout success"><strong>Decision for Week 17+:</strong> '
        "Do <strong>not</strong> shut down Night Owl wholesale. <strong>Restore the ₹25 night delivery fee</strong> for all users, "
        "keep Night Owl open in <strong>Bengaluru</strong> (4 stores) and <strong>Mumbai</strong> (consolidate 4 → 3 stores if feasible), "
        "and <strong>pause Hyderabad and Gurugram</strong> until night demand clears ~37 orders/store-night.</div>",
        unsafe_allow_html=True,
    )

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(
            '<div class="section-card"><h4>1 · Subsidy &amp; Fixed Costs</h4>'
            "<p>Blended night CM is <strong>−₹21.52/order</strong> (−₹631.5k loss) vs <strong>+₹97.17</strong> during the day. "
            "Fixed store overhead (₹70.23/order avg) hits Hyderabad (−₹52.14) and Gurugram (−₹50.65) hardest.</p></div>",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            '<div class="section-card"><h4>2 · Zero Lasting Lift</h4>'
            "<p>Free delivery erased <strong>−₹24.73/order</strong> in margin while weekly lift fell from <strong>+36.6% (W9)</strong> "
            "to <strong>−0.03% (W16)</strong>. No lift on new-user conversion (p=0.377) or day orders (p=0.275).</p></div>",
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            '<div class="section-card"><h4>3 · Selective Profitability</h4>'
            "<p>At control-only volume with the ₹25 fee, <strong>Bengaluru delivers +₹72.6k CM (+₹7.64/order)</strong>. "
            "Mumbai sits near breakeven (−₹9.1k) while Hyderabad &amp; Gurugram lose −₹431.8k combined.</p></div>",
            unsafe_allow_html=True,
        )

    b_l, b_r = st.columns(2)
    with b_l:
        st.markdown(
            '<div class="section-card"><h4>Risks &amp; Mitigations</h4>'
            "<ul><li><strong>Fee-restoration churn:</strong> Week 16 parity (0.0842 vs 0.0843 ord/user) suggests minimal churn risk.</li>"
            "<li><strong>Night refund rate (2.72% vs 1.81% day):</strong> Audit late-night picking/packing to recover ~0.9 pp of GMV.</li>"
            "<li><strong>AI Judgment (M7):</strong> Caught 2,569 hidden cross-system duplicates and Week 16 novelty collapse that pooled stats hid.</li></ul></div>",
            unsafe_allow_html=True,
        )
    with b_r:
        st.markdown(
            '<div class="section-card"><h4>Bonus Analyses</h4>'
            "<ul><li><strong>Daytime halo (DiD):</strong> −0.0530 day orders/user (p = 0.089, NS) — no daytime habit halo or cannibalization.</li>"
            "<li><strong>4-week forecast (W17–W20):</strong> Linear trend (−51.6 ord/wk, R² = 0.705, p = 0.009) projects "
            "<strong>3,436 → 3,384 → 3,332 → 3,281</strong> night orders/week.</li></ul></div>",
            unsafe_allow_html=True,
        )
