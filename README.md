# Customer Conversion Funnel Analysis & Prediction System

> An end-to-end data project showcasing a journey from Business Analyst to Data Engineer — built on more than 42 million real e-commerce events.

**[▶ Try the live discount simulator](https://conversionfunnelproject-ldkyjsqdjyrsidwf9heamz.streamlit.app/)** (it may take a minute to wake up)

[![Discount simulator comparing the profit from three discount strategies](dashboard/simulator.png)](https://conversionfunnelproject-ldkyjsqdjyrsidwf9heamz.streamlit.app/)

---

## 🎯 Project Overview

This project analyses customer behaviour on an e-commerce platform to:
- Find where money is lost between cart and purchase
- Predict which carted products will be bought within 24 hours
- Decide who should get a discount, and when
- Load the raw data through an ETL pipeline

---

## 🏗️ Architecture (BA → DE Journey)

**November, main analysis:** Raw CSV → DuckDB → Session funnel and cart leaks → Cart model → Discount simulator

**October, first version:** Raw CSV (42M rows) → ETL Pipeline → SQLite Database → SQL Analysis → Dashboard

---

## 📊 Key Insights

### Where the money is lost (18–30 November 2019)

- **10.9%** of sessions that viewed a product also added one to the cart
- **47.7%** of cart sessions ended in a purchase
- **$68M** of products were left in carts and not bought later in the period — an upper bound on what could be recovered
- **Smartphones** are the largest leak at $37.9M, because of volume and price: 55.5% of their cart items are bought, more than in the other four of the top five categories

| Biggest leaks | Lost value | Cart items bought |
|---|---|---|
| Smartphones | $37.9M | 55.5% |
| Unknown category | $11.3M | 37.1% |
| TVs | $3.4M | 48.0% |
| Notebooks | $3.0M | 48.7% |
| Refrigerators | $1.4M | 39.4% |

The period includes Black Friday (29 November), so it is not a typical fortnight.

### Who should get a discount? (27–29 November 2019)

**When the offer is sent matters more than who gets it.** 90% of products bought within 24 hours are bought in the first 10 minutes. Of those not bought by then, only 9% are bought later that day, so waiting avoids most of the wasted discounts.

Change in profit over three days compared with no offer, with a 20% margin and a 5% discount:

| Non-buyers won over | Everyone, immediately | Chosen by the model, immediately | Wait 10 minutes, then everyone left |
|---|---|---|---|
| 5% | –$1,040K | about $0 | +$51K |
| 10% | –$893K | +$4K | +$197K |
| 20% | –$600K | +$65K | +$490K |

These are scenarios, not forecasts. The data has no discounts, so the win-over rates are assumptions, and each row assumes the same rate now and after 10 minutes. Waiting loses money below about 3.3%. The [A/B test plan](reports/ab_test_plan.md) explains how to measure the real rate.

### Why not October?

Cart events are recorded inconsistently in October: depending on the day, 44–71% of purchased items have no cart event. In 18–30 November it is 1–4%. The first version of this project used October, so its cart-based results (2.27 cart additions per 100 views, 80.18 purchases per 100 cart additions) are not reliable. This affects the funnel in both notebooks, `funnel_chart` and `dashboard.html`, and the first model, which used cart counts.

### October results that do not use cart events

- **Smartphones** generate $157M revenue — top category by far
- **Peak conversion hour: 8–10 AM UTC** — best time for promotions
- **Apple & Samsung** among top converting brands (3.6–3.8%)

---

## 🔧 Tech Stack

| Layer | Tools |
|---|---|
| Data Processing | Python, DuckDB, Pandas, NumPy |
| Database | SQLite, SQLAlchemy |
| Pipeline | Custom ETL (Extract → Transform → Load) |
| Analysis | SQL, Jupyter Notebooks |
| Machine Learning | Scikit-learn (Gradient Boosting, Logistic Regression) |
| Visualisation | Matplotlib, Seaborn, Plotly, Altair |
| App | Streamlit |
| Testing | pytest |
| Version Control | Git, GitHub |

---

## 📁 Project Structure

```text
conversion_funnel_project/
├── 01_data_cleaning_and_funnel.ipynb   # Cleaning, funnel charts, model training
├── 2_sql_analysis.ipynb                # SQL analysis, exports, dashboard
├── data/                               # Not in the repo; create it yourself
│   ├── 2019-Oct.csv                    # Raw data (42M rows), downloaded
│   ├── 2019-Nov.csv                    # Raw data for the main analysis, downloaded
│   ├── cart_features.parquet           # Created by src/cart_features.py
│   ├── cleaned_data.csv                # Created by notebook 01
│   └── funnel.db                       # Created by src/pipeline.py
├── src/
│   ├── pipeline.py                     # ETL pipeline (October)
│   ├── funnel_analysis.py              # Session funnel and ranked cart leaks
│   ├── cart_features.py                # Training data for the cart model
│   ├── train_model.py                  # Trains and tests the cart model
│   └── simulator.py                    # Discount calculations
├── tests/                              # One test file per November script
├── app/
│   ├── app.py                          # Discount simulator (Streamlit)
│   ├── simulator_data.csv              # Scored test carts, summarised
│   ├── cart_model.pkl                  # Cart model
│   ├── model.pkl                       # First October model, no longer used
│   └── scaler.pkl                      # Its feature scaler, no longer used
├── dashboard/                          # Charts, summary CSVs, Excel export
│   └── dashboard.html                  # Interactive dashboard
├── reports/
│   ├── ab_test_plan.md
│   ├── cart_model_metrics.json
│   ├── cart_model_calibration.csv
│   └── learning_log.md
├── PROGRESS.md
├── requirements.txt
└── README.md
```

---

## 🚀 How to Run

Run every command from the project folder.

```bash
# 1. Clone the repo
git clone https://github.com/vignesh2491D/conversion_funnel_project.git
cd conversion_funnel_project

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch the discount simulator (no dataset needed)
streamlit run app/app.py
```

To rebuild the October analysis, download `2019-Oct.csv` from the [REES46 e-commerce dataset on Kaggle](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) into a `data/` folder, then:

1. Run `python src/pipeline.py` to build `data/funnel.db`. It loads the whole CSV into memory.
2. Run `01_data_cleaning_and_funnel.ipynb` for the charts and model.
3. Run `2_sql_analysis.ipynb` for the SQL analysis and dashboard.

### Session funnel and cart leaks

This uses `2019-Nov.csv` from the same Kaggle page. `src/funnel_analysis.py` counts sessions instead of events and ranks categories and price bands by the value of products left in carts. It reads the CSV directly with DuckDB, so it does not need the steps above.

```bash
python src/funnel_analysis.py --data path/to/2019-Nov.csv
python -m pytest
```

It covers 18–30 November unless you pass `--start` and `--end`, and writes four CSV reports to `dashboard/`: `session_funnel.csv` and three `leaks_by_*.csv` files. "Lost" value is an upper bound on what could be recovered; the exact definitions are at the top of the script.

### Cart model and simulator data

```bash
python src/cart_features.py --data path/to/2019-Nov.csv --output data/cart_features.parquet
python src/train_model.py --data data/cart_features.parquet
```

The second command saves the model, its test results and the summary the simulator uses.

---

## 🤖 ML Model Performance

**Question:** when a product is added to a cart, will that user buy it within 24 hours?

The model uses only what is known at that moment. It was trained on 18–26 November and tested once on 27–29 November (162,767 cart items).

| Test result | Cart model | Always guessing the most common outcome |
|---|---|---|
| ROC-AUC | 0.74 | 0.50 |
| Accuracy | 67.5% | 50.7% |
| Precision (buyers) | 71% | – |
| Recall (buyers) | 60% | – |

- **Algorithm:** gradient-boosted trees, chosen over logistic regression on 25–26 November
- **Reliable probabilities:** predicted and actual purchase rates differ by about 0.5 points on average
- **Strongest feature:** the user's purchases in the previous 17 days

**Known limitations**

- It is weaker on users who were not in the training data (ROC-AUC 0.69).
- Training and testing cover 12 days that include Black Friday, so it may not hold in other periods.
- It predicts who will buy, not whose mind a discount would change.

**What the first model got wrong:** the original October model had 82% accuracy, but always guessing "won't buy" would have scored about 96%, and only 13% of its predicted buyers bought. It was trained on a random 10% of events, so user histories were incomplete, and its features included the purchase itself.

---

## 👤 About

Built by **Vignesh** as a portfolio project to demonstrate end-to-end data skills — from business analysis to data engineering.