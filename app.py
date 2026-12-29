import streamlit as st
import pandas as pd

from database import connect, create_tables
from api_client import (
    fetch_products,
    clean,
    simulate_price_changes,
    store_prices
)
from alert import alerts

from report import (
    price_summary,
    category_summary,
    price_history,
    recent_alerts
)

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="Price Monitoring System",
    page_icon="🛒",
    layout="wide"
)

st.title("👋 Welcome, Payal!")
st.subheader("🛒 Price Monitoring System")
st.caption("Developed by Payal | Monitor product prices and track price changes.")

create_tables()


# ---------------- DATABASE FUNCTIONS ----------------

def run_query(query, params=None):
    conn = connect()
    cur = conn.cursor()

    try:
        cur.execute(query, params or ())
        result = cur.fetchall()
        return result
    finally:
        cur.close()
        conn.close()



def get_products():
    return run_query("""
        SELECT
            p.id,
            p.title,
            p.category,
            ph.price AS current_price,
            ph.checked_at

        FROM products p

        LEFT JOIN (
            SELECT
                product_id,
                price,
                checked_at,
                ROW_NUMBER() OVER (
                    PARTITION BY product_id
                    ORDER BY checked_at DESC, id DESC
                ) AS rn
            FROM price_history
        ) ph
            ON ph.product_id = p.id
            AND ph.rn = 1

        ORDER BY p.id
    """)


def get_alerts():
    return run_query("""
        SELECT
            a.product_id,
            p.title,
            a.old_price,
            a.new_price,
            a.change_pct,
            a.created_at
        FROM alerts a
        JOIN products p ON a.product_id = p.id
        ORDER BY a.created_at DESC
    """)


def get_history(product_id):
    return run_query("""
        SELECT price, checked_at
        FROM price_history
        WHERE product_id = %s
        ORDER BY checked_at, id
    """, (product_id,))


# ---------------- SIDEBAR ----------------

st.sidebar.header("⚙️ Actions")

alert_percent = st.sidebar.slider(
    "Alert Threshold (%)",
    1, 20, 5
)

if st.sidebar.button("🔄 Fetch New Prices", use_container_width=True):

    raw = fetch_products()
    fresh = clean(raw)
    fresh = simulate_price_changes(fresh)

    store_prices(fresh)

    # Generate alerts using your existing alert logic
    alerts()

    st.sidebar.success("New prices saved and alerts checked!")
    st.rerun()


st.sidebar.divider()

st.sidebar.info(
    "Price Monitoring System\n\n"
    "Track product prices and identify price changes."
)


# ---------------- FETCH DATABASE DATA ----------------

products = get_products()
alert_data = get_alerts()

price_records = run_query(
    "SELECT COUNT(*) AS total FROM price_history"
)[0]["total"]

total_products = len(products)
total_alerts = len(alert_data)


# ---------------- TOP METRICS ----------------

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Products", total_products)
c2.metric("Price Records", price_records)
c3.metric("Total Alerts", total_alerts)
c4.metric("Alert Threshold", f"{alert_percent}%")


# ---------------- TABS ----------------

tab1, tab2, tab3, tab4 = st.tabs([
    "📦 Products",
    "🚨 Alerts",
    "📈 Price History",
    "📊 Reports"
])


# ---------------- PRODUCTS TAB ----------------

with tab1:

    st.subheader("Product Details")

    df = pd.DataFrame(products)

    if not df.empty:

        search = st.text_input("Search Product")

        categories = ["All"] + sorted(
            df["category"].dropna().unique().tolist()
        )

        category = st.selectbox("Select Category", categories)

        filtered = df.copy()

        if search:
            filtered = filtered[
                filtered["title"].str.contains(
                    search, case=False, na=False
                )
            ]

        if category != "All":
            filtered = filtered[
                filtered["category"] == category
            ]

        st.dataframe(filtered, use_container_width=True, hide_index=True)

    else:
        st.info("No products found. Fetch new prices first.")


# ---------------- ALERTS TAB ----------------

with tab2:

    st.subheader("Generated Price Alerts")

    alert_df = pd.DataFrame(alert_data)

    if alert_df.empty:
        st.info("No alerts generated yet.")

    else:
        st.dataframe(
            alert_df,
            use_container_width=True,
            hide_index=True
        )


# ---------------- PRICE HISTORY TAB ----------------

with tab3:

    st.subheader("Product Price History")

    if not df.empty:

        product_names = dict(
            zip(df["title"], df["id"])
        )

        selected = st.selectbox(
            "Choose Product",
            list(product_names.keys())
        )

        history = pd.DataFrame(
            get_history(int(product_names[selected]))
        )

        if not history.empty:

            history["checked_at"] = pd.to_datetime(
                history["checked_at"]
            )

            st.line_chart(
                history.set_index("checked_at")["price"]
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Lowest Price", round(history["price"].min(), 2))
            col2.metric("Highest Price", round(history["price"].max(), 2))
            col3.metric("Latest Price", round(history["price"].iloc[-1], 2))

        else:
            st.info("No price history available.")

    else:
        st.info("Add products first.")


# ---------------- REPORTS TAB ----------------

# ---------------- REPORTS TAB ----------------

with tab4:

    st.subheader("📊 Price Reports")

    # 1. PRICE SUMMARY
    st.subheader("Current Price Summary")

    summary_df = price_summary()

    if not summary_df.empty:

        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Price Summary",
            summary_df.to_csv(index=False),
            file_name="price_summary.csv",
            mime="text/csv"
        )

    else:
        st.info("No price summary available.")

    st.divider()

    # 2. CATEGORY SUMMARY
    st.subheader("Category-wise Summary")

    category_df = category_summary()

    if not category_df.empty:

        st.dataframe(
            category_df,
            use_container_width=True,
            hide_index=True
        )

        st.bar_chart(
            category_df.set_index("category")["average_price"]
        )

    else:
        st.info("No category data available.")

    st.divider()

    # 3. RECENT ALERTS
    st.subheader("Recent Price Alerts")

    alerts_df = recent_alerts(limit=10)

    if not alerts_df.empty:

        st.dataframe(
            alerts_df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No recent alerts available.")

    st.divider()

    # 4. PRICE HISTORY
    st.subheader("Price History Report")

    history_product = st.selectbox(
        "Select Product ID",
        df["id"].tolist()
    ) if not df.empty else None

    if history_product is not None:

        history_df = price_history(
            product_id=history_product
        )

        if not history_df.empty:

            history_df["checked_at"] = pd.to_datetime(
                history_df["checked_at"]
            )

            st.line_chart(
                history_df.set_index("checked_at")["price"]
            )

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No history available for this product.")