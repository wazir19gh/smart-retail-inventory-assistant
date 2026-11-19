import numpy as np
import pandas as pd


def assess_inventory(
    forecasts,
    inventory,
    service_z=1.65,
    review_period_days=7,
    excess_cover_days=28
):
    """
    Assess inventory risk using SKU-level daily forecasts.

    Inventory position = on_hand + on_order - backorders
    Lead-time demand = forecast demand over supplier lead time
    Safety stock = z * (0.5 * average lead-time daily forecast)
                   * sqrt(lead_time_days)

    The safety-stock calculation is a prototype proxy, not a
    statistically calibrated service-level guarantee.
    """

    required = ["sku_id", "store_id", "date", "forecast_qty"]
    missing = [c for c in required if c not in forecasts.columns]

    if missing:
        raise ValueError(f"Forecast file missing columns: {missing}")

    fc = forecasts[required].copy()

    # Standardized project dates are in ISO format.
    fc["date"] = pd.to_datetime(
        fc["date"], errors="coerce", dayfirst=False
    )

    fc["forecast_qty"] = pd.to_numeric(
        fc["forecast_qty"], errors="coerce"
    ).fillna(0).clip(lower=0)

    fc = fc.dropna(subset=["date"])

    output = []

    for r in inventory.itertuples(index=False):

        g = fc[
            (fc["sku_id"] == r.sku_id) &
            (fc["store_id"] == r.store_id)
        ].sort_values("date")

        inventory_position = float(
            r.on_hand_qty + r.on_order_qty - r.backorder_qty
        )

        if g.empty:
            output.append({
                "sku_id": r.sku_id,
                "store_id": r.store_id,
                "inventory_position": inventory_position,
                "risk_status": "Forecast unavailable",
                "recommended_order_qty": 0,
                "explanation": "No matching forecast rows"
            })
            continue

        lt = int(r.lead_time_days)

        # Do not assess using an incomplete forecast horizon.
        required_horizon = lt + review_period_days

        if len(g) < required_horizon:
            output.append({
                "sku_id": r.sku_id,
                "store_id": r.store_id,
                "inventory_position": inventory_position,
                "lead_time_days": lt,
                "risk_status": "Insufficient forecast horizon",
                "recommended_order_qty": 0,
                "explanation": (
                    f"Need {required_horizon} forecast days, "
                    f"but only {len(g)} are available"
                )
            })
            continue

        total_forecast = float(g["forecast_qty"].sum())

        # A zero-demand forecast should not automatically mean healthy.
        if total_forecast <= 0:
            output.append({
                "sku_id": r.sku_id,
                "store_id": r.store_id,
                "inventory_position": inventory_position,
                "lead_time_days": lt,
                "lead_time_demand": 0,
                "safety_stock": 0,
                "reorder_point": 0,
                "days_of_cover": np.nan,
                "risk_status": "No forecast demand - review",
                "recommended_order_qty": 0,
                "explanation": (
                    "Forecast is zero throughout the available horizon. "
                    "Review intermittent demand, SKU activity and "
                    "forecast model output before making an inventory decision."
                )
            })
            continue

        lead_demand = float(
            g.head(lt)["forecast_qty"].sum()
        )

        review_demand = float(
            g.head(lt + review_period_days)["forecast_qty"].sum()
        )

        # Use only the available forecast horizon for excess assessment.
        effective_excess_days = min(excess_cover_days, len(g))

        excess_demand = float(
            g.head(effective_excess_days)["forecast_qty"].sum()
        )

        avg_daily_demand = lead_demand / lt

        # Prototype safety-stock approximation.
        safety_stock = (
            service_z
            * (0.5 * avg_daily_demand)
            * np.sqrt(lt)
        )

        reorder_point = lead_demand + safety_stock

        target_stock = review_demand + safety_stock

        days_of_cover = (
            inventory_position /
            float(g.head(lt)["forecast_qty"].mean())
            if float(g.head(lt)["forecast_qty"].mean()) > 0
            else np.nan
        )

        if inventory_position < lead_demand:

            status = "High stockout risk"

            explanation = (
                "Inventory position is below forecast demand "
                "during supplier lead time"
            )

        elif inventory_position <= reorder_point:

            status = "Reorder recommended"

            explanation = (
                "Inventory position is at or below the reorder point"
            )

        elif inventory_position > excess_demand + safety_stock:

            status = "Potential excess"

            explanation = (
                f"Inventory position exceeds the total forecast demand "
                f"over the available {effective_excess_days}-day "
                f"assessment window plus safety stock"
            )

        else:

            status = "Healthy"

            explanation = (
                "Inventory position is above reorder point and "
                "below the excess-stock threshold"
            )

        recommended_order_qty = 0

        if status in [
            "High stockout risk",
            "Reorder recommended"
        ]:
            recommended_order_qty = int(
                np.ceil(max(0, target_stock - inventory_position))
            )

        output.append({
            "sku_id": r.sku_id,
            "store_id": r.store_id,
            "on_hand_qty": float(r.on_hand_qty),
            "on_order_qty": float(r.on_order_qty),
            "backorder_qty": float(r.backorder_qty),
            "lead_time_days": lt,
            "inventory_position": round(inventory_position, 2),
            "lead_time_demand": round(lead_demand, 2),
            "safety_stock": round(float(safety_stock), 2),
            "reorder_point": round(float(reorder_point), 2),
            "target_stock": round(float(target_stock), 2),
            "days_of_cover": (
                round(float(days_of_cover), 1)
                if np.isfinite(days_of_cover) else np.nan
            ),
            "risk_status": status,
            "recommended_order_qty": recommended_order_qty,
            "explanation": explanation
        })

    return pd.DataFrame(output)
