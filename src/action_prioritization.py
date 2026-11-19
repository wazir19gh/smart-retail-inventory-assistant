import pandas as pd

def prioritize_inventory_actions(recommendations):
    df = recommendations.copy()
    def score(r):
        status = str(r.risk_status)
        ip = float(r.inventory_position)
        ltd = float(r.lead_time_demand) if pd.notna(r.lead_time_demand) else 0.0
        bo, lt = float(r.backorder_qty), float(r.lead_time_days)
        if status == "High stockout risk":
            gap = max(0.0, (ltd-ip)/max(ltd,1.0))
            return min(100.0, 35 + 30*gap + min(15,bo*3) + min(10,lt/2))
        if status == "Reorder recommended":
            target = float(r.target_stock)
            gap = max(0.0,(target-ip)/max(target,1.0))
            return min(79.0,45 + 20*gap + min(10,lt/3))
        if status == "Potential excess": return 35.0
        if status in ("No forecast demand - review","Forecast unavailable",
                      "Insufficient forecast horizon"): return 30.0
        return 10.0
    def band(status):
        if status == "High stockout risk": return "P1 - Immediate"
        if status == "Reorder recommended": return "P2 - Replenish"
        if status in ("Potential excess","No forecast demand - review",
                      "Forecast unavailable","Insufficient forecast horizon"): return "P3 - Review"
        return "Monitor"
    df["priority_score"] = df.apply(score, axis=1).round(1)
    df["priority"] = df["risk_status"].apply(band)
    order = {"P1 - Immediate":1,"P2 - Replenish":2,"P3 - Review":3,"Monitor":4}
    df["_ord"] = df.priority.map(order)
    df = df.sort_values(["_ord","priority_score","recommended_order_qty"],
                        ascending=[True,False,False]).drop(columns="_ord").reset_index(drop=True)
    df.insert(0,"action_rank",range(1,len(df)+1))
    return df

def build_priority_summary(queue):
    out = queue.groupby("priority").agg(
        sku_count=("sku_id","nunique"),
        total_recommended_order_qty=("recommended_order_qty","sum"),
        total_estimated_excess_qty=("estimated_excess_qty","sum")
    ).reset_index()
    order = {"P1 - Immediate":1,"P2 - Replenish":2,"P3 - Review":3,"Monitor":4}
    out["_ord"] = out.priority.map(order).fillna(99)
    return out.sort_values("_ord").drop(columns="_ord")
