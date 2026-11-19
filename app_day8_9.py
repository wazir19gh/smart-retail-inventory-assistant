from pathlib import Path
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parent
Q=ROOT/"outputs/inventory/prioritized_action_queue.csv"
S=ROOT/"outputs/inventory/priority_summary.csv"
st.set_page_config(page_title="Retail Inventory Action Centre",layout="wide")
st.title("Smart Retail Inventory Assistant")
st.caption("Days 8-9: replenishment recommendations and prioritised action queue")
if not Q.exists():
 st.warning("Run python run_day8.py and python run_day9.py first."); st.stop()
df=pd.read_csv(Q); summary=pd.read_csv(S) if S.exists() else pd.DataFrame()
with st.sidebar:
 st.header("Filters")
 stores=sorted(df.store_id.astype(str).unique())
 store=st.selectbox("Store",stores)
 priorities=["All"]+sorted(df.priority.dropna().unique().tolist())
 priority=st.selectbox("Priority",priorities)
 search=st.text_input("Search SKU","")
store_df=df[df.store_id.astype(str)==store].copy()
view=store_df.copy()
if priority!="All": view=view[view.priority==priority]
if search.strip(): view=view[view.sku_id.astype(str).str.contains(search.strip(),case=False)]
c1,c2,c3,c4=st.columns(4)
c1.metric("P1 immediate",int((store_df.priority=="P1 - Immediate").sum()))
c2.metric("P2 replenish",int((store_df.priority=="P2 - Replenish").sum()))
c3.metric("P3 review",int((store_df.priority=="P3 - Review").sum()))
c4.metric("Suggested order units",f"{int(store_df.recommended_order_qty.sum()):,}")
st.subheader("Priority distribution")
if not summary.empty: st.bar_chart(summary.set_index("priority")["sku_count"])
st.subheader("Prioritised action queue")
cols=["action_rank","sku_id","priority","priority_score","risk_status",
      "inventory_position","lead_time_demand","recommended_order_qty",
      "estimated_excess_qty","recommended_action"]
st.dataframe(view[cols],use_container_width=True,hide_index=True)
st.subheader("SKU recommendation detail")
if not view.empty:
 sku=st.selectbox("Select SKU",view.sku_id.astype(str).tolist())
 r=view[view.sku_id.astype(str)==sku].iloc[0]
 st.write(f"**Priority:** {r.priority} (score {r.priority_score})")
 st.write(f"**Action:** {r.recommended_action}")
 st.write(str(r.recommendation_reason))
 st.write(f"**Suggested order quantity:** {int(r.recommended_order_qty)} units")
else: st.info("No SKUs match the selected filters.")
st.caption("Rule-based decision support using simulated inventory; not a purchase order or guaranteed stockout prediction.")
