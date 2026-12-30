"""Session funnel and ranked cart leaks.

Usage (from the project folder):
    python src/funnel_analysis.py
    python src/funnel_analysis.py --data D:/data/2019-Nov.csv
    python src/funnel_analysis.py --start 2019-11-08 --end 2019-11-13

Why 18-30 November by default
    Cart events are recorded inconsistently in October and early November: on
    some days about 70% of purchased items have no cart event. From 8 November
    it is about 1%. 14-17 November is also skipped: cart events spike, and
    15 November has no purchases.

Definitions
    cart item   One product in one session, however many times it was added.
    abandoned   Added to the cart but not bought in that same session.
    lost        Abandoned, and the user did not buy that product later in the
                data. Counted once per user and product, at the latest cart price.
    direct      Bought in a session with no cart event for that product.

"Lost" is an upper bound on what could be recovered: the user may have bought
elsewhere, bought a similar product, or bought after the data ends.
"""
import argparse
import tempfile
from datetime import date
from pathlib import Path

import duckdb

DEFAULT_DATA = "data/2019-Nov.csv"
DEFAULT_START = date(2019, 11, 18)
DEFAULT_END = date(2019, 11, 30)
DEFAULT_OUTPUT = "dashboard"

# Above this share of purchases with no cart event, cart figures for the
# segment are probably incomplete, so its leak should not be trusted as is.
DIRECT_PURCHASE_WARNING_PCT = 50

PRICE_BAND = """
    CASE WHEN price < 25   THEN '1: under $25'
         WHEN price < 100  THEN '2: $25-100'
         WHEN price < 300  THEN '3: $100-300'
         WHEN price < 1000 THEN '4: $300-1000'
         ELSE '5: $1000+' END
"""


def sql_text(value):
    """Quote a value as a SQL string."""
    return "'" + str(value).replace("'", "''") + "'"


def date_filter_sql(start, end):
    """Keep events from start to end, both included. None means no limit."""
    conditions = []
    if start is not None:
        conditions.append(f"AND event_time[1:10] >= {sql_text(start.isoformat())}")
    if end is not None:
        conditions.append(f"AND event_time[1:10] <= {sql_text(end.isoformat())}")
    return " ".join(conditions)


def connect(csv_path, temp_dir, memory_limit="4GB", start=None, end=None):
    """Open an in-memory database with the views and tables the reports use."""
    con = duckdb.connect()
    con.execute(f"SET memory_limit = {sql_text(memory_limit)}")
    con.execute(f"SET temp_directory = {sql_text(temp_dir)}")
    con.execute("SET preserve_insertion_order = false")

    # event_time stays text: 'YYYY-MM-DD HH:MM:SS UTC' already sorts by time.
    con.execute(f"""
        CREATE VIEW events AS
        SELECT event_time, event_type, product_id, price, user_id, user_session,
               coalesce(category_code, 'unknown') AS category_code
        FROM read_csv({sql_text(csv_path)}, header = true, columns = {{
            'event_time': 'VARCHAR', 'event_type': 'VARCHAR',
            'product_id': 'BIGINT', 'category_id': 'BIGINT',
            'category_code': 'VARCHAR', 'brand': 'VARCHAR',
            'price': 'DOUBLE', 'user_id': 'BIGINT', 'user_session': 'VARCHAR'
        }})
        WHERE user_session IS NOT NULL {date_filter_sql(start, end)}
    """)

    con.execute("""
        CREATE TABLE items AS
        SELECT user_id, user_session, product_id,
               any_value(category_code) AS category_code,
               bool_or(event_type = 'cart') AS carted,
               bool_or(event_type = 'purchase') AS purchased,
               max(event_time) FILTER (WHERE event_type = 'cart') AS cart_time,
               max(event_time) FILTER (WHERE event_type = 'purchase') AS purchase_time,
               coalesce(
                   arg_max(price, event_time) FILTER (WHERE event_type = 'cart'),
                   arg_max(price, event_time)
               ) AS price
        FROM events
        WHERE event_type IN ('cart', 'purchase')
        GROUP BY user_id, user_session, product_id
    """)

    con.execute(f"""
        CREATE TABLE item_outcomes AS
        WITH ranked AS (
            SELECT *,
                   max(purchase_time) OVER (PARTITION BY user_id, product_id)
                       AS last_purchase,
                   row_number() OVER (
                       PARTITION BY user_id, product_id
                       ORDER BY cart_time DESC NULLS LAST, user_session
                   ) AS recency
            FROM items
        )
        SELECT category_code, price, carted, purchased,
               {PRICE_BAND} AS price_band,
               carted AND NOT purchased AS abandoned,
               carted AND NOT purchased AND recency = 1
                   AND (last_purchase IS NULL OR last_purchase < cart_time) AS lost
        FROM ranked
    """)
    return con


def session_funnel_sql():
    return """
        WITH sessions AS (
            SELECT bool_or(event_type = 'view') AS viewed,
                   bool_or(event_type = 'cart') AS carted,
                   bool_or(event_type = 'purchase') AS purchased
            FROM events
            GROUP BY user_id, user_session
        )
        SELECT count(*) AS sessions,
               count(*) FILTER (WHERE viewed) AS viewed,
               count(*) FILTER (WHERE carted) AS carted,
               count(*) FILTER (WHERE purchased) AS purchased,
               count(*) FILTER (WHERE carted AND purchased) AS carted_and_purchased,
               count(*) FILTER (WHERE purchased AND NOT carted) AS purchased_without_cart,
               round(100.0 * count(*) FILTER (WHERE viewed AND carted)
                     / nullif(count(*) FILTER (WHERE viewed), 0), 2) AS view_to_cart_pct,
               round(100.0 * count(*) FILTER (WHERE carted AND purchased)
                     / nullif(count(*) FILTER (WHERE carted), 0), 2) AS cart_to_purchase_pct
        FROM sessions
    """


def leaks_sql(*dimensions):
    """Rank segments by lost value. Dimensions are fixed column names."""
    dims = ", ".join(dimensions)
    return f"""
        WITH totals AS (
            SELECT {dims},
                   count(*) FILTER (WHERE carted) AS cart_items,
                   count(*) FILTER (WHERE abandoned) AS abandoned_items,
                   count(*) FILTER (WHERE lost) AS lost_items,
                   round(coalesce(sum(price) FILTER (WHERE abandoned), 0), 2)
                       AS abandoned_value,
                   round(coalesce(sum(price) FILTER (WHERE lost), 0), 2) AS lost_value,
                   round(100.0 * count(*) FILTER (WHERE carted AND purchased)
                         / nullif(count(*) FILTER (WHERE carted), 0), 2)
                       AS cart_to_purchase_pct,
                   round(100.0 * count(*) FILTER (WHERE purchased AND NOT carted)
                         / nullif(count(*) FILTER (WHERE purchased), 0), 2)
                       AS direct_purchase_pct
            FROM item_outcomes
            GROUP BY {dims}
        )
        SELECT row_number() OVER (ORDER BY lost_value DESC, {dims}) AS leak_rank,
               *,
               CASE WHEN direct_purchase_pct >= {DIRECT_PURCHASE_WARNING_PCT}
                    THEN 'check' ELSE 'ok' END AS cart_tracking
        FROM totals
        ORDER BY leak_rank
    """


REPORTS = {
    "session_funnel.csv": session_funnel_sql(),
    "leaks_by_category.csv": leaks_sql("category_code"),
    "leaks_by_price_band.csv": leaks_sql("price_band"),
    "leaks_by_category_and_price.csv": leaks_sql("category_code", "price_band"),
}


def fetch_dicts(con, query):
    cursor = con.execute(query)
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def run(csv_path, output_dir, memory_limit="4GB", start=None, end=None):
    """Write every report as a CSV and return the rows by file name."""
    csv_path, output_dir = Path(csv_path), Path(output_dir)
    if not csv_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {csv_path}")
    if start is not None and end is not None and start > end:
        raise ValueError(f"Start date {start} is after end date {end}")
    output_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    with tempfile.TemporaryDirectory() as temp_dir:
        con = connect(csv_path, temp_dir, memory_limit, start, end)
        try:
            if con.execute("SELECT count(*) FROM items").fetchone()[0] == 0:
                raise ValueError("No cart or purchase events in the chosen dates")
            for name, query in REPORTS.items():
                con.execute(f"CREATE OR REPLACE TABLE report AS {query}")
                order = " ORDER BY leak_rank" if name.startswith("leaks") else ""
                select = f"SELECT * FROM report{order}"
                con.execute(
                    f"COPY ({select}) TO {sql_text(output_dir / name)} (HEADER, DELIMITER ',')"
                )
                results[name] = fetch_dicts(con, select)
        finally:
            con.close()
    return results


def main():
    parser = argparse.ArgumentParser(description="Session funnel and ranked cart leaks")
    parser.add_argument("--data", default=DEFAULT_DATA, help="path to the events CSV")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="folder for the reports")
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START,
                        help="first day, YYYY-MM-DD (default: %(default)s)")
    parser.add_argument("--end", type=date.fromisoformat, default=DEFAULT_END,
                        help="last day, included (default: %(default)s)")
    parser.add_argument("--memory", default="4GB", help="DuckDB memory limit")
    args = parser.parse_args()

    try:
        results = run(args.data, args.output, args.memory, args.start, args.end)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))

    print(f"Session funnel, {args.start} to {args.end}")
    for name, value in results["session_funnel.csv"][0].items():
        print(f"  {name}: {value}")
    print("\nTop 5 leaks by category and price")
    for row in results["leaks_by_category_and_price.csv"][:5]:
        print(
            f"  {row['leak_rank']}. {row['category_code']} [{row['price_band'][3:]}] "
            f"lost ${row['lost_value']:,.0f}, "
            f"abandoned ${row['abandoned_value']:,.0f}, "
            f"cart tracking: {row['cart_tracking']}"
        )
    print(f"\nReports saved to {args.output}/")


if __name__ == "__main__":
    main()
