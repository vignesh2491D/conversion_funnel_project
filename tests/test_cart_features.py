"""Checks the cart features and target on made-up events. Run: python -m pytest"""
import csv
import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cart_features  # noqa: E402

HEADER = ["event_time", "event_type", "product_id", "category_id", "category_code",
          "brand", "price", "user_id", "user_session"]


def event(when, kind, product=1, user=1, session="now", price=100):
    return [f"2019-11-{when} UTC", kind, product, 1, "phones", "", price, user, session]


# Makes the file cover the whole period; these users have no cart.
COVERAGE = [event("01 00:00:00", "view", user=99, session="first"),
            event("30 23:59:59", "view", user=99, session="last")]

BEFORE_CART = [
    event("02 09:59:59", "purchase", product=8, session="too old"),
    event("05 10:00:00", "view", session="old"),
    event("05 10:05:00", "purchase", product=9, session="old"),
    event("20 10:00:00", "view"),
    event("20 10:01:00", "view"),
    event("20 10:02:00", "view", product=2),
    event("20 10:03:00", "cart", product=2),
]
CART = [event("20 10:05:00", "cart")]


def build(tmp_path, events, name="out"):
    source = tmp_path / f"{name}.csv"
    with source.open("w", newline="") as file:
        csv.writer(file).writerows([HEADER, *COVERAGE, *events])
    output = tmp_path / f"{name}.parquet"
    cart_features.build(source, output, memory_limit="500MB")
    cursor = duckdb.sql(f"SELECT * FROM read_parquet('{output.as_posix()}')")
    return [dict(zip(cursor.columns, row)) for row in cursor.fetchall()]


def product_one(rows):
    matches = [row for row in rows if row["product_id"] == 1]
    assert len(matches) == 1
    return matches[0]


def test_features_describe_the_time_before_the_cart(tmp_path):
    row = product_one(build(tmp_path, BEFORE_CART + CART))
    assert row["session_seconds"] == 300
    assert row["session_views"] == 3
    assert row["session_products_viewed"] == 2
    assert row["session_carts"] == 1
    assert row["session_purchases"] == 0
    assert row["product_views_17d"] == 3
    assert row["user_views_17d"] == 4
    assert row["user_purchases_17d"] == 1
    assert row["bought_24h"] == 0


def test_later_events_change_only_the_target(tmp_path):
    later = [
        event("20 10:05:00", "purchase"),
        event("20 10:06:00", "view"),
        event("20 10:07:00", "cart"),
        event("20 10:08:00", "purchase", product=2),
    ]
    before = product_one(build(tmp_path, BEFORE_CART + CART, "before"))
    after = product_one(build(tmp_path, BEFORE_CART + CART + later, "after"))
    assert (before.pop("bought_24h"), after.pop("bought_24h")) == (0, 1)
    assert (before.pop("bought_10m"), after.pop("bought_10m")) == (0, 1)
    assert before == after


@pytest.mark.parametrize("when, expected", [
    ("20 10:04:59", (0, 0)),
    ("20 10:15:00", (1, 1)),
    ("20 10:15:01", (1, 0)),
    ("21 10:05:00", (1, 0)),
    ("21 10:05:01", (0, 0)),
])
def test_outcome_windows_count_any_session(tmp_path, when, expected):
    purchase = event(when, "purchase", session="another")
    row = product_one(build(tmp_path, CART + [purchase]))
    assert (row["bought_24h"], row["bought_10m"]) == expected


def test_only_carts_in_the_period_are_kept(tmp_path):
    events = [event("17 23:59:59", "cart", product=1), event("18 00:00:00", "cart", product=2),
              event("29 23:59:59", "cart", product=3), event("30 00:00:00", "cart", product=4)]
    assert [row["product_id"] for row in build(tmp_path, events)] == [2, 3]


def test_every_listed_column_exists(tmp_path):
    row = product_one(build(tmp_path, CART))
    listed = (cart_features.ID_COLUMNS + cart_features.NUMERIC_FEATURES
              + cart_features.CATEGORICAL_FEATURES
              + [cart_features.TARGET, cart_features.QUICK_PURCHASE])
    assert sorted(listed) == sorted(row)


def test_incomplete_data_is_rejected(tmp_path):
    source = tmp_path / "short.csv"
    with source.open("w", newline="") as file:
        csv.writer(file).writerows([HEADER, *CART])
    with pytest.raises(ValueError, match="Data must cover"):
        cart_features.build(source, tmp_path / "out.parquet", memory_limit="500MB")
