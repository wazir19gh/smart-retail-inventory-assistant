from pathlib import Path
import pandas as pd
from src.inventory_data import load_and_validate_inventory
from src.inventory_analysis import assess_inventory

ROOT = Path(__file__).resolve().parent
fc_path = ROOT / "outputs/forecasting/future_forecasts.csv"
inv_path = ROOT / "data/processed/inventory_simulated.csv"
out_dir = ROOT / "outputs/inventory"
out_path = out_dir / "inventory_risk_assessment.csv"

if not fc_path.exists(): raise FileNotFoundError(f"Missing {fc_path}; run run_day5.py first")
if not inv_path.exists(): raise FileNotFoundError(f"Missing {inv_path}; run run_day6.py first")
fc = pd.read_csv(fc_path)
inv = load_and_validate_inventory(inv_path)
result = assess_inventory(fc, inv)
out_dir.mkdir(parents=True, exist_ok=True)
result.to_csv(out_path, index=False)
print("DAY 7 COMPLETE")
print(f"SKUs assessed: {len(result):,}")
print("\\nRisk distribution:")
print(result.risk_status.value_counts(dropna=False).to_string())
print(f"\\nSaved: {out_path}")
print(result.head(15).to_string(index=False))
