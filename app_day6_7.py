from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
risk_path = ROOT / "outputs/inventory/inventory_risk_assessment.csv"
fc_path = ROOT / "outputs/forecasting/future_forecasts.csv"
st.set_page_config(page_title="Smart Retail Inventory Assistant", layout="wide")
st.title("Smart Retail Inventory Assistant")
st.caption("Inventory risk and replenishment signals — Week 2 prototype")

if not risk_path.exists():
    st.warning("Run python run_day6.py and python run_day7.py first.")
    st.stop()

risk = pd.read_csv(risk_path)
fc = pd.read_csv(fc_path) if fc_path.exists() else pd.DataFrame()
with st.sidebar:
    st.header("Filters")
    stores = sorted(risk.store_id.astype(str).unique())
    store = st.selectbox("Select store", stores)
    view = risk[risk.store_id.astype(str) == store]
    sku = st.selectbox("Select SKU", sorted(view.sku_id.astype(str).unique()))
counts = view.risk_status.value_counts()
a, b, c, d = st.columns(4)
a.metric("SKUs assessed", len(view))
b.metric("High stockout risk", int(counts.get("High stockout risk", 0)))
c.metric("Reorder recommended", int(counts.get("Reorder recommended", 0)))
d.metric("Potential excess", int(counts.get("Potential excess", 0)))
st.subheader("Inventory risk overview")
st.bar_chart(counts)
r = view[view.sku_id.astype(str) == sku].iloc[0]
st.subheader(f"Inventory assessment — {sku}")
a, b, c, d = st.columns(4)
a.metric("Inventory position", f"{r.get('inventory_position', 0):,.0f}")
b.metric("Lead-time demand", f"{r.get('lead_time_demand', 0):,.1f}")
c.metric("Reorder point", f"{r.get('reorder_point', 0):,.1f}")
d.metric("Suggested order quantity", f"{r.get('recommended_order_qty', 0):,.0f}")
st.write(f"**Risk status:** {r.risk_status}")
st.write(r.get("explanation", ""))
st.caption("Inventory quantities are simulated for the M5 demonstration. Recommendations are prototype decision-support estimates, not purchase orders.")
if not fc.empty:
    f = fc[(fc.sku_id.astype(str) == sku) & (fc.store_id.astype(str) == store)].copy()
    if not f.empty:
        f["date"] = pd.to_datetime(f.date, errors="coerce", dayfirst=True)
        f = f.dropna(subset=["date"]).sort_values("date").set_index("date")
        st.subheader("Next 28 days of forecast demand")
        st.line_chart(f.forecast_qty)
st.subheader("SKU-level inventory recommendations")
cols = [c for c in ["sku_id", "on_hand_qty", "on_order_qty", "backorder_qty", "lead_time_days",
                    "inventory_position", "lead_time_demand", "reorder_point", "risk_status",
                    "recommended_order_qty"] if c in view.columns]
st.dataframe(view[cols], use_container_width=True, hide_index=True)
