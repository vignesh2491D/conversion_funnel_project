import pandas as pd
import sqlite3
from sqlalchemy import create_engine
import os

# ── CONFIG ──────────────────────────────────────────────────────────────
RAW_DATA_PATH = 'data/2019-Oct.csv'
CLEANED_DATA_PATH = 'data/cleaned_data.csv'
DB_PATH = 'data/funnel.db'

# ── STEP 1: EXTRACT ─────────────────────────────────────────────────────
def extract():
    print("📥 Loading raw data...")
    df = pd.read_csv(RAW_DATA_PATH)
    print(f"   Loaded {len(df):,} rows")
    return df

# ── STEP 2: TRANSFORM ───────────────────────────────────────────────────
def transform(df):
    print("🔧 Cleaning data...")
    df['category_code'] = df['category_code'].fillna('unknown')
    df['brand'] = df['brand'].fillna('unknown')
    df = df.dropna(subset=['user_session'])
    df['event_time'] = pd.to_datetime(df['event_time'], utc=True)
    df['hour'] = df['event_time'].dt.hour
    df['date'] = df['event_time'].dt.date
    print(f"   Cleaned data: {len(df):,} rows")
    return df

# ── STEP 3: LOAD ────────────────────────────────────────────────────────
def load(df):
    print("💾 Loading into database...")
    engine = create_engine(f'sqlite:///{DB_PATH}')
    chunk_size = 500000
    total = len(df)
    for i, start in enumerate(range(0, total, chunk_size)):
        chunk = df.iloc[start:start+chunk_size]
        chunk.to_sql('events', engine, if_exists='append' if i > 0 else 'replace', index=False)
        print(f"   {min(start+chunk_size, total):,} / {total:,} rows loaded")
    print(f"   Saved to {DB_PATH}")

# ── RUN PIPELINE ────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("🚀 Starting ETL Pipeline...")
    df = extract()
    df = transform(df)
    load(df)
    print("✅ Pipeline complete!")