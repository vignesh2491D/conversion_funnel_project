"""Checks the discount calculations by hand. Run: python -m pytest"""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import simulator as sim  # noqa: E402

# Four $100 carts: a quick buyer, a later buyer and two who never buy.
CARTS = pd.DataFrame({
    "price": [100, 100, 100, 100],
    "bought_10m": [1, 0, 0, 0],
    "bought_24h": [1, 1, 0, 0],
})
CHANCES = [0.9, 0.6, 0.1, 0.1]


@pytest.fixture
def summary():
    return sim.summarise(CARTS, CHANCES)


def changes(result):
    return result.set_index("strategy")["change"].round(6).to_dict()


def test_summary_keeps_every_cart_and_dollar(summary):
    assert summary["carts"].sum() == 4
    assert summary[sim.VALUE_COLUMNS].sum().tolist() == [100, 100, 200]


def test_profits_match_hand_calculation(summary):
    # Margin 20%, discount 10%, half of non-buyers won over. Threshold = 1/3.
    result = sim.simulate(summary, 0.20, 0.10, 0.5, 0.5)
    assert result.loc[0, "profit"] == pytest.approx(40)
    assert changes(result) == {
        sim.NO_OFFER: 0,
        sim.EVERYONE: -10,   # +10 from one extra sale, -20 on two sure buyers
        sim.MODEL: 10,       # only the two 10% carts get an offer
        sim.WAIT: 0,         # +10 from one extra sale, -10 on the later buyer
    }
    assert result["offers_sent"].tolist() == [0, 4, 2, 3]


def test_waiting_breaks_even_at_the_reported_rate(summary):
    rate = sim.wait_break_even(summary, 0.20, 0.10)
    assert rate == pytest.approx(0.5)
    assert changes(sim.simulate(summary, 0.20, 0.10, 0, rate))[sim.WAIT] == 0


def test_an_offer_that_wins_nobody_never_helps(summary):
    result = changes(sim.simulate(summary, 0.20, 0.05, 0, 0))
    assert result[sim.EVERYONE] < 0 and result[sim.WAIT] < 0
    assert result[sim.MODEL] == 0


@pytest.mark.parametrize("discount", [0, 0.20, 0.30])
def test_impossible_discounts_are_rejected(summary, discount):
    with pytest.raises(ValueError, match="below the margin"):
        sim.simulate(summary, 0.20, discount, 0.1, 0.1)


def test_app_runs_and_explains_a_discount_above_the_margin():
    testing = pytest.importorskip("streamlit.testing.v1")
    app = testing.AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=60).run()
    assert not app.exception and not app.error
    app.slider(key="discount").set_value(40)
    app.slider(key="margin").set_value(20).run()
    assert not app.exception
    assert "below the margin" in app.error[0].value
