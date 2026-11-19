from pathlib import Path
import numpy as np
import pandas as pd

REQUIRED = ["sku_id", "store_id", "on_hand_qty", "on_order_qty", "backorder_qty", "lead_time_days"]

def generate_simulated_inventory(sales_path, forecasts_path, output_path, seed=42):
    sales = pd.read_csv(sales_path)
    fc = pd.read_csv(forecasts_path)
    for c in ["sku_id", "store_id", "date", "sales_qty"]:
        if c not in sales: raise ValueError(f"Sales file missing {c}")
    for c in ["sku_id", "store_id", "date", "forecast_qty"]:
        if c not in fc: raise ValueError(f"Forecast file missing {c}")

    sales["date"] = pd.to_datetime(sales["date"], errors="coerce", dayfirst=True)
    sales["sales_qty"] = pd.to_numeric(sales["sales_qty"], errors="coerce").fillna(0).clip(lower=0)
    recent = sales.sort_values("date").groupby(["sku_id", "store_id"]).tail(56)
    avg = recent.groupby(["sku_id", "store_id"])["sales_qty"].mean().rename("avg_daily").reset_index()
    keys = fc[["sku_id", "store_id"]].drop_duplicates().sort_values(["store_id", "sku_id"])
    keys = keys.merge(avg, on=["sku_id", "store_id"], how="left").fillna({"avg_daily": 0})

    rng = np.random.default_rng(seed)
    cover = rng.choice([2, 5, 9, 16, 25, 40], len(keys), p=[.10, .16, .22, .24, .18, .10])
    on_hand = np.maximum(0, np.round(keys.avg_daily.to_numpy() * cover * rng.uniform(.75, 1.25, len(keys)))).astype(int)
    on_order = np.round(keys.avg_daily.to_numpy() * rng.choice([0, 0, 3, 7], len(keys))).astype(int)
    out = keys[["sku_id", "store_id"]].copy()
    out["on_hand_qty"] = on_hand
    out["on_order_qty"] = on_order
    out["backorder_qty"] = rng.choice([0, 0, 0, 1, 2, 3], len(keys))
    out["lead_time_days"] = rng.integers(3, 15, len(keys))
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    return out

def load_and_validate_inventory(path):
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df]
    if missing: raise ValueError(f"Inventory file missing columns: {missing}")
    df = df[REQUIRED].copy()
    for c in ["sku_id", "store_id"]:
        df[c] = df[c].astype(str).str.strip()
        if df[c].eq("").any(): raise ValueError(f"{c} contains blank values")
    for c in ["on_hand_qty", "on_order_qty", "backorder_qty", "lead_time_days"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        if df[c].isna().any() or (df[c] < 0).any(): raise ValueError(f"{c} must be numeric, non-null and nonnegative")
    if (df.lead_time_days < 1).any() or (df.lead_time_days % 1 != 0).any():
        raise ValueError("lead_time_days must be a positive whole number")
    if df.duplicated(["sku_id", "store_id"]).any(): raise ValueError("Duplicate SKU/store inventory records")
    return df
