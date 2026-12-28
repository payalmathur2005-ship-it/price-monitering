import pandas as pd
from database import run_query


# 1. PRICE SUMMARY

def price_summary():

    query = """
    WITH price_data AS (
        SELECT
            product_id,
            price,
            checked_at,

            ROW_NUMBER() OVER (
                PARTITION BY product_id
                ORDER BY checked_at DESC, id DESC
            ) AS rn,

            LAG(price) OVER (
                PARTITION BY product_id
                ORDER BY checked_at DESC, id DESC
            ) AS previous_price

        FROM price_history
    )

    SELECT
        p.id AS product_id,
        p.title,
        p.category,
        latest.price AS current_price,
        latest.previous_price,

        ROUND(
            (latest.price - latest.previous_price)
            / NULLIF(latest.previous_price, 0) * 100, 2
        ) AS change_pct,

        latest.checked_at AS last_updated

    FROM products p

    JOIN price_data latest
        ON latest.product_id = p.id
        AND latest.rn = 1

    ORDER BY p.id
    """

    data = run_query(query)
    return pd.DataFrame(data)


# 2. CATEGORY SUMMARY

def category_summary():

    query = """
    WITH price_data AS (
        SELECT
            product_id,
            price,

            ROW_NUMBER() OVER (
                PARTITION BY product_id
                ORDER BY checked_at DESC, id DESC
            ) AS rn

        FROM price_history
    )

    SELECT
        p.category,
        COUNT(p.id) AS total_products,
        ROUND(AVG(latest.price), 2) AS average_price,
        ROUND(MIN(latest.price), 2) AS minimum_price,
        ROUND(MAX(latest.price), 2) AS maximum_price

    FROM products p

    JOIN price_data latest
        ON latest.product_id = p.id
        AND latest.rn = 1

    GROUP BY p.category
    ORDER BY total_products DESC
    """

    data = run_query(query)
    return pd.DataFrame(data)



# 3. PRICE HISTORY
def price_history(product_id=None, limit=100):

    limit = max(1, min(int(limit), 1000))

    query = """
    SELECT
        p.title,
        ph.product_id,
        ph.price,
        ph.checked_at

    FROM price_history ph

    JOIN products p
        ON p.id = ph.product_id
    """

    if product_id is not None:
        product_id = int(product_id)
        query += f" WHERE ph.product_id = {product_id}"

    query += f"""
    ORDER BY ph.checked_at DESC, ph.id DESC
    LIMIT {limit}
    """

    data = run_query(query)
    return pd.DataFrame(data)


# 4. RECENT ALERTS
def recent_alerts(limit=10):

    limit = max(1, min(int(limit), 1000))

    query = f"""
    SELECT
        a.id AS alert_id,
        p.title,
        p.category,
        a.old_price,
        a.new_price,
        a.change_pct,
        a.created_at

    FROM alerts a

    JOIN products p
        ON p.id = a.product_id

    ORDER BY a.created_at DESC, a.id DESC
    LIMIT {limit}
    """

    data = run_query(query)
    return pd.DataFrame(data)


# Singular-name compatibility
def recent_alert(limit=10):
    return recent_alerts(limit)
