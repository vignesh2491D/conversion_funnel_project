# Customer Conversion Funnel — Progress Tracker

What is done, what changed from the original plan, and what is left.

**Status:** the analysis, model and simulator are finished. Publishing and deployment are left.

---

## Done

### Version 1 — October 2019
- [x] Project structure, Git repository, README and learning log
- [x] Load, inspect and clean the raw events (`01_data_cleaning_and_funnel.ipynb`)
- [x] ETL pipeline into SQLite (`src/pipeline.py`)
- [x] SQL analysis by category, brand and hour (`2_sql_analysis.ipynb`)
- [x] Charts, interactive dashboard and an Excel export for Power BI (`dashboard/`)
- [x] First logistic regression model and prediction app, both now replaced

### Version 2 — November 2019
- [x] Find that October cart events are recorded inconsistently, and move to 18–30 November
- [x] Session funnel and ranked cart leaks with DuckDB (`src/funnel_analysis.py`)
- [x] Features that use only what is known when a product is added to the cart (`src/cart_features.py`)
- [x] Split by time, compare logistic regression with boosted trees, and check the probabilities (`src/train_model.py`)
- [x] Discount simulator (`src/simulator.py`, `app/app.py`)
- [x] A/B test plan (`reports/ab_test_plan.md`)
- [x] Automated tests for every November script (`tests/`)

---

## Changed from the original plan

| Planned | What happened instead |
|---|---|
| Predict which users convert | Predict whether a carted product is bought within 24 hours, which matches the discount decision |
| Random Forest and XGBoost / LightGBM | Scikit-learn's boosted trees, which only narrowly beat logistic regression |
| Conversion prediction form | Discount simulator |

---

## Left to do
- [ ] Merge into `main` on GitHub
- [ ] Deploy the simulator to Streamlit Community Cloud
- [ ] Add the live link and a screenshot to the README
- [ ] Add learning log entries for version 2, in my own words

## Ideas for later
- [ ] Power BI report (only its Excel data file exists)
- [ ] Rebuild `dashboard/dashboard.html` with November data
- [ ] Use a different margin for each category in the simulator
- [ ] Test the model on a period without Black Friday
