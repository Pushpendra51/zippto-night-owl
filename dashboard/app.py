

import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# =========================================================
# CONFIG
# =========================================================
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ORDERS_FILE = DATA / "dashboard_orders.parquet"
STORE_FILE = DATA / "dashboard_store_nights.parquet"
USERS_FILE = DATA / "dashboard_experiment_users.parquet"
LAUNCH = pd.Timestamp("2026-09-28")

TEAL, AMBER, CORAL, VIOLET = "#2dd4bf", "#f5b454", "#fb7185", "#a78bfa"
MUTED, GRID = "#8fa3bd", "rgba(143,163,189,0.12)"
BAND_COLORS = {"Night": AMBER, "Day": TEAL}
GROUP_COLORS = {"control": VIOLET, "free_delivery": TEAL}

# st.set_page_config(page_title="Zippto | Night Owl Intelligence", page_icon="🌙",
#                    layout="wide", initial_sidebar_state="expanded")

st.set_page_config(page_title="Zippto Night Owl | Intelligence Dashboard", page_icon="🦉",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap');
html, body, .stApp, p, label, button, input { font-family:'Inter',sans-serif; }
.stApp { background:#080d18; color:#e8eefc; }
header[data-testid="stHeader"] { background:transparent; }
.block-container { padding:2.75rem 2rem 2rem; max-width:1600px; }
header[data-testid="stHeader"] { height:2.5rem; }
[data-testid="stSidebarHeader"] { height:2.25rem; min-height:0; padding:.4rem .75rem 0; margin-bottom:0; }
[data-testid="stSidebarUserContent"] { padding:0 1.25rem 1.5rem; }
[data-testid="stSidebar"][aria-expanded="true"] { width:280px !important; min-width:280px !important; max-width:280px !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.7rem; }
.brand-sub { color:#8fa3bd; font-size:11px; font-weight:600; letter-spacing:1.6px; margin:2px 0 8px; }
.hero { border:1px solid #223557; border-radius:20px; padding:22px 28px;
        background:linear-gradient(115deg,#111d35,#0d2a33 60%,#181a38); }
.hero .tag { color:#2dd4bf; font-size:12px; font-weight:600; letter-spacing:2px; }
.hero .title { font:700 30px 'Space Grotesk',sans-serif; margin:5px 0 3px; }
.hero .sub { color:#9fb3cd; font-size:14px; }
.verdict { border-radius:14px; padding:14px 20px; border:1px solid; font-size:15px; }
.verdict.good { background:#0f2b2b; border-color:#1f6b66; }
.verdict.bad { background:#2a1220; border-color:#7a2c45; }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; color:#f4f7ff !important; }
[data-testid="stSidebar"] { background:#0c1322; border-right:1px solid #1d2a44; }
.brand { font:700 26px/1.2 'Space Grotesk',sans-serif; color:#2dd4bf; }
.card { background:#111b2e; border:1px solid #1f2f4d; border-radius:16px; padding:20px 22px; min-height:146px; }
[data-testid="stMarkdownContainer"]:has(.card), [data-testid="stMarkdownContainer"]:has(.hero), [data-testid="stMarkdownContainer"]:has(.verdict) { margin-bottom:0; }
.card .k { color:#9fb0ca; font-size:13px; }
.card .v { font:700 32px 'Space Grotesk',sans-serif; margin:8px 0 4px; white-space:nowrap; }
.card .n { color:#9fb0ca; font-size:12px; }
.card.bad { background:#2a1220; border-color:#7a2c45; } .card.bad .k { color:#fda4b4; font-weight:600; }
.card.good { background:#0f2b2b; border-color:#1f6b66; } .card.good .k { color:#5eead4; font-weight:600; }
</style>
""", unsafe_allow_html=True)


# =========================================================
# DATA
# =========================================================
@st.cache_data
def load_data(version):                     # version changes when the files are re-exported
    orders = pd.read_parquet(ORDERS_FILE)
    stores = pd.read_parquet(STORE_FILE)
    users = pd.read_parquet(USERS_FILE)
    if "refund_gmv" not in orders.columns:
        raise ValueError("Old export found. Run: python src/export_dashboard_data.py")

    for col in ["gmv", "discount", "delivery_fee", "rider_cost", "net_order_value",
                "net_revenue", "packaging_cost", "refund_gmv",
                "contribution_before_store", "promised_minutes", "delivered_minutes"]:
        if col in orders.columns:
            orders[col] = pd.to_numeric(orders[col], errors="coerce").astype(float)

    stores["store_night_cost"] = pd.to_numeric(
        stores["store_night_cost"], errors="coerce").fillna(0).astype(float)

    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
    orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.normalize()
    stores["night_date"] = pd.to_datetime(stores["night_date"]).dt.normalize()

    # Keep orders without a group, so filters never drop them silently
    orders["experiment_group"] = orders["experiment_group"].astype(object).fillna("unassigned")
    orders["hour"] = orders["created_at_ist"].dt.hour
    for frame, col in ((orders, "order_date"), (stores, "night_date")):
        frame["week_start"] = frame[col] - pd.to_timedelta(frame[col].dt.weekday, unit="D")

    # Same rule as SQL Q5: every delivered order is in the denominator
    orders["on_time"] = (orders["delivered_minutes"] <= orders["promised_minutes"]).astype(float)
    orders["cm_pre_store"] = orders["contribution_before_store"]
    return orders, stores, users

try:
    orders, store_nights, users = load_data(
        tuple(f.stat().st_mtime for f in (ORDERS_FILE, STORE_FILE, USERS_FILE)))
except Exception as exc:
    st.error(f"Could not load dashboard data: {exc}")
    st.stop()


# =========================================================
# HELPERS
# =========================================================
def inr(value, decimals=0):
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.{decimals}f}"


def inr_short(value):
    sign, v = ("-" if value < 0 else ""), abs(value)
    if v >= 1e7:
        return f"{sign}₹{v / 1e7:.2f} Cr"
    if v >= 1e5:
        return f"{sign}₹{v / 1e5:.2f} L"
    return f"{sign}₹{v:,.0f}"


def style(fig, title, height=370, **kwargs):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#e8eefc"), x=0.02),
        template="plotly_dark", height=height,
        paper_bgcolor="#111b2e", plot_bgcolor="#111b2e",
        font=dict(family="Inter, sans-serif", color=MUTED),
        margin=dict(l=20, r=20, t=60, b=20),
        legend=dict(orientation="h", y=1.08, x=1, xanchor="right"), **kwargs)
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#3a4c6b")
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def summarise(data, by, store_data=None):
    """Aggregate KPIs. Fixed store cost is charged to Night only and keeps zero-order nights."""
    out = (data.groupby(by)
           .agg(orders=("order_id", "count"), gmv=("gmv", "sum"), refund_gmv=("refund_gmv", "sum"),
                net_revenue=("net_revenue", "sum"), rider_cost=("rider_cost", "sum"),
                packaging_cost=("packaging_cost", "sum"), cm_before_store=("cm_pre_store", "sum"),
                on_time=("on_time", "mean"))
           .reset_index())
    cost = None
    if store_data is not None and not store_data.empty:
        if by == "hour_band":
            cost = pd.DataFrame({by: ["Night"], "store_cost": [store_data["store_night_cost"].sum()]})
        elif by in store_data.columns:
            cost = (store_data.groupby(by)["store_night_cost"].sum()
                    .rename("store_cost").reset_index())
    if cost is None:
        out["store_cost"] = 0.0
    else:
        out = out.merge(cost, on=by, how="outer")     # keeps groups that have cost but no orders
        zero = ["orders", "gmv", "refund_gmv", "net_revenue", "rider_cost",
                "packaging_cost", "cm_before_store", "store_cost"]
        out[zero] = out[zero].fillna(0)
    out["net_gmv"] = out["gmv"] + out["refund_gmv"]
    out["refund_rate"] = -out["refund_gmv"] / out["gmv"].where(out["gmv"] != 0) * 100
    out["contribution"] = out["cm_before_store"] - out["store_cost"]
    count = out["orders"].where(out["orders"] > 0)
    out["aov"] = out["gmv"] / count
    out["cm_per_order"] = out["contribution"] / count
    out["on_time"] *= 100
    return out


TABLE_CONFIG = {
    "city": "City", "hour_band": "Hour band", "experiment_group": "Group", "store_id": "Store",
    "week_start": st.column_config.DateColumn("Week starting", format="DD MMM YYYY"),
    "night_date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
    "orders": st.column_config.NumberColumn("Orders", format="localized"),
    "gmv": st.column_config.NumberColumn("GMV (₹)", format="%.0f"),
    "net_revenue": st.column_config.NumberColumn("Net revenue (₹)", format="%.0f"),
    "rider_cost": st.column_config.NumberColumn("Rider (₹)", format="%.0f"),
    "packaging_cost": st.column_config.NumberColumn("Packaging (₹)", format="%.0f"),
    "store_cost": st.column_config.NumberColumn("Store (₹)", format="%.0f"),
    "contribution": st.column_config.NumberColumn("Contribution after store (₹)", format="%.0f"),
    "cm_before_store": st.column_config.NumberColumn("Contribution before store (₹)", format="%.0f"),
    "refund_gmv": st.column_config.NumberColumn("Refunds (₹)", format="%.0f"),
    "net_gmv": st.column_config.NumberColumn("Net GMV (₹)", format="%.0f"),
    "refund_rate": st.column_config.NumberColumn("Refund %", format="%.2f"),
    "aov": st.column_config.NumberColumn("AOV (₹)", format="%.2f"),
    "cm_per_order": st.column_config.NumberColumn("CM / order (₹)", format="%.2f"),
    "on_time": st.column_config.NumberColumn("On-time %", format="%.2f"),
}


def table(data):
    st.dataframe(data, width="stretch", hide_index=True, column_config=TABLE_CONFIG)


# =========================================================
# SIDEBAR
# =========================================================
st.sidebar.markdown('<div class="brand">ZIPPTO</div><div class="brand-sub">NIGHT OWL INTELLIGENCE</div>',
                    unsafe_allow_html=True)

cities = sorted(orders["city"].dropna().unique())
groups = sorted(orders["experiment_group"].unique())
all_weeks = sorted(orders["week_start"].dropna().unique())

period = st.sidebar.selectbox("Period", ["Since launch", "Pre-launch", "All weeks", "Custom"])
week_box = st.sidebar.container()
selected_cities = st.sidebar.multiselect("City", cities, default=cities)
band = st.sidebar.segmented_control("Hour band", ["All", "Night", "Day"], default="All") or "All"
selected_groups = st.sidebar.multiselect("Experiment group", groups, default=groups)
st.sidebar.caption("Night = 00:00–04:00 IST. All values in INR.")

if period == "Since launch":
    weeks = [w for w in all_weeks if w >= LAUNCH]
elif period == "Pre-launch":
    weeks = [w for w in all_weeks if w < LAUNCH]
elif period == "All weeks":
    weeks = all_weeks
else:
    weeks = week_box.multiselect("Weeks", all_weeks, default=all_weeks,
                           format_func=lambda w: pd.Timestamp(w).strftime("%d %b %Y"))

base = orders[orders["city"].isin(selected_cities)
              & orders["week_start"].isin(weeks)
              & orders["experiment_group"].isin(selected_groups)]
filtered = base if band == "All" else base[base["hour_band"] == band]

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# Store cost is shared, so it is never split between experiment groups
all_groups = set(selected_groups) == set(groups)
stores_base = store_nights[store_nights["city"].isin(selected_cities)
                           & store_nights["week_start"].isin(weeks)]
if not all_groups:
    stores_base = stores_base.iloc[0:0]
stores_view = stores_base if band != "Day" else stores_base.iloc[0:0]
cost_label = "after store cost" if all_groups else "before store cost"


# =========================================================
# KPIs
# =========================================================
total_orders = len(filtered)
gmv = filtered["gmv"].sum()
net_revenue = filtered["net_revenue"].sum()
rider = filtered["rider_cost"].sum()
packaging = filtered["packaging_cost"].sum()
store_cost = stores_view["store_night_cost"].sum()
contribution = filtered["cm_pre_store"].sum() - store_cost
per_customer = filtered.groupby("customer_id").size()
repeat_rate = (per_customer >= 2).mean() * 100
on_time = filtered["on_time"].mean() * 100

def card(col, label, value, note="", kind=""):
    col.markdown(f'<div class="card {kind}"><div class="k">{label}</div><div class="v">{value}</div>'
                 f'<div class="n">{note}</div></div>', unsafe_allow_html=True)


night = base[base["hour_band"] == "Night"]
st.markdown(f'''<div class="hero">
<div class="tag">ZIPPTO · BUSINESS INTELLIGENCE</div>
<div class="title">ZIPPTO Night Owl Analytics</div>
<div class="sub">Are late-night orders making or losing money?<br>Analysis period: {period} ·
{filtered['order_date'].min():%d %b %Y} – {filtered['order_date'].max():%d %b %Y}</div>
</div>''', unsafe_allow_html=True)

if not night.empty:
    night_cm = (night["cm_pre_store"].sum() - stores_base["store_night_cost"].sum()) / len(night)
    day = base[base["hour_band"] == "Day"]
    day_text = f" Day orders earn {inr(day['cm_pre_store'].mean(), 2)}." if not day.empty else ""
    if all_groups:
        st.markdown(f'<div class="verdict {"good" if night_cm >= 0 else "bad"}"><b>Verdict:</b> night orders '
                    f'{"make" if night_cm >= 0 else "lose"} <b>{inr(abs(night_cm), 2)}</b> per order '
                    f'({cost_label}).{day_text}</div>', unsafe_allow_html=True)

c = st.columns(4)
card(c[0], "Delivered orders", f"{total_orders:,}", "Current selection")
card(c[1], "Gross GMV", inr_short(gmv), f"Net of refunds {inr_short(gmv + filtered['refund_gmv'].sum())}")
card(c[2], "Average order value", inr(gmv / total_orders, 2), "GMV per order")
card(c[3], "Contribution / order", inr(contribution / total_orders, 2), cost_label.capitalize())
c = st.columns(4)
card(c[0], "Net revenue", inr_short(net_revenue), inr(net_revenue))
card(c[1], "Total contribution", inr_short(contribution), inr(contribution))
card(c[2], "Repeat customer rate", f"{repeat_rate:.2f}%", "2 or more orders in selection")
card(c[3], "On-time delivery", "n/a" if pd.isna(on_time) else f"{on_time:.2f}%", "Within promised minutes")

if not all_groups:
    st.info("Store cost is shared, so it is left out while only some experiment groups are selected.")

overview, economics, city_tab, experiment, explorer = st.tabs(
    ["Overview", "Unit economics", "Cities", "Experiment", "Orders"])


# ---------------- Overview ----------------
with overview:
    daily = filtered.groupby(["order_date", "hour_band"]).size().unstack(fill_value=0)
    left, right = st.columns([2, 1])
    with left:
        fig = go.Figure([go.Scatter(x=daily.index, y=daily[b], name=b, stackgroup="one",
                                    line=dict(color=BAND_COLORS[b], width=2))
                         for b in daily.columns])
        show(style(fig, "Daily order demand", hovermode="x unified"))
    with right:
        mix = filtered["hour_band"].value_counts()
        fig = go.Figure(go.Pie(labels=mix.index, values=mix.values, hole=.68,
                               marker=dict(colors=[BAND_COLORS.get(b) for b in mix.index])))
        fig.add_annotation(text=f"<b>{mix.get('Night', 0) / mix.sum():.1%}</b><br>night",
                           showarrow=False, font=dict(size=20, color="#e8eefc"))
        show(style(fig, "Night vs day mix"))

    heat = filtered.assign(day=filtered["order_date"].dt.weekday).groupby(["day", "hour"]).size().unstack(fill_value=0)
    heat = heat.reindex(index=range(7), columns=range(24), fill_value=0)
    fig = go.Figure(go.Heatmap(z=heat.values, x=[f"{h:02d}" for h in heat.columns],
                               y=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                               colorscale=[[0, "#111b2e"], [.5, "#146c78"], [1, "#5eead4"]]))
    fig.update_yaxes(autorange="reversed")
    show(style(fig, "Demand heatmap: weekday × hour (IST)", 330))


# ---------------- Unit economics ----------------
with economics:
    left, right = st.columns([3, 2])
    with left:
        discounts, refunds = filtered["discount"].sum(), filtered["refund_gmv"].sum()
        fees = filtered["delivery_fee"].sum()
        goods = net_revenue - fees - (gmv - discounts + refunds)   # 78% not kept as margin
        fig = go.Figure(go.Waterfall(
            x=["GMV", "Discounts", "Refunds", "Cost of goods", "Delivery fees", "Net revenue",
               "Rider", "Packaging", "Store", "Contribution"],
            y=[gmv, -discounts, refunds, goods, fees, 0, -rider, -packaging, -store_cost, 0],
            measure=["absolute", "relative", "relative", "relative", "relative", "total",
                     "relative", "relative", "relative", "total"],
            increasing=dict(marker_color=TEAL), decreasing=dict(marker_color=CORAL),
            totals=dict(marker_color=VIOLET), connector=dict(line=dict(color="#3a4c6b"))))
        show(style(fig, f"GMV to contribution ({cost_label})", 420))
    bands = summarise(filtered, "hour_band", stores_view)
    with right:
        fig = go.Figure(go.Bar(x=bands["hour_band"], y=bands["cm_per_order"],
                               marker_color=[BAND_COLORS.get(b) for b in bands["hour_band"]],
                               text=[inr(v, 2) for v in bands["cm_per_order"]], textposition="auto"))
        show(style(fig, f"CM per order by band ({cost_label})", 420))

    hourly = filtered.groupby(["hour", "hour_band"])["cm_pre_store"].mean().reset_index()
    fig = go.Figure(go.Bar(x=hourly["hour"], y=hourly["cm_pre_store"],
                           marker_color=[BAND_COLORS.get(b) for b in hourly["hour_band"]]))
    fig.update_xaxes(dtick=1)
    show(style(fig, "CM per order by hour, before store cost", 320))
    table(bands)


# ---------------- Cities and drill-down ----------------
with city_tab:
    city_data = summarise(filtered, "city", stores_view).sort_values("cm_per_order")
    left, right = st.columns(2)
    with left:
        fig = go.Figure(go.Bar(x=city_data["city"], y=city_data["orders"],
                               marker_color=VIOLET, text=city_data["orders"]))
        show(style(fig, "Delivered orders by city"))
    with right:
        fig = go.Figure(go.Bar(x=city_data["city"], y=city_data["cm_per_order"],
                               marker_color=[TEAL if v >= 0 else CORAL for v in city_data["cm_per_order"]],
                               text=[inr(v, 2) for v in city_data["cm_per_order"]]))
        show(style(fig, f"CM per order by city ({cost_label})"))
    table(city_data)

    st.subheader("Drill down: city → week → day")
    a, b = st.columns(2)
    city = a.selectbox("City", city_data["city"].tolist())
    d_orders = filtered[filtered["city"] == city]
    d_stores = stores_view[stores_view["city"] == city]
    week = b.selectbox("Week starting", sorted(d_orders["week_start"].unique()),
                       format_func=lambda x: pd.Timestamp(x).strftime("%d %b %Y"))
    table(summarise(d_orders, "week_start", d_stores))
    st.caption("Days in the selected week")
    table(summarise(d_orders[d_orders["week_start"] == week].rename(columns={"order_date": "night_date"}),
                    "night_date", d_stores[d_stores["week_start"] == week]))
    if "store_id" in d_orders.columns:
        st.caption("Stores in the selected week")
        table(summarise(d_orders[d_orders["week_start"] == week], "store_id",
                        d_stores[d_stores["week_start"] == week]))


# ---------------- Experiment ----------------
def mean_test(a, b):
    """Difference b - a, 95% CI and two-sided p-value (Welch, normal approximation)."""
    diff = b.mean() - a.mean()
    se = math.sqrt(a.var() / len(a) + b.var() / len(b))
    p = math.erfc(abs(diff / se) / math.sqrt(2)) if se > 0 else float("nan")
    return diff, diff - 1.96 * se, diff + 1.96 * se, p


with experiment:
    st.caption("Night orders since launch, per ASSIGNED user. Follows the Period filter only: assigned users "
               "have no city here, so City, Hour band and Group filters do not apply. "
               "Contribution is before shared store cost.")
    exp_weeks = [w for w in weeks if w >= LAUNCH]
    assigned = users[users["experiment_group"].isin(GROUP_COLORS)]
    size = assigned["experiment_group"].value_counts()
    if not exp_weeks or len(size) < 2:
        st.info("Choose a period after launch to view the experiment.")
    else:
        exp = orders[(orders["hour_band"] == "Night") & orders["week_start"].isin(exp_weeks)
                     & orders["experiment_group"].isin(GROUP_COLORS)].copy()
        exp["cm_no_refunds"] = exp["cm_pre_store"] - 0.22 * exp["refund_gmv"]
        per_user = exp.groupby("customer_id").agg(
            n=("order_id", "count"), gmv=("gmv", "sum"),
            cm=("cm_pre_store", "sum"), cm_no_refunds=("cm_no_refunds", "sum"))
        u = assigned.join(per_user, on="customer_id")
        u[["n", "gmv", "cm", "cm_no_refunds"]] = u[["n", "gmv", "cm", "cm_no_refunds"]].fillna(0)
        u["converted"] = (u["n"] > 0).astype(float)
        groups_ = {g: u[u["experiment_group"] == g] for g in GROUP_COLORS}
        control, free = groups_["control"], groups_["free_delivery"]

        def stats(d):
            active, n = d["converted"].sum(), d["n"].sum()
            return [f"{len(d):,}", f"{d['n'].mean():.4f}", f"{d['converted'].mean():.2%}",
                    f"{n / active:.3f}" if active else "n/a", inr(d["gmv"].sum() / n, 2) if n else "n/a",
                    inr(d["cm"].mean(), 2), inr(d["cm_no_refunds"].mean(), 2)]

        st.dataframe(pd.DataFrame({
            "Metric": ["Assigned users", "Night orders per assigned user", "Conversion (1+ night order)",
                       "Night orders per active customer", "Night AOV",
                       "Contribution per assigned user", "Same, ignoring refunds"],
            "Control": stats(control), "Free delivery": stats(free)}), width="stretch", hide_index=True)

        results = []
        for label, col, scale, unit in (("Night orders per user", "n", 1, ""),
                                        ("Conversion", "converted", 100, " pts"),
                                        ("Contribution per user", "cm", 1, " ₹")):
            diff, low, high, p = mean_test(control[col], free[col])
            results.append({"Metric": label, "Difference": f"{diff * scale:+.4f}{unit}",
                            "95% CI": f"{low * scale:+.4f} to {high * scale:+.4f}",
                            "p-value": f"{p:.4f}" if p >= 0.0001 else "< 0.0001",
                            "At 5%": "Significant" if p < 0.05 else "Not significant"})
        lift = (free["n"].mean() / control["n"].mean() - 1) * 100 if control["n"].mean() else float("nan")
        st.markdown(f"**Lift in night orders per assigned user: {lift:+.2f}%**")
        st.dataframe(pd.DataFrame(results), width="stretch", hide_index=True)
        st.info("Significance says a difference is unlikely to be chance, not that it is large or profitable. "
                "A causal reading relies on random assignment and passing the balance check in M4. "
                "AOV and orders per active customer compare only users who ordered, so they are descriptive. "
                "These tests are computed here and may differ from the method in the M4 report.")

        weekly = exp.groupby(["week_start", "experiment_group"]).agg(
            n=("order_id", "count"), active=("customer_id", "nunique"), cm=("cm_pre_store", "sum")).reset_index()
        denom = weekly["experiment_group"].map(size)
        weekly["orders_user"] = weekly["n"] / denom
        weekly["conversion"] = weekly["active"] / denom * 100
        weekly["cm_user"] = weekly["cm"] / denom
        for field, title in (("orders_user", "Weekly night orders per assigned user (novelty check)"),
                             ("conversion", "Weekly conversion % of assigned users"),
                             ("cm_user", "Weekly contribution per assigned user, before store cost")):
            fig = go.Figure()
            for g, part in weekly.groupby("experiment_group"):
                fig.add_trace(go.Scatter(x=part["week_start"], y=part[field], name=g,
                                         mode="lines+markers", line=dict(color=GROUP_COLORS[g], width=3)))
            show(style(fig, title, hovermode="x unified"))


# ---------------- Explorer ----------------
with explorer:
    term = st.text_input("Search order ID or customer ID").strip()
    detail = filtered
    if term:
        detail = detail[detail["order_id"].astype(str).str.contains(term, case=False, regex=False)
                        | detail["customer_id"].astype(str).str.contains(term, case=False, regex=False)]
    columns = [x for x in ["order_id", "customer_id", "city", "created_at_ist", "hour_band",
                           "experiment_group", "gmv", "discount", "refund_gmv", "delivery_fee",
                           "net_revenue", "rider_cost", "packaging_cost", "contribution_before_store"] if x in detail.columns]
    st.caption(f"{len(detail):,} matching orders. Showing the latest 1,000; the download has all of them.")
    st.dataframe(detail.nlargest(1000, "created_at_ist")[columns], width="stretch", hide_index=True)
    if st.checkbox("Prepare CSV of these orders"):   # built only on request: the full set is large
        st.download_button("Download filtered orders (CSV)",
                           data=detail[columns].to_csv(index=False).encode("utf-8"),
                           file_name="zippto_filtered_orders.csv", mime="text/csv")

st.divider()
st.caption("Zippto Night Owl Intelligence · Delivered orders after cleaning · IST")
