import re
import pandas as pd

def select_m5_subset(sales_wide, selected_stores=None, max_items_per_store=None):
    df = sales_wide.copy()
    if selected_stores:
        df = df[df.store_id.isin(selected_stores)].copy()
    if max_items_per_store is not None:
        keep = []
        for _, g in df.groupby("store_id", sort=False):
            keep.extend(g.item_id.drop_duplicates().head(max_items_per_store).tolist())
        # item IDs are globally shared across stores; filter per store below.
        parts = []
        for store, g in df.groupby("store_id", sort=False):
            ids = g.item_id.drop_duplicates().head(max_items_per_store)
            parts.append(g[g.item_id.isin(ids)])
        df = pd.concat(parts, ignore_index=True) if parts else df.iloc[:0]
    return df

def m5_wide_to_long(sales_wide, calendar):
    day_cols = [c for c in sales_wide.columns if re.fullmatch(r"d_\d+", str(c))]
    if not day_cols: raise ValueError("No d_1, d_2, ... sales columns found.")
    id_cols = [c for c in sales_wide.columns if c not in day_cols]
    long = sales_wide.melt(id_vars=id_cols, value_vars=day_cols,
                           var_name="d", value_name="sales_qty")
    cal = calendar[["d", "date"]].copy()
    cal["date"] = pd.to_datetime(cal.date, errors="coerce")
    long = long.merge(cal, on="d", how="left", validate="many_to_one")
    long = long.rename(columns={"item_id": "sku_id"})
    long["sales_qty"] = pd.to_numeric(long.sales_qty, errors="coerce")
    standard = ["date", "sku_id", "sales_qty", "store_id"]
    return long[standard + [c for c in long.columns if c not in standard]]

def aggregate_standard_sales(df, frequency="D"):
    x = df.copy()
    x["date"] = pd.to_datetime(x.date, errors="coerce")
    x = x.dropna(subset=["date","sku_id","store_id","sales_qty"])
    x["date"] = x.date.dt.to_period(frequency).dt.to_timestamp()
    return (x.groupby(["date","sku_id","store_id"], as_index=False).sales_qty.sum()
             .sort_values(["store_id","sku_id","date"]).reset_index(drop=True))

def complete_daily_series(df, fill_missing_with_zero=True):
    """Complete SKU-store daily indexes. Zero-fill is appropriate for M5's daily sales panel."""
    outputs = []
    for (sku, store), g in df.groupby(["sku_id","store_id"]):
        g = g.sort_values("date").set_index("date")
        idx = pd.date_range(g.index.min(), g.index.max(), freq="D")
        g = g.reindex(idx)
        g.index.name = "date"
        g["sku_id"], g["store_id"] = sku, store
        if fill_missing_with_zero: g["sales_qty"] = g.sales_qty.fillna(0)
        outputs.append(g.reset_index())
    if not outputs: return df.iloc[:0].copy()
    return (pd.concat(outputs, ignore_index=True)[["date","sku_id","sales_qty","store_id"]]
            .sort_values(["store_id","sku_id","date"]).reset_index(drop=True))
