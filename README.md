# Customer Conversion Funnel Analysis & Prediction System

> An end-to-end data project showcasing a journey from Business Analyst to Data Engineer — built on 42 million real e-commerce events.

---

## 🎯 Project Overview

This project analyses customer behaviour on an e-commerce platform to:
- Identify where users drop off in the purchase journey
- Predict which users are likely to convert
- Automate data ingestion through a production-style ETL pipeline

---

## 🏗️ Architecture (BA → DE Journey)

Raw CSV (42M rows) → ETL Pipeline → SQLite Database → SQL Analysis → ML Model → Streamlit App + Dashboard

---

## 📊 Key Insights

- **2.27%** of viewers add to cart — biggest drop-off point
- **80.18%** of cart users complete purchase — healthy conversion
- **Smartphones** generate $157M revenue — top category by far
- **Peak conversion hour: 8–10 AM UTC** — best time for promotions
- **Apple & Samsung** among top converting brands (3.6–3.8%)

---

## 🔧 Tech Stack

| Layer | Tools |
|---|---|
| Data Processing | Python, Pandas, NumPy |
| Database | SQLite, SQLAlchemy |
| Pipeline | Custom ETL (Extract → Transform → Load) |
| Analysis | SQL, Jupyter Notebooks |
| Machine Learning | Scikit-learn (Logistic Regression) |
| Visualisation | Matplotlib, Seaborn, Plotly |
| Deployment | Streamlit |
| Version Control | Git, GitHub |

---

## 📁 Project Structure

conversion_funnel_project/
├── data/
│   ├── 2019-Oct.csv          # Raw data (42M rows)
│   ├── cleaned_data.csv      # Cleaned dataset
│   └── funnel.db             # SQLite database
├── notebooks/
│   ├── 01_data_cleaning_and_funnel.ipynb
│   └── 02_sql_analysis.ipynb
├── src/
│   └── pipeline.py           # ETL pipeline
├── app/
│   ├── app.py                # Streamlit app
│   ├── model.pkl             # Trained ML model
│   └── scaler.pkl            # Feature scaler
├── dashboard/
│   └── dashboard.html        # Interactive dashboard
├── requirements.txt
└── README.md

---

## 🚀 How to Run

# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/conversion_funnel_project.git
cd conversion_funnel_project

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run ETL pipeline
python src/pipeline.py

# 5. Launch Streamlit app
streamlit run app/app.py

---

## 🤖 ML Model Performance

- **Algorithm:** Logistic Regression (class-balanced)
- **Accuracy:** 82%
- **Recall (buyers):** 53% — catches over half of real buyers
- **Key features:** cart additions and unique products viewed are strongest predictors

---

## 👤 About

Built by **Vignesh** as a portfolio project to demonstrate end-to-end data skills — from business analysis to data engineering.