import streamlit as st
import pandas as pd
from deltalake import DeltaTable

# --------------------------------------------------
# PAGE CONFIG + THEME
# --------------------------------------------------
st.set_page_config(
    page_title="Oman Electricity Market Dashboard",
    page_icon="⚡",
    layout="wide",
)

st.markdown("""
<style>
.block-container { padding-top: 2rem; }
h1, h2, h3 { color: #0A3D62; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------
@st.cache_data
def load_all_prices():
    dt = DeltaTable("data/cleaned/prices_all")
    df = dt.to_pandas()
    df["Timestamp"] = pd.to_datetime(df["Timestamp"])
    return df

df = load_all_prices()

# --------------------------------------------------
# SIDEBAR FILTERS (CASE STUDY DRIVEN)
# --------------------------------------------------
st.sidebar.title("🔎 Filters")

min_date = df["Timestamp"].min().date()
max_date = df["Timestamp"].max().date()

start_date = st.sidebar.date_input("📅 Start Date", min_date)
end_date = st.sidebar.date_input("📅 End Date", max_date)

market_category = st.sidebar.multiselect(
    "💼 Market Category",
    ["Aggregate Pool Price", "System Marginal Price"],
    default=["Aggregate Pool Price", "System Marginal Price"],
)

market_stage = st.sidebar.multiselect(
    "📊 Market Stage",
    ["Ex-Ante", "Ex-Post Indicative", "Ex-Post Confirmed"],
    default=["Ex-Ante", "Ex-Post Indicative", "Ex-Post Confirmed"],
)

aggregation = st.sidebar.radio(
    "⏱ Aggregation",
    ["Hourly", "Daily"],
    horizontal=True,
)

# --------------------------------------------------
# FILTER LOGIC
# --------------------------------------------------
filtered_df = df[
    (df["Timestamp"].dt.date >= start_date)
    & (df["Timestamp"].dt.date <= end_date)
]

# Market category filter
if "Aggregate Pool Price" in market_category and "System Marginal Price" not in market_category:
    filtered_df = filtered_df[~filtered_df["Market_Type"].str.contains("Marginal")]
elif "System Marginal Price" in market_category and "Aggregate Pool Price" not in market_category:
    filtered_df = filtered_df[filtered_df["Market_Type"].str.contains("Marginal")]

# Market stage filter
filtered_df = filtered_df[
    filtered_df["Market_Type"].str.contains("|".join(market_stage))
]

# --------------------------------------------------
# HEADER
# --------------------------------------------------
st.title("⚡ Oman Electricity Market – Spot Market Dashboard")

# --------------------------------------------------
# KPI METRICS
# --------------------------------------------------
if not filtered_df.empty:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📈 Avg Price (OMR/MWh)", f"{filtered_df['Price_OMR_MWh'].mean():.2f}")
    col2.metric("🔺 Max Price", f"{filtered_df['Price_OMR_MWh'].max():.2f}")
    col3.metric("🔻 Min Price", f"{filtered_df['Price_OMR_MWh'].min():.2f}")
    col4.metric("🕒 Records", f"{len(filtered_df):,}")

# --------------------------------------------------
# AGGREGATION
# --------------------------------------------------
plot_df = filtered_df.copy()

if aggregation == "Daily":
    plot_df = (
        plot_df
        .set_index("Timestamp")
        .groupby("Market_Type")
        .resample("D")["Price_OMR_MWh"]
        .mean()
        .reset_index()
    )

# --------------------------------------------------
# PEAK PRICE INSIGHTS
# --------------------------------------------------
st.subheader("🔥 Peak Price Insights")

if not filtered_df.empty:
    peak = filtered_df.loc[filtered_df["Price_OMR_MWh"].idxmax()]
    c1, c2, c3 = st.columns(3)
    c1.metric("Peak Price (OMR/MWh)", f"{peak['Price_OMR_MWh']:.2f}")
    c2.metric("Peak Time", peak["Timestamp"].strftime("%Y-%m-%d %H:%M"))
    c3.metric("Market Type", peak["Market_Type"])

# --------------------------------------------------
# TABS
# --------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    ["📈 Price Trends", "🔁 Market Comparison", "📉 Deviation & Volatility", "📋 Data"]
)

# --------------------------------------------------
# TAB 1: PRICE TRENDS
# --------------------------------------------------
with tab1:
    st.subheader("Price Evolution Over Time")

    if plot_df.empty:
        st.warning("No data available for selected filters.")
    else:
        st.line_chart(
            plot_df.pivot(
                index="Timestamp",
                columns="Market_Type",
                values="Price_OMR_MWh",
            ),
            use_container_width=True,
        )

# --------------------------------------------------
# TAB 2: EX-ANTE vs EX-POST COMPARISON
# --------------------------------------------------
with tab2:
    st.subheader("Ex-Ante vs Ex-Post Comparison")

    compare_df = plot_df[
        plot_df["Market_Type"].isin([
            "Ex-Ante Aggregate Pool Price",
            "Ex-Post Indicative Aggregate Pool Price",
            "Ex-Post Confirmed Aggregate Pool Price",
            "Ex-Ante System Marginal Price",
            "Ex-Post Indicative System Marginal Price",
            "Ex-Post Confirmed System Marginal Price",
        ])
    ]

    if not compare_df.empty:
        st.line_chart(
            compare_df.pivot(
                index="Timestamp",
                columns="Market_Type",
                values="Price_OMR_MWh",
            ),
            use_container_width=True,
        )

# --------------------------------------------------
# TAB 3: DEVIATION + VOLATILITY
# --------------------------------------------------
with tab3:
    st.subheader("Ex-Ante vs Ex-Post Deviation (%)")

    dev_df = filtered_df[
        filtered_df["Market_Type"].isin([
            "Ex-Ante Aggregate Pool Price",
            "Ex-Post Confirmed Aggregate Pool Price",
            "Ex-Post Indicative Aggregate Pool Price",
        ])
    ]

    if dev_df.empty:
        st.warning("No data available for deviation analysis.")
    else:
        pivot_dev = dev_df.pivot(
            index="Timestamp",
            columns="Market_Type",
            values="Price_OMR_MWh"
        )

        # Determine which Ex-Post series exists
        if (
            "Ex-Ante Aggregate Pool Price" in pivot_dev.columns
            and "Ex-Post Confirmed Aggregate Pool Price" in pivot_dev.columns
        ):
            ex_post_col = "Ex-Post Confirmed Aggregate Pool Price"

        elif (
            "Ex-Ante Aggregate Pool Price" in pivot_dev.columns
            and "Ex-Post Indicative Aggregate Pool Price" in pivot_dev.columns
        ):
            ex_post_col = "Ex-Post Indicative Aggregate Pool Price"

        else:
            st.warning(
                "Deviation cannot be calculated because matching Ex-Ante and Ex-Post data is not available."
            )
            ex_post_col = None

        if ex_post_col:
            pivot_dev = pivot_dev.dropna()

            pivot_dev["Deviation_%"] = (
                (pivot_dev[ex_post_col] - pivot_dev["Ex-Ante Aggregate Pool Price"])
                / pivot_dev["Ex-Ante Aggregate Pool Price"]
            ) * 100

            st.line_chart(pivot_dev["Deviation_%"])

    # -------------------------------
    # VOLATILITY (SAFE)
    # -------------------------------
    st.subheader("Price Volatility (±1 Std Dev)")

    if not filtered_df.empty:
        stats = filtered_df.groupby("Timestamp")["Price_OMR_MWh"].agg(["mean", "std"])
        stats["Upper"] = stats["mean"] + stats["std"]
        stats["Lower"] = stats["mean"] - stats["std"]

        st.line_chart(stats[["mean", "Upper", "Lower"]])

# --------------------------------------------------
# TAB 4: DATA + EXPORT
# --------------------------------------------------
with tab4:
    st.subheader("Filtered Data Preview")
    st.dataframe(filtered_df, use_container_width=True)

    st.download_button(
        "⬇ Download CSV",
        filtered_df.to_csv(index=False),
        "oemo_filtered_prices.csv",
        "text/csv",
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------
st.markdown("---")
st.caption(
    "📌 Data Source: Oman Electricity Market (OEMO) | "
    "Pipeline: Python • Selenium • Delta Lake • Streamlit"
)
