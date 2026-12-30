"""Checks the model training steps on random data. Run: python -m pytest"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import train_model  # noqa: E402
from cart_features import NUMERIC_FEATURES  # noqa: E402


@pytest.fixture(scope="module")
def data():
    """Carts where only past purchases affect the chance of buying."""
    rng = np.random.default_rng(0)
    rows = 6000
    frame = pd.DataFrame({name: rng.integers(0, 20, rows) for name in NUMERIC_FEATURES})
    frame["category_code"] = rng.choice(["phones", "tv"], rows)
    frame["brand"] = rng.choice(["a", "b", "c"], rows)
    frame["user_id"] = rng.integers(0, 3000, rows)
    frame["cart_time"] = pd.Timestamp("2019-11-18") + pd.to_timedelta(
        rng.uniform(0, 12, rows), unit="D")
    chance = np.where(frame["user_purchases_17d"] >= 10, 0.8, 0.2)
    frame["bought_24h"] = (rng.random(rows) < chance).astype(int)
    return frame


def test_split_is_in_time_order_and_keeps_every_row(data):
    fit, validation, test = train_model.split_by_time(data)
    assert len(fit) + len(validation) + len(test) == len(data)
    assert fit["cart_time"].max() < validation["cart_time"].min()
    assert validation["cart_time"].max() < test["cart_time"].min()


def test_outcomes_and_ids_are_not_features():
    assert not {"bought_24h", "bought_10m", "user_id", "user_session", "product_id",
                "cart_time"} & set(train_model.FEATURES)


def test_training_finds_the_signal_and_handles_new_labels(data):
    model, metrics, calibration = train_model.train(data)
    assert metrics["test"]["roc_auc"] > 0.75
    assert metrics["test"]["log_loss"] < metrics["test_baseline"]["log_loss"]
    assert calibration["cart_items"].sum() == metrics["rows"]["test"]
    new = data.head(1).assign(brand="never seen", category_code="never seen")
    assert 0 <= model.predict_proba(new[train_model.FEATURES])[0, 1] <= 1


def test_calibration_table_compares_predicted_with_actual():
    table = train_model.calibration_table([0, 1, 1, 1], [0.05, 0.05, 0.95, 1.0])
    assert table["predicted_band"].tolist() == ["0-10%", "90-100%"]
    assert table["actual"].tolist() == [0.5, 1.0]
