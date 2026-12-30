"""Cart discount simulator. Run from the project folder: streamlit run app/app.py"""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import simulator as sim  # noqa: E402

CARD_LABELS = {
    sim.EVERYONE: "Everyone now",
    sim.MODEL: "Model picks",
    sim.WAIT: "Wait 10 min",
}

st.set_page_config(page_title="Cart discount simulator", page_icon="🛒", layout="wide")


@st.cache_data
def load_summary():
    return pd.read_csv(ROOT / "app" / "simulator_data.csv")


def money(value):
    sign = "-" if round(value) < 0 else "+" if round(value) > 0 else ""
    size = abs(value)
    if size >= 999_500:
        return f"{sign}${size / 1e6:.1f}M"
    if size >= 9_995:
        return f"{sign}${size / 1e3:.0f}K"
    return f"{sign}${size:,.0f}"


summary = load_summary()
carts = int(summary["carts"].sum())
quick_share = summary["carts_bought_10m"].sum() / carts

st.title("Cart discount simulator")
st.write(
    f"Who should get a discount, and when? This replays {carts:,} real products added to carts "
    "on 27–29 November 2019 and compares four strategies."
)

with st.sidebar:
    st.header("Your assumptions")
    margin = st.slider("Profit margin (%)", 5, 60, 20, key="margin") / 100
    discount = st.slider("Discount (%)", 1, 50, 5, key="discount") / 100
    st.subheader("Non-buyers won over by the offer")
    win_now = st.slider("Offered immediately (%)", 0, 40, 10, key="win_now") / 100
    win_later = st.slider("Offered after 10 minutes (%)", 0, 40, 10, key="win_later") / 100
    st.caption(
        "The data has no discounts in it, so these two rates are guesses. "
        "Only an A/B test can measure them."
    )

if discount >= margin:
    st.error("The discount must be below the margin, or every discounted sale loses money.")
    st.stop()

result = sim.simulate(summary, margin, discount, win_now, win_later)
best = result.loc[result["change"].idxmax()]
if best["change"] < 1:
    st.info("**With these assumptions, no strategy beats sending no offer.**")
else:
    st.success(
        f"**Best with these assumptions: {best['strategy']}.** "
        f"Profit rises by {money(best['change']).lstrip('+')} over the three days."
        .replace("$", r"\$")
    )

offers = result[result["strategy"] != sim.NO_OFFER].reset_index(drop=True)
for column, row in zip(st.columns(3), offers.itertuples()):
    column.metric(CARD_LABELS[row.strategy], money(row.change), border=True)
    column.caption(f"{row.offers_sent:,} offers sent")

st.subheader("Change in profit compared with no offer")
offers["result"] = offers["change"].map(lambda value: "Loss" if value < 0 else "Gain")
offers["label"] = offers["change"].map(money)
bars = alt.Chart(offers).encode(
    y=alt.Y("strategy:N", sort=None, title=None, axis=alt.Axis(labelLimit=280)),
    x=alt.X("change:Q", title="Change in profit over three days ($)",
            axis=alt.Axis(format="~s")),
    color=alt.Color("result:N", legend=None,
                    scale=alt.Scale(domain=["Gain", "Loss"], range=["#2a78d6", "#e34948"])),
    tooltip=[alt.Tooltip("strategy:N", title="Strategy"),
             alt.Tooltip("label:N", title="Change in profit"),
             alt.Tooltip("offers_sent:Q", title="Offers sent", format=",")],
)
st.altair_chart(bars.mark_bar(size=28).properties(height=190), width="stretch")

st.subheader("How to read this")
threshold = sim.model_threshold(margin, discount, win_now)
break_even = sim.wait_break_even(summary, margin, discount)
st.markdown(
    f"- **Waiting works because buyers are quick.** {quick_share:.0%} of these products were "
    "bought within 10 minutes, so waiting avoids discounting them.\n"
    f"- **Waiting needs to win over at least {break_even:.1%} of non-buyers** to pay for itself "
    "at this margin and discount.\n"
    f"- **The model sends an offer below a {threshold:.0%} chance of buying.** Above that, the "
    "discount given to likely buyers costs more than the extra sales bring in."
)

with st.expander("Method and limits"):
    st.markdown(
        "- Purchases are real; the effect of a discount is assumed.\n"
        "- Everyone who would have bought anyway is assumed to use the discount if offered.\n"
        "- Shoppers may learn to wait for an offer. That cost is not included.\n"
        "- One margin applies to every product. Real margins differ by category.\n"
        "- The three days include Black Friday, so they are not typical.\n"
        "- The same product added in two sessions counts as two carts."
    )
