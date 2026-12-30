"""Checks the funnel definitions on a few made-up events. Run: python -m pytest"""
import csv
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import funnel_analysis  # noqa: E402

HEADER = ["event_time", "event_type", "product_id", "category_id", "category_code",
          "brand", "price", "user_id", "user_session"]
PHONE, TV = "electronics.smartphone", "electronics.video.tv"


def event(time, kind, product, category, price, user, session):
    return [f"2019-10-01 {time}:00 UTC", kind, product, 1, category, "", price, user, session]


EVENTS = [
    # Phone added twice and abandoned, then bought directly in a later session.
    event("10:00", "view", 1, PHONE, 500, 1, "s1"),
    event("10:01", "cart", 1, PHONE, 500, 1, "s1"),
    event("10:02", "cart", 1, PHONE, 500, 1, "s1"),
    event("12:00", "view", 1, PHONE, 500, 1, "s2"),
    event("12:01", "purchase", 1, PHONE, 500, 1, "s2"),
    # Normal view, cart, purchase.
    event("10:00", "view", 2, PHONE, 300, 2, "s3"),
    event("10:01", "cart", 2, PHONE, 300, 2, "s3"),
    event("10:02", "purchase", 2, PHONE, 300, 2, "s3"),
    # Same TV abandoned in two sessions: lost once, at the latest price.
    event("10:00", "cart", 3, TV, 200, 3, "s4"),
    event("11:00", "cart", 3, TV, 210, 3, "s5"),
    # View only, with no category.
    event("10:00", "view", 4, "", 20, 4, "s6"),
    # No session: must be ignored.
    event("10:00", "cart", 5, TV, 9999, 5, ""),
]


def write_events(tmp_path, events):
    source = tmp_path / "events.csv"
    with source.open("w", newline="") as file:
        csv.writer(file).writerows([HEADER, *events])
    return source


@pytest.fixture
def results(tmp_path):
    source = write_events(tmp_path, EVENTS)
    return funnel_analysis.run(source, tmp_path / "out", memory_limit="500MB")


def test_session_funnel_counts_sessions_not_events(results):
    assert results["session_funnel.csv"] == [{
        "sessions": 6,
        "viewed": 4,
        "carted": 4,
        "purchased": 2,
        "carted_and_purchased": 1,
        "purchased_without_cart": 1,
        "view_to_cart_pct": 50.0,
        "cart_to_purchase_pct": 25.0,
    }]


def test_repeat_carts_and_later_purchases(results):
    phone = next(r for r in results["leaks_by_category.csv"] if r["category_code"] == PHONE)
    assert phone["cart_items"] == 2
    assert phone["abandoned_items"] == 1
    assert phone["abandoned_value"] == 500
    assert phone["lost_items"] == 0
    assert phone["lost_value"] == 0
    assert phone["cart_to_purchase_pct"] == 50
    assert phone["direct_purchase_pct"] == 50
    assert phone["cart_tracking"] == "check"


def test_lost_value_counts_each_user_and_product_once(results):
    top = results["leaks_by_category.csv"][0]
    assert top["leak_rank"] == 1
    assert top["category_code"] == TV
    assert top["abandoned_value"] == 410
    assert top["lost_items"] == 1
    assert top["lost_value"] == 210


def test_price_bands_include_their_lower_edge(results):
    bands = {r["price_band"]: r["cart_items"] for r in results["leaks_by_price_band.csv"]}
    assert bands == {"3: $100-300": 2, "4: $300-1000": 2}


def test_reports_are_written(results, tmp_path):
    for name in funnel_analysis.REPORTS:
        assert (tmp_path / "out" / name).is_file()


def test_date_range_includes_both_end_days(tmp_path):
    events = [
        [f"2019-11-{day} 23:59:59 UTC", "cart", day, 1, TV, "", 200, day, f"s{day}"]
        for day in (17, 18, 30)
    ] + [["2019-12-01 00:00:00 UTC", "cart", 1, 1, TV, "", 200, 1, "s1"]]
    source = write_events(tmp_path, events)
    results = funnel_analysis.run(source, tmp_path / "out", "500MB",
                                  date(2019, 11, 18), date(2019, 11, 30))
    assert results["session_funnel.csv"][0]["sessions"] == 2
    assert results["leaks_by_category.csv"][0]["cart_items"] == 2


def test_bad_date_ranges_have_clear_errors(tmp_path):
    source = write_events(tmp_path, EVENTS)
    with pytest.raises(ValueError, match="after end date"):
        funnel_analysis.run(source, tmp_path, "500MB", date(2019, 11, 2), date(2019, 11, 1))
    with pytest.raises(ValueError, match="No cart or purchase events"):
        funnel_analysis.run(source, tmp_path, "500MB", date(2019, 11, 1), date(2019, 11, 2))


def test_missing_dataset_has_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="Dataset not found"):
        funnel_analysis.run(tmp_path / "missing.csv", tmp_path)
