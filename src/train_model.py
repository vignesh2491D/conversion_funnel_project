"""Train the cart purchase model: will this carted product be bought within 24 hours?

Usage (from the project folder, after src/cart_features.py):
    python src/train_model.py --data C:/data/cart_features.parquet

The split is by time, so the model is always judged on later days:
    18-24 November   fit the candidates
    25-26 November   choose the better one
    18-26 November   refit the chosen model
    27-29 November   final test, used only once

It also saves the scored test carts, summarised, for the discount simulator.
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, log_loss,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, OrdinalEncoder, StandardScaler

from cart_features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, TARGET
from simulator import summarise

VALIDATION_START = "2019-11-25"
TEST_START = "2019-11-27"
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TIME_FEATURES = ["hour", "weekday"]
AMOUNT_FEATURES = [name for name in NUMERIC_FEATURES if name not in TIME_FEATURES]


def make_candidates():
    logistic = make_pipeline(
        ColumnTransformer([
            ("amounts", make_pipeline(FunctionTransformer(np.log1p), StandardScaler()),
             AMOUNT_FEATURES),
            ("labels", OneHotEncoder(min_frequency=500, handle_unknown="infrequent_if_exist"),
             TIME_FEATURES + CATEGORICAL_FEATURES),
        ]),
        LogisticRegression(max_iter=1000),
    )
    # The encoded labels come first, so their positions are known.
    boosted = make_pipeline(
        ColumnTransformer([
            ("labels", OrdinalEncoder(max_categories=250, handle_unknown="use_encoded_value",
                                      unknown_value=-1), CATEGORICAL_FEATURES),
            ("numbers", "passthrough", NUMERIC_FEATURES),
        ]),
        HistGradientBoostingClassifier(
            max_iter=400, learning_rate=0.08, min_samples_leaf=100, early_stopping=True,
            categorical_features=list(range(len(CATEGORICAL_FEATURES))), random_state=42,
        ),
    )
    return {"logistic_regression": logistic, "boosted_trees": boosted}


def split_by_time(data):
    """Return the fit, validation and test rows."""
    time = data["cart_time"]
    return (
        data[time < VALIDATION_START],
        data[(time >= VALIDATION_START) & (time < TEST_START)],
        data[time >= TEST_START],
    )


def evaluate(actual, probability):
    flagged = np.asarray(probability) >= 0.5
    return {
        "roc_auc": roc_auc_score(actual, probability),
        "pr_auc": average_precision_score(actual, probability),
        "brier": brier_score_loss(actual, probability),
        "log_loss": log_loss(actual, probability),
        "accuracy": accuracy_score(actual, flagged),
        "precision": precision_score(actual, flagged, zero_division=0),
        "recall": recall_score(actual, flagged),
    }


def calibration_table(actual, probability, bins=10):
    """Compare predicted and actual purchase rates in equal-width bands."""
    frame = pd.DataFrame({"actual": np.asarray(actual), "predicted": np.asarray(probability)})
    band = np.minimum((frame["predicted"] * bins).astype(int), bins - 1)
    table = frame.groupby(band).agg(
        cart_items=("actual", "size"), predicted=("predicted", "mean"), actual=("actual", "mean")
    )
    table.index = [f"{i * 100 // bins}-{(i + 1) * 100 // bins}%" for i in table.index]
    return table.rename_axis("predicted_band").reset_index()


def train(data):
    """Choose, refit and test a model. Returns the model, metrics and calibration."""
    fit, validation, test = split_by_time(data)
    validation_scores = {}
    for name, model in make_candidates().items():
        model.fit(fit[FEATURES], fit[TARGET])
        probability = model.predict_proba(validation[FEATURES])[:, 1]
        validation_scores[name] = evaluate(validation[TARGET], probability)
    chosen = min(validation_scores, key=lambda name: validation_scores[name]["log_loss"])

    development = pd.concat([fit, validation])
    model = make_candidates()[chosen].fit(development[FEATURES], development[TARGET])
    probability = model.predict_proba(test[FEATURES])[:, 1]
    calibration = calibration_table(test[TARGET], probability)
    gap = (calibration["predicted"] - calibration["actual"]).abs()

    unseen = ~test["user_id"].isin(development["user_id"])
    base_rate = development[TARGET].mean()
    metrics = {
        "chosen_model": chosen,
        "rows": {"fit": len(fit), "validation": len(validation), "test": len(test)},
        "validation": validation_scores,
        "test": evaluate(test[TARGET], probability),
        "test_baseline": evaluate(test[TARGET], np.full(len(test), base_rate)),
        "test_users_not_in_training": evaluate(test.loc[unseen, TARGET], probability[unseen]),
        "test_calibration_error": float(np.average(gap, weights=calibration["cart_items"])),
    }
    return model, metrics, calibration


def main():
    parser = argparse.ArgumentParser(description="Train the cart purchase model")
    parser.add_argument("--data", default="data/cart_features.parquet")
    parser.add_argument("--model", default="app/cart_model.pkl")
    parser.add_argument("--reports", default="reports")
    parser.add_argument("--simulator", default="app/simulator_data.csv")
    args = parser.parse_args()
    if not Path(args.data).is_file():
        parser.error(f"Dataset not found: {args.data}. Run src/cart_features.py first.")

    data = pd.read_parquet(args.data)
    model, metrics, calibration = train(data)
    test = split_by_time(data)[2]
    summary = summarise(test, model.predict_proba(test[FEATURES])[:, 1])
    reports = Path(args.reports)
    reports.mkdir(parents=True, exist_ok=True)
    Path(args.model).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.model, compress=3)
    (reports / "cart_model_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    calibration.round(4).to_csv(reports / "cart_model_calibration.csv", index=False)
    Path(args.simulator).parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(args.simulator, index=False)

    print(json.dumps(metrics, indent=2))
    print(calibration.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
