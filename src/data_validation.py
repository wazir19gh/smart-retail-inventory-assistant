REQUIRED = {"date", "sku_id", "sales_qty", "store_id"}

def validate_sales_schema(df):
    missing = REQUIRED - set(df.columns)
    if missing: raise ValueError(f"Missing required columns: {sorted(missing)}")
    return {
        "rows": len(df),
        "null_dates": int(df.date.isna().sum()),
        "null_skus": int(df.sku_id.isna().sum()),
        "null_stores": int(df.store_id.isna().sum()),
        "null_sales": int(df.sales_qty.isna().sum()),
        "negative_sales": int((df.sales_qty < 0).sum()),
        "duplicate_date_sku_store": int(df.duplicated(["date","sku_id","store_id"]).sum()),
        "n_skus": int(df.sku_id.nunique()),
        "n_stores": int(df.store_id.nunique()),
        "date_min": str(df.date.min()),
        "date_max": str(df.date.max())
    }

def print_validation_report(report):
    print("\nVALIDATION REPORT")
    for k, v in report.items(): print(f"{k}: {v}")
