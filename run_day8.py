from pathlib import Path
import pandas as pd
from src.replenishment import build_replenishment_recommendations
ROOT=Path(__file__).resolve().parent
paths={
 "risk":ROOT/"outputs/inventory/inventory_risk_assessment.csv",
 "inventory":ROOT/"data/processed/inventory_simulated.csv",
 "forecast":ROOT/"outputs/forecasting/future_forecasts.csv"
}
for p in paths.values():
    if not p.exists(): raise FileNotFoundError(f"Missing input: {p}. Complete Days 5-7 first.")
result=build_replenishment_recommendations(
 pd.read_csv(paths["risk"]),pd.read_csv(paths["inventory"]),pd.read_csv(paths["forecast"]),
 review_period_days=7,excess_cover_days=28)
out=ROOT/"outputs/inventory/replenishment_recommendations.csv"
out.parent.mkdir(parents=True,exist_ok=True); result.to_csv(out,index=False)
print("DAY 8 COMPLETE")
print(f"SKUs processed: {len(result)}")
print("\\nAction counts:")
print(result.recommended_action.value_counts().to_string())
print(f"\\nTotal suggested order units: {int(result.recommended_order_qty.sum())}")
print(f"Saved: {out}")
print(result.head(15).to_string(index=False))
