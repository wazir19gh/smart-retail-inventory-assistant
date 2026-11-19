from pathlib import Path
from src.inventory_data import generate_simulated_inventory, load_and_validate_inventory

ROOT = Path(__file__).resolve().parent
sales = ROOT / "data/processed/sales_standardized.csv"
forecasts = ROOT / "outputs/forecasting/future_forecasts.csv"
output = ROOT / "data/processed/inventory_simulated.csv"

if not sales.exists(): raise FileNotFoundError(f"Missing {sales}")
if not forecasts.exists(): raise FileNotFoundError(f"Missing {forecasts}; run run_day5.py first")
generate_simulated_inventory(sales, forecasts, output)
df = load_and_validate_inventory(output)
print("DAY 6 COMPLETE")
print(f"Inventory records: {len(df):,}; SKUs: {df.sku_id.nunique():,}; stores: {df.store_id.nunique():,}")
print(f"Saved: {output}")
print(df.head(10).to_string(index=False))
