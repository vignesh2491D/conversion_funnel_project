"""Build the training data for the cart purchase model.

Usage (from the project folder):
    python src/cart_features.py --data C:/data/2019-Nov.csv --output C:/data/cart_features.parquet

One row is the first time a product is added to the cart in a session.

    Target      bought_24h: the user bought that product within 24 hours, in any
                session. Few of the remaining carts are bought later.
    Also saved  bought_10m: the same, within 10 minutes. Used to study when to
                send an offer, never as a feature.
    Features    Use only events at least one second BEFORE the cart event, plus
                the cart event itself, so the purchase cannot leak into them.
    History     Covers the 17 days before each cart. A fixed length keeps early
                and late carts comparable. Earlier cart counts are left out
                because cart events are unreliable before 8 November.

The last cart day is 29 November, so every cart has a full 24 hours of follow-up.
"""
import argparse
import tempfile
from datetime import date, timedelta
from pathlib import Path

import duckdb

DEFAULT_DATA = "data/2019-Nov.csv"
DEFAULT_OUTPUT = "data/cart_features.parquet"
DEFAULT_START = date(2019, 11, 18)
DEFAULT_END = date(2019, 11, 29)
HISTORY_DAYS = 17

TARGET = "bought_24h"
QUICK_PURCHASE = "bought_10m"
ID_COLUMNS = ["user_id", "user_session", "product_id", "cart_time"]
NUMERIC_FEATURES = [
    "price", "hour", "weekday",
    "session_seconds", "session_views", "session_products_viewed",
    "session_carts", "session_purchases",
    "product_views_17d", "user_views_17d", "user_purchases_17d",
]
CATEGORICAL_FEATURES = ["category_code", "brand"]


def sql_text(value):
    """Quote a value as a SQL string."""
    return "'" + str(value).replace("'", "''") + "'"


def check_coverage(con, start, end):
    """The file must hold the full history and the full follow-up period."""
    first, last = con.execute("SELECT min(event_time)::DATE, max(event_time)::DATE FROM raw").fetchone()
    need_first, need_last = start - timedelta(days=HISTORY_DAYS), end + timedelta(days=1)
    if first is None or first > need_first or last < need_last:
        raise ValueError(
            f"Data must cover {need_first} to {need_last}, but it covers {first} to {last}"
        )


def build(csv_path, output_path, start=DEFAULT_START, end=DEFAULT_END, memory_limit="4GB"):
    """Write one row per cart item to a Parquet file and return the row count."""
    csv_path, output_path = Path(csv_path), Path(output_path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {csv_path}")
    if start > end:
        raise ValueError(f"Start date {start} is after end date {end}")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    in_period = (
        f"event_time >= DATE {sql_text(start)} "
        f"AND event_time < DATE {sql_text(end + timedelta(days=1))}"
    )
    history = f"RANGE BETWEEN INTERVAL {HISTORY_DAYS} DAYS PRECEDING AND INTERVAL 1 SECOND PRECEDING"
    session_so_far = "RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL 1 SECOND PRECEDING"

    with tempfile.TemporaryDirectory() as temp_dir, duckdb.connect() as con:
        con.execute(f"SET memory_limit = {sql_text(memory_limit)}")
        con.execute(f"SET temp_directory = {sql_text(temp_dir)}")
        con.execute("SET preserve_insertion_order = false")
        con.execute(f"""
            CREATE VIEW raw AS
            SELECT event_time[1:19]::TIMESTAMP AS event_time, event_type, product_id,
                   coalesce(category_code, 'unknown') AS category_code,
                   coalesce(brand, 'unknown') AS brand, price, user_id, user_session
            FROM read_csv({sql_text(csv_path)}, header = true, columns = {{
                'event_time': 'VARCHAR', 'event_type': 'VARCHAR',
                'product_id': 'BIGINT', 'category_id': 'BIGINT',
                'category_code': 'VARCHAR', 'brand': 'VARCHAR',
                'price': 'DOUBLE', 'user_id': 'BIGINT', 'user_session': 'VARCHAR'
            }})
            WHERE user_session IS NOT NULL
        """)
        check_coverage(con, start, end)

        # Only shoppers who used a cart in the period are needed.
        con.execute(f"""
            CREATE TABLE cart_users AS
            SELECT DISTINCT user_id FROM raw WHERE event_type = 'cart' AND {in_period}
        """)
        con.execute(f"""
            CREATE TABLE events AS
            SELECT raw.*,
                   event_type = 'view' AND row_number() OVER (
                       PARTITION BY user_id, user_session, product_id, event_type
                       ORDER BY event_time
                   ) = 1 AS first_view_of_product
            FROM raw SEMI JOIN cart_users USING (user_id)
            WHERE event_time >= DATE {sql_text(start - timedelta(days=HISTORY_DAYS))}
              AND event_time < DATE {sql_text(end + timedelta(days=2))}
        """)
        con.execute(f"""
            CREATE TABLE carts AS
            WITH enriched AS (
                SELECT *,
                    count(*) FILTER (WHERE event_type = 'view') OVER in_session AS session_views,
                    count(*) FILTER (WHERE first_view_of_product) OVER in_session
                        AS session_products_viewed,
                    count(*) FILTER (WHERE event_type = 'cart') OVER in_session AS session_carts,
                    count(*) FILTER (WHERE event_type = 'purchase') OVER in_session
                        AS session_purchases,
                    min(event_time) OVER in_session AS session_start,
                    count(*) FILTER (WHERE event_type = 'view') OVER of_product
                        AS product_views_17d,
                    count(*) FILTER (WHERE event_type = 'view') OVER of_user AS user_views_17d,
                    count(*) FILTER (WHERE event_type = 'purchase') OVER of_user
                        AS user_purchases_17d
                FROM events
                WINDOW
                    in_session AS (PARTITION BY user_id, user_session
                                   ORDER BY event_time {session_so_far}),
                    of_product AS (PARTITION BY user_id, product_id
                                   ORDER BY event_time {history}),
                    of_user AS (PARTITION BY user_id ORDER BY event_time {history})
            )
            SELECT user_id, user_session, product_id, event_time AS cart_time,
                   category_code, brand, price,
                   hour(event_time) AS hour, isodow(event_time) AS weekday,
                   coalesce(date_diff('second', session_start, event_time), 0)
                       AS session_seconds,
                   session_views, session_products_viewed, session_carts, session_purchases,
                   product_views_17d, user_views_17d, user_purchases_17d
            FROM enriched
            WHERE event_type = 'cart' AND {in_period}
            QUALIFY row_number() OVER (
                PARTITION BY user_id, user_session, product_id ORDER BY event_time
            ) = 1
        """)
        con.execute(f"""
            CREATE TABLE dataset AS
            WITH next_purchase AS (
                SELECT carts.user_id, carts.user_session, carts.product_id,
                       min(bought.event_time) AS bought_time
                FROM carts JOIN events AS bought
                  ON bought.event_type = 'purchase'
                 AND bought.user_id = carts.user_id
                 AND bought.product_id = carts.product_id
                 AND bought.event_time >= carts.cart_time
                GROUP BY carts.user_id, carts.user_session, carts.product_id
            )
            SELECT carts.*,
                   coalesce(bought_time <= cart_time + INTERVAL 24 HOURS, false)::INTEGER
                       AS {TARGET},
                   coalesce(bought_time <= cart_time + INTERVAL 10 MINUTES, false)::INTEGER
                       AS {QUICK_PURCHASE}
            FROM carts LEFT JOIN next_purchase USING (user_id, user_session, product_id)
        """)
        con.execute(f"""
            COPY (SELECT * FROM dataset ORDER BY cart_time, user_id, user_session, product_id)
            TO {sql_text(output_path)} (FORMAT parquet)
        """)
        return con.execute("SELECT count(*) FROM dataset").fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description="Build the cart purchase training data")
    parser.add_argument("--data", default=DEFAULT_DATA, help="path to the November CSV")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Parquet file to write")
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END)
    parser.add_argument("--memory", default="4GB", help="DuckDB memory limit")
    args = parser.parse_args()
    try:
        rows = build(args.data, args.output, args.start, args.end, args.memory)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
    print(f"Saved {rows:,} cart items to {args.output}")


if __name__ == "__main__":
    main()
