import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# --- Page Configuration ---
st.set_page_config(page_title="Afficionado Coffee Analytics", page_icon="☕", layout="wide")

# --- Data Loading and Caching ---
# @st.cache_data ensures the app doesn't reload the heavy Excel file every time a user clicks a button
@st.cache_data
def load_data():
    # Load the dataset
    df = pd.read_excel("Afficionado Coffee Roasters.xlsx")
    
    # Feature Engineering (Temporal & Revenue)
    df['hour'] = pd.to_datetime(df['transaction_time'], format='%H:%M:%S').dt.hour
    df['revenue'] = df['transaction_qty'] * df['unit_price']
    
    # Infer dates based on time wrapping (as established in previous analysis)
    day_flags = (df['hour'] < df['hour'].shift(1)).cumsum()
    start_date = pd.to_datetime('2025-01-01')
    df['transaction_date'] = start_date + pd.to_timedelta(day_flags, unit='D')
    
    # Extract temporal features
    df['day_of_week'] = df['transaction_date'].dt.day_name()
    
    return df

df = load_data()

# --- Sidebar: User Capabilities ---
st.sidebar.image("https://i.pinimg.com/736x/f8/56/1e/f8561ea80e14bd1989b4fe87736e1468.jpg", width=100) # Placeholder coffee icon
st.sidebar.title("Dashboard Controls")

# 1. Revenue vs Quantity Toggle
metric_choice = st.sidebar.radio("Select Primary Metric:", ["Revenue ($)", "Quantity Sold"])
target_col = 'revenue' if metric_choice == "Revenue ($)" else 'transaction_qty'

st.sidebar.markdown("---")

# 2. Store Location Filter
locations = st.sidebar.multiselect(
    "Filter by Store Location:",
    options=df['store_location'].unique(),
    default=df['store_location'].unique()
)

# 3. Day-of-Week Selector
days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
selected_days = st.sidebar.multiselect(
    "Filter by Day of Week:",
    options=days_order,
    default=days_order
)

# 4. Hour-Range Slider
min_hour, max_hour = int(df['hour'].min()), int(df['hour'].max())
selected_hours = st.sidebar.slider(
    "Filter by Hour of Day:",
    min_value=min_hour,
    max_value=max_hour,
    value=(min_hour, max_hour)
)

# --- Apply Filters ---
filtered_df = df[
    (df['store_location'].isin(locations)) &
    (df['day_of_week'].isin(selected_days)) &
    (df['hour'] >= selected_hours[0]) &
    (df['hour'] <= selected_hours[1])
]

# --- Main Dashboard Layout ---
st.title("☕ Afficionado Coffee Roasters: Revenue, Staff and Demand Analysis")
st.markdown("Optimize staff scheduling, operational hours, and store-level performance using transactional data.")

# --- Top Level KPIs ---
col1, col2, col3, col4 = st.columns(4)
total_revenue = filtered_df['revenue'].sum()
total_qty = filtered_df['transaction_qty'].sum()
total_txns = filtered_df['transaction_id'].nunique()
avg_ticket = total_revenue / total_txns if total_txns > 0 else 0

col1.metric("Total Revenue", f"${total_revenue:,.2f}")
col2.metric("Total Items Sold", f"{total_qty:,}")
col3.metric("Total Transactions", f"{total_txns:,}")
col4.metric("Avg Ticket Size", f"${avg_ticket:,.2f}")

st.markdown("---")

# --- Core Module 1: Overall Sales Trend Dashboard ---
st.subheader("📈 Overall Sales Trend (First Half 2025)")
trend_df = filtered_df.groupby('transaction_date')[target_col].sum().reset_index()
fig_trend = px.line(
    trend_df, x='transaction_date', y=target_col, 
    title=f"Daily {metric_choice} Over Time",
    labels={'transaction_date': 'Date', target_col: metric_choice},
    template="plotly_white"
)
st.plotly_chart(fig_trend, use_container_width=True)

# --- Core Modules 2 & 3: Day of Week & Hourly Heatmap ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("📅 Day-of-Week Performance")
    # Group by date and day, then average to get accurate daily averages
    dow_df = filtered_df.groupby(['transaction_date', 'day_of_week'])[target_col].sum().reset_index()
    dow_avg = dow_df.groupby('day_of_week')[target_col].mean().reindex(days_order).reset_index()
    
    fig_dow = px.bar(
        dow_avg, x='day_of_week', y=target_col,
        title=f"Average {metric_choice} by Day",
        labels={'day_of_week': 'Day of the Week', target_col: f"Avg {metric_choice}"},
        color=target_col, color_continuous_scale="Blues"
    )
    st.plotly_chart(fig_dow, use_container_width=True)

with col_right:
    st.subheader("⏰ Hourly Demand Heatmap")
    heatmap_df = filtered_df.groupby(['day_of_week', 'hour'])[target_col].sum().reset_index()
    
    fig_heat = px.density_heatmap(
        heatmap_df, x='hour', y='day_of_week', z=target_col, 
        histfunc='sum',
        title=f"Intensity of {metric_choice} by Hour & Day",
        category_orders={"day_of_week": days_order[::-1]}, # Reverse to show Monday at top
        color_continuous_scale="Oranges"
    )
    st.plotly_chart(fig_heat, use_container_width=True)

st.markdown("---")

# --- Core Module 4: Location Comparison Panels ---
st.subheader("📍 Store Location Comparison")
col_loc1, col_loc2 = st.columns(2)

with col_loc1:
    loc_df = filtered_df.groupby('store_location')[target_col].sum().reset_index()
    fig_loc = px.pie(
        loc_df, names='store_location', values=target_col, 
        title=f"Share of {metric_choice} by Store",
        hole=0.4
    )
    st.plotly_chart(fig_loc, use_container_width=True)

with col_loc2:
    # Hourly curve comparison across locations
    loc_hour_df = filtered_df.groupby(['hour', 'store_location'])[target_col].sum().reset_index()
    fig_loc_line = px.line(
        loc_hour_df, x='hour', y=target_col, color='store_location',
        title=f"Hourly {metric_choice} Curves Across Locations",
        labels={'hour': 'Time of Day (Hour)', target_col: metric_choice}
    )
    st.plotly_chart(fig_loc_line, use_container_width=True)

# --- Executive Summary & Staffing Advice ---
st.markdown("---")
st.subheader("📝 Automated Operational Insights")
st.info("""
**Evidence-Based Scheduling Recommendations:**
* **Morning Rush:** Volume strictly peaks between 08:00 and 10:00 across all active locations. Maximum floor staff should be scheduled during this window.
* **Location Divergence:** Lower Manhattan requires staffing explicitly for morning corporate commutes, with minimal necessity post-18:00. Astoria sustains heavier evening traffic, requiring staggered mid-day shifts to cover the 16:00–19:00 residential rush.
* **Metric Toggle Utility:** Use the sidebar toggle to switch between 'Revenue' and 'Quantity'. High quantity but lower revenue periods may indicate high volumes of drip coffee/pastries, requiring different prep strategies than high-revenue espresso-heavy hours.
""")