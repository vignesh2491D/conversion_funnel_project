# Customer Conversion Funnel — Progress Tracker

A live checklist of what's done, what's in progress, and what's next.
Updated as we go. Each item links to relevant files or notebooks once they exist.

---

## Phase 0 — Setup
- [x] Project folder structure (data/, notebooks/, src/, app/, dashboard/)
- [x] Git repo initialized & pushed to GitHub
- [x] Progress tracker created (PROGRESS.md)
- [x] Learning log file created (reports/learning_log.md)
- [ ] Python virtual environment set up
- [ ] requirements.txt created
- [ ] Dataset chosen and downloaded
- [ ] Initial README updated with one-line problem statement

## Phase 1 — Load & Understand the Data
- [ ] Load a sample of the raw data into a pandas DataFrame
- [ ] Inspect: row count, columns, data types, null counts, date range
- [ ] Save sampled dataset as parquet for fast iteration
- [ ] Document findings in notebooks/01_eda.ipynb

## Phase 2 — Clean & Preprocess
- [ ] Handle nulls in critical columns (user_session, event_type)
- [ ] Standardize event_time to datetime
- [ ] Split category_code into hierarchy levels
- [ ] Filter implausible prices and outliers
- [ ] Deduplicate near-duplicate events
- [ ] Add derived time columns (hour, day_of_week, is_weekend)
- [ ] Save cleaned dataset to data/processed/events_clean.parquet
- [ ] Document every cleaning decision in reports/data_dictionary.md

## Phase 3 — Build the Funnel
- [ ] Define funnel stages explicitly (view → cart → purchase)
- [ ] Compute session-level funnel
- [ ] Compute user-level funnel
- [ ] Calculate conversion rates and drop-off rates per stage
- [ ] Slice by category, brand, price band, hour, day of week
- [ ] Visualize the funnel (bar / sankey)
- [ ] Document funnel logic in src/funnel_analysis.py

## Phase 4 — SQL Layer
- [ ] Load events_clean.parquet into DuckDB
- [ ] Reproduce the funnel using SQL
- [ ] Write segment-level conversion queries
- [ ] Save final queries in sql/funnel_queries.sql

## Phase 5 — Predictive Model
- [ ] Engineer features at session level (no leakage)
- [ ] Define target variable (purchased = 0/1)
- [ ] Train/test split BY TIME (not random)
- [ ] Baseline: Logistic Regression
- [ ] Compare: Random Forest
- [ ] Compare: XGBoost / LightGBM
- [ ] Evaluate with ROC-AUC, PR-AUC, calibration plot
- [ ] Save best model to models/model.pkl
- [ ] Document modeling in notebooks/03_modeling.ipynb

## Phase 6 — Power BI Dashboard
- [ ] Export aggregated data for Power BI
- [ ] Build Overview page (KPIs + funnel)
- [ ] Build Segment deep-dive page
- [ ] Build Drop-off analysis page
- [ ] Save .pbix and screenshots in dashboard/

## Phase 7 — Streamlit App
- [ ] Build conversion-probability prediction app (app/app.py)
- [ ] Add SHAP-based explanation panel
- [ ] Deploy to Streamlit Community Cloud
- [ ] Add live URL to README

## Phase 8 — Documentation & Polish
- [ ] Final README with screenshots and live links
- [ ] Insights summary document (reports/insights_summary.md)
- [ ] Data dictionary completed
- [ ] At least one unit test in tests/
- [ ] Final commit and push

---

**Current focus:** Phase 0 — Step: set up Python virtual environment
