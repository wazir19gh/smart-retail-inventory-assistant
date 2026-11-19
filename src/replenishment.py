import math
import numpy as np
import pandas as pd

def _pack_round(qty, pack):
    qty, pack = max(0.0, float(qty)), max(1, int(pack))
    return 0 if qty == 0 else int(math.ceil(qty / pack) * pack)

def build_replenishment_recommendations(risk_assessment, inventory, forecasts,
                                        review_period_days=7, excess_cover_days=28):
    risk, inv, fc = risk_assessment.copy(), inventory.copy(), forecasts.copy()
    specs = [
        (risk, ["sku_id","store_id","inventory_position","risk_status","lead_time_days"], "risk"),
        (inv, ["sku_id","store_id","on_hand_qty","on_order_qty","backorder_qty","lead_time_days"], "inventory"),
        (fc, ["sku_id","store_id","date","forecast_qty"], "forecast"),
    ]
    for frame, cols, name in specs:
        missing = [c for c in cols if c not in frame]
        if missing: raise ValueError(f"{name} file missing columns: {missing}")
        frame["sku_id"] = frame["sku_id"].astype(str).str.strip()
        frame["store_id"] = frame["store_id"].astype(str).str.strip()
    fc["date"] = pd.to_datetime(fc.date, errors="coerce", dayfirst=False)
    fc["forecast_qty"] = pd.to_numeric(fc.forecast_qty, errors="coerce").fillna(0).clip(lower=0)
    fc = fc.dropna(subset=["date"])
    for col in ["min_order_qty", "pack_size"]:
        if col not in inv: inv[col] = 1
        inv[col] = pd.to_numeric(inv[col], errors="coerce").fillna(1).clip(lower=1)
    cols = ["sku_id","store_id","on_hand_qty","on_order_qty","backorder_qty",
            "lead_time_days","min_order_qty","pack_size"]
    merged = risk.merge(inv[cols], on=["sku_id","store_id"], how="left",
                        validate="one_to_one", suffixes=("", "_inv"))
    rows = []
    for r in merged.itertuples(index=False):
        sku, store = str(r.sku_id), str(r.store_id)
        status, ip, lt = str(r.risk_status), float(r.inventory_position), int(r.lead_time_days)
        g = fc[(fc.sku_id == sku) & (fc.store_id == store)].sort_values("date")
        horizon_demand = float(g.forecast_qty.sum())
        ltd0, ss0, target0 = (getattr(r, "lead_time_demand", np.nan),
                              getattr(r, "safety_stock", 0),
                              getattr(r, "target_stock", np.nan))
        ltd = float(ltd0) if pd.notna(ltd0) else np.nan
        ss = float(ss0) if pd.notna(ss0) else 0.0
        target = float(target0) if pd.notna(target0) else np.nan
        if not np.isfinite(target): target = max(0.0, (ltd if np.isfinite(ltd) else 0.0) + ss)
        raw = max(0.0, target - ip)
        minimum, pack = int(math.ceil(r.min_order_qty)), int(math.ceil(r.pack_size))
        order, excess = 0, 0.0
        if status in ("High stockout risk", "Reorder recommended"):
            if raw > 0:
                order = max(_pack_round(raw, pack), minimum)
                action = "Place replenishment order"
                reason = f"Inventory position ({ip:.1f}) is below target stock ({target:.1f})."
            else:
                action = "Review replenishment requirement"
                reason = "Risk flag exists, but calculated order quantity is zero."
        elif status == "Potential excess":
            excess = max(0.0, ip - horizon_demand - ss)
            action = "Review excess stock; pause new replenishment"
            reason = f"Estimated excess above available forecast-horizon demand plus safety stock: {excess:.1f} units."
        elif status == "No forecast demand - review":
            action = "Review SKU activity and forecast"
            reason = "No demand is forecast in the available horizon; review SKU lifecycle and intermittent demand."
        elif status in ("Forecast unavailable", "Insufficient forecast horizon"):
            action = "Resolve forecast data issue"
            reason = "Do not replenish automatically until forecast coverage is adequate."
        else:
            action = "Monitor inventory"
            reason = "Inventory is within the prototype healthy range."
        rows.append({
            "sku_id":sku, "store_id":store, "risk_status":status,
            "on_hand_qty":float(r.on_hand_qty), "on_order_qty":float(r.on_order_qty),
            "backorder_qty":float(r.backorder_qty), "inventory_position":round(ip,2),
            "lead_time_days":lt, "lead_time_demand":round(ltd,2) if np.isfinite(ltd) else np.nan,
            "safety_stock":round(ss,2), "target_stock":round(target,2),
            "forecast_horizon_demand":round(horizon_demand,2), "raw_order_qty":round(raw,2),
            "min_order_qty":minimum, "pack_size":pack, "recommended_order_qty":int(order),
            "estimated_excess_qty":round(excess,2), "recommended_action":action,
            "recommendation_reason":reason
        })
    return pd.DataFrame(rows)
