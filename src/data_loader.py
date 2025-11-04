import os
from typing import List, Dict
import pandas as pd
import numpy as np

# Load CSV and preprocess
def load_data(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Expected CSV dataset at {path}. Put your CSV file there.")
    df = pd.read_csv(path, parse_dates=["date", "update_timestamp"])
    # Normalize column names if needed
    df.columns = [c.strip() for c in df.columns]
    # Ensure required columns exist
    required = {"platform", "product_id", "brand", "model", "category", "date", "price",
                "promotion_flag", "promotion_type", "avg_review_score", "review_count",
                "sentiment_score", "return_rate", "complaint_rate", "price_volatility", "risk_score"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in CSV: {missing}")
    # Fill NA
    df["promotion_flag"] = df["promotion_flag"].astype(bool)
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.sort_values(["platform", "product_id", "date"]).reset_index(drop=True)
    # compute rolling volatility 7-day per product if not present or NaN
    if "price_volatility" not in df.columns or df["price_volatility"].isnull().any():
        df["price_volatility"] = df.groupby(["platform", "product_id"])["price"].transform(lambda s: s.rolling(7, min_periods=1).std().fillna(0))
    return df

def get_products_for_filters(df: pd.DataFrame, platform: str, category: str, start_date, end_date) -> List[Dict]:
    sub = df[(df["platform"] == platform) & (df["category"] == category) & (df["date"] >= start_date) & (df["date"] <= end_date)]
    # choose latest row per product
    last = sub.groupby("product_id").apply(lambda g: g.sort_values("date").iloc[-1]).reset_index(drop=True)
    out = last.sort_values(["review_count", "avg_review_score"], ascending=[False, False]).to_dict(orient="records")
    return out

def filter_df_time_range(df: pd.DataFrame, platform: str, product_id: str, start_date, end_date) -> pd.DataFrame:
    return df[(df["platform"] == platform) & (df["product_id"] == product_id) & (df["date"] >= start_date) & (df["date"] <= end_date)].copy()

def get_product_summary(df: pd.DataFrame, platform: str, product_id: str) -> Dict:
    sub = df[(df["platform"] == platform) & (df["product_id"] == product_id)]
    if sub.empty:
        return {}
    latest = sub.sort_values("date").iloc[-1].to_dict()
    # current price and KPI derivations
    current_price = float(latest.get("price", 0.0))
    avg_price = sub["price"].mean()
    lowest_price = sub["price"].min()
    volatility = float(sub["price"].std()) if sub["price"].count() > 1 else 0.0
    return_rate = float(latest.get("return_rate", 0.0))
    complaint_rate = float(latest.get("complaint_rate", 0.0))
    risk_score = float(latest.get("risk_score", 0.0))

    # make regret flag: if current price is lowest in data window and risk low
    regret_flag = (current_price <= lowest_price * 1.0001) and (risk_score < 40)

    return {
        "product_id": product_id,
        "brand": latest.get("brand"),
        "model": latest.get("model"),
        "category": latest.get("category"),
        "current_price": current_price,
        "avg_price": avg_price,
        "lowest_price": lowest_price,
        "price_volatility": volatility,
        "return_rate": return_rate,
        "complaint_rate": complaint_rate,
        "risk_score": risk_score,
        "regret_flag": regret_flag,
        "top_review_keywords": latest.get("top_review_keywords", ""),
        "avg_review_score": latest.get("avg_review_score", 0.0),
        "review_count": int(latest.get("review_count", 0))
    }
