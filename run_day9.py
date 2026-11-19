from pathlib import Path
import pandas as pd
from src.action_prioritization import prioritize_inventory_actions,build_priority_summary
ROOT=Path(__file__).resolve().parent
inp=ROOT/"outputs/inventory/replenishment_recommendations.csv"
if not inp.exists(): raise FileNotFoundError("Run python run_day8.py first.")
queue=prioritize_inventory_actions(pd.read_csv(inp))
summary=build_priority_summary(queue)
outdir=ROOT/"outputs/inventory"; outdir.mkdir(parents=True,exist_ok=True)
qfile=outdir/"prioritized_action_queue.csv"; sfile=outdir/"priority_summary.csv"
queue.to_csv(qfile,index=False); summary.to_csv(sfile,index=False)
print("DAY 9 COMPLETE")
print("\\nPriority counts:")
print(queue.priority.value_counts().to_string())
print("\\nPriority summary:")
print(summary.to_string(index=False))
print(f"\\nSaved: {qfile}")
print(f"Saved: {sfile}")
print(queue[["action_rank","sku_id","risk_status","priority","priority_score",
             "recommended_order_qty","recommended_action"]].head(15).to_string(index=False))
