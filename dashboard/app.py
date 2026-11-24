import os
import time
import random
import datetime
import sqlite3
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Retail Analytics & Real-Time Intelligence",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0.1rem;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #64748B;
        margin-bottom: 1.2rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border-radius: 8px;
        padding: 0.9rem;
        border: 1px solid #E2E8F0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .metric-title {
        color: #64748B;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-value {
        color: #0F172A;
        font-size: 1.5rem;
        font-weight: 700;
    }
    .live-badge {
        background-color: #EF4444;
        color: white;
        padding: 3px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 700;
        animation: blinker 1.5s linear infinite;
    }
    @keyframes blinker {
        50% { opacity: 0.3; }
    }
</style>
""", unsafe_allow_html=True)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "retail_database.db")
CLEANED_CSV = os.path.join(BASE_DIR, "data", "cleaned", "online_retail_cleaned.csv")
RFM_CSV = os.path.join(BASE_DIR, "data", "cleaned", "customer_rfm_segments.csv")

@st.cache_data
def load_data():
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        df_trans = pd.read_sql_query("SELECT * FROM transactions", conn)
        df_rfm = pd.read_sql_query("SELECT * FROM customer_rfm", conn)
        conn.close()
    else:
        df_trans = pd.read_csv(CLEANED_CSV)
        df_rfm = pd.read_csv(RFM_CSV)
    df_trans["InvoiceDate"] = pd.to_datetime(df_trans["InvoiceDate"])
    return df_trans, df_rfm

df_trans, df_rfm = load_data()

# Initialize session state for real-time live feed
if "live_feed" not in st.session_state:
    st.session_state.live_feed = []
if "live_revenue" not in st.session_state:
    st.session_state.live_revenue = float(df_trans["Revenue"].sum())
if "live_orders" not in st.session_state:
    st.session_state.live_orders = int(df_trans["InvoiceNo"].nunique())

# Sidebar controls
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/3081/3081840.png", width=50)
st.sidebar.title("Operational Controls")

app_mode = st.sidebar.radio(
    "Choose Operating Mode:",
    ["📊 Historical BI Dashboard", "🔴 Live Real-Time POS Stream"]
)

if app_mode == "📊 Historical BI Dashboard":
    st.sidebar.markdown("---")
    st.sidebar.subheader("Filter Historical Data")
    
    years = sorted(list(df_trans["Year"].unique()))
    selected_years = st.sidebar.multiselect("Select Year", options=years, default=years)
    
    categories = sorted(list(df_trans["Category"].unique()))
    selected_categories = st.sidebar.multiselect("Select Category", options=categories, default=categories)
    
    top_countries = list(df_trans.groupby("Country")["Revenue"].sum().nlargest(10).index)
    selected_countries = st.sidebar.multiselect("Select Countries", options=sorted(list(df_trans["Country"].unique())), default=top_countries)
    
    filtered_df = df_trans[
        (df_trans["Year"].isin(selected_years)) &
        (df_trans["Category"].isin(selected_categories)) &
        (df_trans["Country"].isin(selected_countries))
    ]
    
    st.markdown('<div class="main-header">🛍️ Retail Sales & Customer Analytics Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Executive performance cockpit tracking revenue velocity, product performance, and RFM customer segmentation.</div>', unsafe_allow_html=True)
    
    # 5 KPI Cards
    k1, k2, k3, k4, k5 = st.columns(5)
    tot_rev = filtered_df["Revenue"].sum()
    tot_profit = filtered_df["Profit"].sum()
    margin_pct = (tot_profit / tot_rev * 100) if tot_rev > 0 else 0
    tot_orders = filtered_df["InvoiceNo"].nunique()
    tot_custs = filtered_df["CustomerID"].nunique()
    aov_val = (tot_rev / tot_orders) if tot_orders > 0 else 0
    
    with k1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Total Revenue</div><div class="metric-value">£{tot_rev:,.0f}</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Gross Profit</div><div class="metric-value">£{tot_profit:,.0f} <span style="font-size:0.75rem; color:#10B981;">({margin_pct:.1f}%)</span></div></div>', unsafe_allow_html=True)
    with k3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Total Orders</div><div class="metric-value">{tot_orders:,}</div></div>', unsafe_allow_html=True)
    with k4:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Active Customers</div><div class="metric-value">{tot_custs:,}</div></div>', unsafe_allow_html=True)
    with k5:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Avg Order Value (AOV)</div><div class="metric-value">£{aov_val:,.1f}</div></div>', unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    t1, t2, t3, t4 = st.tabs(["📈 Sales Trajectory", "📦 Best-Selling SKUs", "👥 Customer RFM Tiers", "🌍 Global Revenue"])
    
    with t1:
        st.subheader("Monthly Revenue & Gross Profit Performance")
        monthly = filtered_df.groupby("YearMonth").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum")).reset_index()
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(x=monthly["YearMonth"], y=monthly["Revenue"], name="Revenue (£)", mode="lines+markers", line=dict(color="#2563EB", width=3)))
        fig_trend.add_trace(go.Bar(x=monthly["YearMonth"], y=monthly["Profit"], name="Profit (£)", marker_color="#93C5FD", opacity=0.6))
        fig_trend.update_layout(hovermode="x unified", margin=dict(l=10, r=10, t=25, b=10))
        st.plotly_chart(fig_trend, use_container_width=True)
        st.info("💡 **Key Finding**: November represents the annual revenue peak (£1.13M), representing 156% growth over the January baseline.")

    with t2:
        col_p1, col_p2 = st.columns([3, 2])
        with col_p1:
            st.subheader("Top 10 Revenue Generating SKUs")
            top_skus = filtered_df.groupby(["StockCode", "Description"])["Revenue"].sum().nlargest(10).reset_index()
            fig_prod = px.bar(top_skus, x="Revenue", y="Description", orientation="h", color="Revenue", color_continuous_scale="Blues")
            fig_prod.update_layout(yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=25, b=10))
            st.plotly_chart(fig_prod, use_container_width=True)
        with col_p2:
            st.subheader("Category Revenue Share")
            cat_share = filtered_df.groupby("Category")["Revenue"].sum().reset_index()
            fig_cat = px.pie(cat_share, values="Revenue", names="Category", hole=0.45)
            fig_cat.update_layout(margin=dict(l=10, r=10, t=25, b=10))
            st.plotly_chart(fig_cat, use_container_width=True)

    with t3:
        st.subheader("Customer Value Segmentation (RFM Framework)")
        rfm_summary = df_rfm.groupby("Segment").agg(Customers=("CustomerID", "count"), TotalSpend=("Monetary", "sum")).reset_index()
        rfm_summary["RevenueShare"] = (rfm_summary["TotalSpend"] / df_rfm["Monetary"].sum()) * 100
        col_r1, col_r2 = st.columns([3, 2])
        with col_r1:
            fig_rfm = px.bar(rfm_summary.sort_values(by="TotalSpend", ascending=False), x="Segment", y="TotalSpend", color="Segment", text="RevenueShare")
            fig_rfm.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            fig_rfm.update_layout(showlegend=False, margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(fig_rfm, use_container_width=True)
        with col_r2:
            st.markdown("""
            #### Strategic Actions:
            - 🌟 **Champions (68.0% rev)**: 1,119 VIP accounts ordering every 13 days. *Action: VIP concierge service.*
            - ⚠️ **At-Risk VIPs (9.5% rev)**: 656 accounts inactive for 150+ days (£810k historical spend). *Action: Automated win-back campaign.*
            """)

    with t4:
        st.subheader("Geographic Market Distribution")
        geo = filtered_df.groupby("Country").agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique")).reset_index()
        geo["AOV"] = geo["Revenue"] / geo["Orders"]
        fig_geo = px.bar(geo.sort_values(by="Revenue", ascending=False).head(10), x="Country", y="Revenue", color="AOV", color_continuous_scale="Viridis")
        st.plotly_chart(fig_geo, use_container_width=True)

else:
    # LIVE REAL-TIME POS STREAMING MODE
    st.markdown('<div class="main-header">🔴 Live Real-Time Transaction Engine <span class="live-badge">LIVE STREAM</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Simulating high-throughput retail checkout events in real-time, streaming into the analytical warehouse.</div>', unsafe_allow_html=True)

    st.sidebar.markdown("---")
    st.sidebar.subheader("Live Stream Simulator Settings")
    stream_active = st.sidebar.toggle("⚡ Enable Live Streaming", value=False)
    stream_speed = st.sidebar.slider("Stream Speed (Seconds per event)", min_value=1.0, max_value=5.0, value=2.0, step=0.5)
    
    # Live Metric Placeholders
    live_col1, live_col2, live_col3, live_col4 = st.columns(4)
    metric_rev = live_col1.empty()
    metric_ord = live_col2.empty()
    metric_rate = live_col3.empty()
    metric_alert = live_col4.empty()

    metric_rev.markdown(f'<div class="metric-card"><div class="metric-title">Live Revenue</div><div class="metric-value">£{st.session_state.live_revenue:,.2f}</div></div>', unsafe_allow_html=True)
    metric_ord.markdown(f'<div class="metric-card"><div class="metric-title">Total Orders Streamed</div><div class="metric-value">{st.session_state.live_orders:,}</div></div>', unsafe_allow_html=True)
    metric_rate.markdown(f'<div class="metric-card"><div class="metric-title">Stream Status</div><div class="metric-value" style="color:{"#10B981" if stream_active else "#64748B"};">{"🟢 RUNNING" if stream_active else "⏸️ PAUSED"}</div></div>', unsafe_allow_html=True)
    metric_alert.markdown(f'<div class="metric-card"><div class="metric-title">Anomaly Detection</div><div class="metric-value" style="color:#10B981;">0 Anomalies</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("⚡ Live Incoming POS Transaction Stream")
    stream_placeholder = st.empty()

    # Pre-select representative catalogue sample for realistic live simulation
    sample_products = df_trans[["StockCode", "Description", "Category", "UnitPrice"]].drop_duplicates().sample(n=100, random_state=42).to_dict("records")
    sample_countries = ["United Kingdom", "United Kingdom", "United Kingdom", "Germany", "France", "Netherlands", "EIRE", "Australia"]

    if stream_active:
        for _ in range(10): # stream 10 batches on active loop
            prod = random.choice(sample_products)
            qty = random.choices([1, 2, 4, 6, 12, 24, 48, 120], weights=[35, 25, 15, 10, 8, 4, 2, 1])[0]
            unit_price = prod["UnitPrice"]
            order_revenue = round(qty * unit_price, 2)
            country = random.choice(sample_countries)
            cust_id = random.randint(12350, 18280)
            now_str = datetime.datetime.now().strftime("%H:%M:%S")

            st.session_state.live_revenue += order_revenue
            st.session_state.live_orders += 1

            new_event = {
                "Timestamp": now_str,
                "InvoiceNo": f"LIV-{random.randint(100000, 999999)}",
                "CustomerID": cust_id,
                "Description": prod["Description"][:35],
                "Category": prod["Category"],
                "Qty": qty,
                "UnitPrice": f"£{unit_price:.2f}",
                "Amount": f"£{order_revenue:.2f}",
                "Country": country
            }
            st.session_state.live_feed.insert(0, new_event)
            if len(st.session_state.live_feed) > 15:
                st.session_state.live_feed.pop()

            # Update metrics live
            metric_rev.markdown(f'<div class="metric-card"><div class="metric-title">Live Revenue</div><div class="metric-value">£{st.session_state.live_revenue:,.2f}</div></div>', unsafe_allow_html=True)
            metric_ord.markdown(f'<div class="metric-card"><div class="metric-title">Total Orders Streamed</div><div class="metric-value">{st.session_state.live_orders:,}</div></div>', unsafe_allow_html=True)
            
            # Anomaly alert for large orders
            if order_revenue > 200:
                metric_alert.markdown(f'<div class="metric-card"><div class="metric-title">Anomaly Detection</div><div class="metric-value" style="color:#EF4444;">🚨 VIP £{order_revenue:.0f}</div></div>', unsafe_allow_html=True)
            
            # Render live table
            live_df = pd.DataFrame(st.session_state.live_feed)
            stream_placeholder.dataframe(live_df, use_container_width=True, hide_index=True)
            time.sleep(stream_speed)
    else:
        if st.session_state.live_feed:
            stream_placeholder.dataframe(pd.DataFrame(st.session_state.live_feed), use_container_width=True, hide_index=True)
        else:
            stream_placeholder.info("Click '⚡ Enable Live Streaming' in the left sidebar to start streaming transactions in real time.")

st.markdown("---")
st.markdown('<div style="text-align:center; color:#94A3B8; font-size:0.85rem;">Retail Sales & Customer Analytics | Enterprise Real-Time & Historical Data Pipeline</div>', unsafe_allow_html=True)
