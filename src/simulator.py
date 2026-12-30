"""Compare discount strategies for products left in carts.

The outcomes are real (27-29 November). The effect of a discount is not in the
data, so the win-over rates are assumptions the user sets.

    margin      Profit before any discount, as a share of the price.
    discount    Share of the price given away when a customer buys with an offer.
    win-over    Share of shoppers who would NOT have bought but do with an offer.

Shoppers who would have bought anyway still use the discount if they get one,
which is what makes badly aimed offers expensive.
"""
import numpy as np
import pandas as pd

NO_OFFER = "No offer"
EVERYONE = "Everyone, immediately"
MODEL = "Model-chosen, immediately"
WAIT = "Wait 10 minutes, then everyone left"

VALUE_COLUMNS = ["value_bought_10m", "value_bought_later", "value_not_bought"]


def summarise(carts, probability):
    """Total the scored carts by predicted chance, in one-point steps."""
    price = carts["price"]
    quick = carts["bought_10m"] == 1
    bought = carts["bought_24h"] == 1
    frame = pd.DataFrame({
        "chance_pct": np.minimum((np.asarray(probability) * 100).astype(int), 99),
        "carts": 1,
        "carts_bought_10m": quick.astype(int),
        "value_bought_10m": price.where(quick, 0),
        "value_bought_later": price.where(bought & ~quick, 0),
        "value_not_bought": price.where(~bought, 0),
    })
    return frame.groupby("chance_pct", as_index=False).sum().round(2)


def model_threshold(margin, discount, win_over):
    """Offer below this chance of buying: above it, the discount costs more than it earns."""
    gain = win_over * (margin - discount)
    return gain / (discount + gain)


def wait_break_even(summary, margin, discount):
    """Win-over rate at which waiting 10 minutes and then offering breaks even."""
    later, lost = summary["value_bought_later"].sum(), summary["value_not_bought"].sum()
    return discount * later / ((margin - discount) * lost)


def simulate(summary, margin, discount, win_over_now, win_over_later):
    """Return profit and offers sent for each strategy."""
    if not 0 < discount < margin <= 1:
        raise ValueError("The discount must be above zero and below the margin")
    if not (0 <= win_over_now <= 1 and 0 <= win_over_later <= 1):
        raise ValueError("Win-over rates must be between 0 and 1")

    quick, later, lost = (summary[name] for name in VALUE_COLUMNS)
    no_offer = margin * (quick + later)
    offer_now = (margin - discount) * (quick + later + win_over_now * lost)
    offer_later = margin * quick + (margin - discount) * (later + win_over_later * lost)

    # Each step covers one point of predicted chance, so compare its midpoint.
    chosen = (summary["chance_pct"] + 0.5) / 100 < model_threshold(margin, discount, win_over_now)
    waiting = summary["carts"] - summary["carts_bought_10m"]
    rows = [
        (NO_OFFER, no_offer.sum(), 0),
        (EVERYONE, offer_now.sum(), summary["carts"].sum()),
        (MODEL, offer_now.where(chosen, no_offer).sum(), summary["carts"].where(chosen, 0).sum()),
        (WAIT, offer_later.sum(), waiting.sum()),
    ]
    result = pd.DataFrame(rows, columns=["strategy", "profit", "offers_sent"])
    result["change"] = result["profit"] - no_offer.sum()
    return result
