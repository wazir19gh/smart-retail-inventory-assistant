# src/upload_validation.py

import pandas as pd


SALES_REQUIRED = {"date", "sku_id", "sales_qty"}
INVENTORY_REQUIRED = {"sku_id", "on_hand_qty", "lead_time_days"}

INVENTORY_OPTIONAL_DEFAULTS = {
    "on_order_qty": 0.0,
    "backorder_qty": 0.0,
}


def validate_sales_upload(
    uploaded_file,
    default_store="STORE_1",
):
    """Read, validate and standardise an uploaded sales CSV."""

    df = pd.read_csv(uploaded_file)
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = SALES_REQUIRED - set(df.columns)
    if missing:
        raise ValueError(
            f"Sales CSV is missing required columns: {sorted(missing)}"
        )

    if "store_id" not in df.columns:
        df["store_id"] = default_store

    df = df[["date", "sku_id", "sales_qty", "store_id"]].copy()

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["sku_id"] = df["sku_id"].astype("string").str.strip()
    df["store_id"] = df["store_id"].astype("string").str.strip()
    df["sales_qty"] = pd.to_numeric(df["sales_qty"], errors="coerce")

    errors = []

    if df["date"].isna().any():
        errors.append(
            f"{int(df['date'].isna().sum())} rows have invalid dates."
        )

    if df["sku_id"].isna().any() or (df["sku_id"] == "").any():
        errors.append("Sales CSV contains missing or blank SKU identifiers.")

    if df["store_id"].isna().any() or (df["store_id"] == "").any():
        errors.append("Sales CSV contains missing or blank store identifiers.")

    if df["sales_qty"].isna().any():
        errors.append(
            f"{int(df['sales_qty'].isna().sum())} rows have invalid sales quantities."
        )

    if (df["sales_qty"].dropna() < 0).any():
        errors.append("Sales quantities cannot be negative.")

    duplicate_count = int(
        df.duplicated(["date", "sku_id", "store_id"]).sum()
    )
    if duplicate_count:
        errors.append(
            f"Sales CSV contains {duplicate_count} duplicate "
            "date-SKU-store combinations."
        )

    if errors:
        raise ValueError("\n".join(errors))

    df["date"] = df["date"].dt.normalize()
    df["sales_qty"] = df["sales_qty"].astype(float)

    df = (
        df.groupby(
            ["date", "sku_id", "store_id"],
            as_index=False,
            observed=True,
        )["sales_qty"]
        .sum()
    )

    df = df.sort_values(
        by=["store_id", "sku_id", "date"],
        ascending=[True, True, True],
    ).reset_index(drop=True)

    return df


def validate_inventory_upload(
    uploaded_file,
    sales_df,
    default_store="STORE_1",
):
    """Read, validate and standardise an uploaded inventory CSV."""

    inv = pd.read_csv(uploaded_file)
    inv.columns = [str(c).strip().lower() for c in inv.columns]

    missing = INVENTORY_REQUIRED - set(inv.columns)
    if missing:
        raise ValueError(
            f"Inventory CSV is missing required columns: {sorted(missing)}"
        )

    if "store_id" not in inv.columns:
        inv["store_id"] = default_store

    for col, default_value in INVENTORY_OPTIONAL_DEFAULTS.items():
        if col not in inv.columns:
            inv[col] = default_value

    columns = [
        "sku_id",
        "store_id",
        "on_hand_qty",
        "on_order_qty",
        "backorder_qty",
        "lead_time_days",
    ]
    inv = inv[columns].copy()

    inv["sku_id"] = inv["sku_id"].astype("string").str.strip()
    inv["store_id"] = inv["store_id"].astype("string").str.strip()

    numeric_cols = [
        "on_hand_qty",
        "on_order_qty",
        "backorder_qty",
        "lead_time_days",
    ]

    for col in numeric_cols:
        inv[col] = pd.to_numeric(inv[col], errors="coerce")

    errors = []

    if inv["sku_id"].isna().any() or (inv["sku_id"] == "").any():
        errors.append("Inventory CSV contains missing or blank SKU identifiers.")

    if inv["store_id"].isna().any() or (inv["store_id"] == "").any():
        errors.append("Inventory CSV contains missing or blank store identifiers.")

    for col in numeric_cols:
        if inv[col].isna().any():
            errors.append(f"Inventory column '{col}' contains invalid values.")

    for col in ["on_hand_qty", "on_order_qty", "backorder_qty"]:
        if (inv[col].dropna() < 0).any():
            errors.append(f"Inventory column '{col}' cannot contain negative values.")

    if (inv["lead_time_days"].dropna() <= 0).any():
        errors.append("lead_time_days must be greater than zero.")

    duplicate_count = int(inv.duplicated(["sku_id", "store_id"]).sum())
    if duplicate_count:
        errors.append(
            f"Inventory CSV contains {duplicate_count} duplicate SKU-store records."
        )

    if errors:
        raise ValueError("\n".join(errors))

    sales_keys = sales_df[["sku_id", "store_id"]].drop_duplicates()
    inventory_keys = inv[["sku_id", "store_id"]].drop_duplicates()

    missing_inventory = sales_keys.merge(
        inventory_keys,
        on=["sku_id", "store_id"],
        how="left",
        indicator=True,
    )
    missing_inventory = missing_inventory[
        missing_inventory["_merge"] == "left_only"
    ]

    if not missing_inventory.empty:
        examples = missing_inventory[
            ["sku_id", "store_id"]
        ].head(10).to_dict("records")

        raise ValueError(
            f"Inventory data is missing {len(missing_inventory)} "
            f"SKU-store combinations present in sales. Examples: {examples}"
        )

    extra_inventory = inventory_keys.merge(
        sales_keys,
        on=["sku_id", "store_id"],
        how="left",
        indicator=True,
    )
    extra_inventory_count = int(
        (extra_inventory["_merge"] == "left_only").sum()
    )

    return inv.sort_values(
        ["store_id", "sku_id"]
    ).reset_index(drop=True), extra_inventory_count
