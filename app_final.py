# app_final.py

from pathlib import Path
import subprocess
import sys

import pandas as pd
import streamlit as st

from src.upload_validation import (
    validate_sales_upload,
    validate_inventory_upload,
)


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
INVENTORY_OUTPUT_DIR = BASE_DIR / "outputs" / "inventory"
FORECAST_OUTPUT_DIR = BASE_DIR / "outputs" / "forecasting"

SALES_PATH = PROCESSED_DIR / "sales_standardized.csv"
INVENTORY_PATH = PROCESSED_DIR / "inventory_simulated.csv"

ACTION_QUEUE_PATH = INVENTORY_OUTPUT_DIR / "prioritized_action_queue.csv"
REPLENISHMENT_PATH = INVENTORY_OUTPUT_DIR / "replenishment_recommendations.csv"
RISK_PATH = INVENTORY_OUTPUT_DIR / "inventory_risk_assessment.csv"
FORECAST_PATH = FORECAST_OUTPUT_DIR / "future_forecasts.csv"


st.set_page_config(
    page_title="Smart Retail Inventory Assistant",
    page_icon="📦",
    layout="wide",
)

st.title("Smart Retail Inventory Assistant")
st.caption(
    "Demand forecasting, inventory risk assessment and "
    "prioritised replenishment recommendations"
)


# ---------------------------------------------------------
# Utility functions
# ---------------------------------------------------------

def run_script(script_name):
    """Execute an existing project script and return its output."""

    script_path = BASE_DIR / script_name

    if not script_path.exists():
        raise FileNotFoundError(
            f"Required script not found: {script_path}"
        )

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Execution failed: {script_name}\n\n"
            f"STDOUT:\n{result.stdout}\n\n"
            f"STDERR:\n{result.stderr}"
        )

    return result.stdout


def load_csv(path):
    if not path.exists():
        return None

    return pd.read_csv(path)


def run_complete_pipeline():
    """Run forecasting and inventory modules in sequence."""

    scripts = [
        "run_day4.py",
        "run_day5.py",
        "run_day7.py",
        "run_day8.py",
        "run_day9.py",
    ]

    logs = []

    progress = st.progress(0)
    status = st.empty()
    log_area = st.empty()

    for i, script in enumerate(scripts, start=1):
        status.info(f"Running {script} ({i}/{len(scripts)})...")

        output = run_script(script)
        logs.append(f"===== {script} =====\n{output}")

        progress.progress(i / len(scripts))
        log_area.code("\n\n".join(logs))

    status.success("All pipeline stages completed successfully.")
    return logs


# ---------------------------------------------------------
# Sidebar: data upload
# ---------------------------------------------------------

st.sidebar.header("1. Upload data")

default_store = st.sidebar.text_input(
    "Default store ID (used if store_id is absent)",
    value="STORE_1",
)

sales_file = st.sidebar.file_uploader(
    "Upload sales CSV",
    type=["csv"],
    key="sales_upload",
)

inventory_file = st.sidebar.file_uploader(
    "Upload inventory CSV",
    type=["csv"],
    key="inventory_upload",
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Sales: date, sku_id, sales_qty; optional store_id.\n\n"
    "Inventory: sku_id, on_hand_qty, lead_time_days; "
    "optional store_id, on_order_qty and backorder_qty."
)


# ---------------------------------------------------------
# Validate and save
# ---------------------------------------------------------

st.header("2. Data validation")

if sales_file is None or inventory_file is None:
    st.info(
        "Upload both sales and inventory CSV files to begin. "
        "The sales and inventory formats are described in the sidebar."
    )
else:
    if st.button("Validate and prepare data", type="primary"):
        try:
            sales_df = validate_sales_upload(
                sales_file,
                default_store=default_store,
            )

            inventory_df, extra_inventory_count = (
                validate_inventory_upload(
                    inventory_file,
                    sales_df=sales_df,
                    default_store=default_store,
                )
            )

            PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
            INVENTORY_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            FORECAST_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

            sales_df.to_csv(SALES_PATH, index=False)
            inventory_df.to_csv(INVENTORY_PATH, index=False)

            st.session_state["data_validated"] = True
            st.session_state["pipeline_completed"] = False
            st.session_state["sales_rows"] = len(sales_df)
            st.session_state["inventory_rows"] = len(inventory_df)
            st.session_state["stores"] = sorted(
                sales_df["store_id"].unique().tolist()
            )
            st.session_state["extra_inventory"] = extra_inventory_count

            st.success("Both files passed validation and were prepared.")

        except Exception as exc:
            st.session_state["data_validated"] = False
            st.error(str(exc))


if st.session_state.get("data_validated", False):
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Sales records", f"{st.session_state['sales_rows']:,}")
    col2.metric("Inventory records", f"{st.session_state['inventory_rows']:,}")
    col3.metric("Stores", len(st.session_state["stores"]))
    col4.metric(
        "Extra inventory records",
        st.session_state["extra_inventory"],
    )

    st.caption(
        "Standardised sales and inventory files have been saved "
        "in data/processed."
    )


# ---------------------------------------------------------
# Run the end-to-end workflow
# ---------------------------------------------------------

st.header("3. Run inventory analysis")

if st.session_state.get("data_validated", False):
    st.warning(
        "Running the pipeline will replace the current forecasting "
        "and inventory output CSVs in the project outputs folders."
    )

    if st.button("Run complete analysis", type="primary"):
        try:
            logs = run_complete_pipeline()
            st.session_state["pipeline_completed"] = True
            st.session_state["pipeline_logs"] = logs
            st.success("Forecasting and inventory analysis completed.")

        except Exception as exc:
            st.session_state["pipeline_completed"] = False
            st.exception(exc)


# ---------------------------------------------------------
# Results dashboard
# ---------------------------------------------------------

st.header("4. Inventory action centre")

if st.session_state.get("pipeline_completed", False):

    queue = load_csv(ACTION_QUEUE_PATH)
    replenishment = load_csv(REPLENISHMENT_PATH)
    risk = load_csv(RISK_PATH)
    forecasts = load_csv(FORECAST_PATH)

    if queue is None:
        st.error("Action queue file was not generated.")
    else:
        # Sidebar filters
        st.sidebar.markdown("---")
        st.sidebar.header("5. Results filters")

        stores = sorted(queue["store_id"].dropna().unique().tolist())

        selected_store = st.sidebar.selectbox(
            "Store",
            options=["All"] + stores,
        )

        priorities = sorted(
            queue["priority"].dropna().unique().tolist()
        )

        selected_priority = st.sidebar.selectbox(
            "Priority",
            options=["All"] + priorities,
        )

        sku_search = st.sidebar.text_input("Search SKU")

        filtered = queue.copy()

        if selected_store != "All":
            filtered = filtered[
                filtered["store_id"] == selected_store
            ]

        if selected_priority != "All":
            filtered = filtered[
                filtered["priority"] == selected_priority
            ]

        if sku_search.strip():
            filtered = filtered[
                filtered["sku_id"].astype(str).str.contains(
                    sku_search.strip(),
                    case=False,
                    na=False,
                )
            ]

        # KPI metrics
        p1_count = int(
            (filtered["priority"] == "P1 - Immediate").sum()
        )
        p2_count = int(
            (filtered["priority"] == "P2 - Replenish").sum()
        )
        p3_count = int(
            (filtered["priority"] == "P3 - Review").sum()
        )
        monitor_count = int(
            (filtered["priority"] == "Monitor").sum()
        )

        order_units = pd.to_numeric(
            filtered["recommended_order_qty"],
            errors="coerce",
        ).fillna(0).sum()

        c1, c2, c3, c4, c5 = st.columns(5)

        c1.metric("P1 - Immediate", p1_count)
        c2.metric("P2 - Replenish", p2_count)
        c3.metric("P3 - Review", p3_count)
        c4.metric("Monitor", monitor_count)
        c5.metric("Suggested order units", f"{order_units:,.0f}")

        # Priority distribution
        st.subheader("Priority distribution")

        priority_counts = (
            filtered["priority"]
            .value_counts()
            .rename_axis("Priority")
            .reset_index(name="SKU count")
        )

        if not priority_counts.empty:
            st.bar_chart(
                priority_counts.set_index("Priority")["SKU count"]
            )

        # Action queue
        st.subheader("Prioritised action queue")

        preferred_columns = [
            "action_rank",
            "sku_id",
            "store_id",
            "priority",
            "priority_score",
            "risk_status",
            "inventory_position",
            "lead_time_demand",
            "recommended_order_qty",
            "recommended_action",
            "recommendation_reason",
        ]

        display_columns = [
            col for col in preferred_columns if col in filtered.columns
        ]

        st.dataframe(
            filtered[display_columns].sort_values(
                "action_rank"
            ),
            use_container_width=True,
            hide_index=True,
        )

        # SKU details
        st.subheader("SKU-level recommendation")

        if not filtered.empty:
            selected_sku = st.selectbox(
                "Select SKU",
                options=filtered["sku_id"].dropna().unique().tolist(),
            )

            sku_row = filtered[
                filtered["sku_id"] == selected_sku
            ].iloc[0]

            st.write(
                f"**Priority:** {sku_row.get('priority', 'N/A')}"
            )
            st.write(
                f"**Risk status:** {sku_row.get('risk_status', 'N/A')}"
            )
            st.write(
                f"**Recommended action:** "
                f"{sku_row.get('recommended_action', 'N/A')}"
            )
            st.write(
                f"**Reason:** "
                f"{sku_row.get('recommendation_reason', 'N/A')}"
            )

            st.write(
                f"**Suggested order quantity:** "
                f"{sku_row.get('recommended_order_qty', 0)}"
            )

            # Forecast chart
            if forecasts is not None and "sku_id" in forecasts.columns:
                sku_forecast = forecasts[
                    forecasts["sku_id"] == selected_sku
                ].copy()

                if not sku_forecast.empty:
                    st.subheader("Future demand forecast")

                    if "date" in sku_forecast.columns:
                        sku_forecast["date"] = pd.to_datetime(
                            sku_forecast["date"],
                            errors="coerce",
                        )
                        sku_forecast = sku_forecast.dropna(subset=["date"])

                        if "forecast_qty" in sku_forecast.columns:
                            chart_data = sku_forecast[
                                ["date", "forecast_qty"]
                            ].set_index("date")

                            st.line_chart(chart_data)
                        elif "forecast" in sku_forecast.columns:
                            chart_data = sku_forecast[
                                ["date", "forecast"]
                            ].set_index("date")

                            st.line_chart(chart_data)

        else:
            st.info("No SKUs match the selected filters.")

        # Download action queue
        st.subheader("Download results")

        st.download_button(
            "Download filtered action queue",
            data=filtered.to_csv(index=False).encode("utf-8"),
            file_name="prioritized_action_queue.csv",
            mime="text/csv",
        )

        st.caption(
            "Prototype recommendations are decision-support outputs. "
            "Validate stock, supplier lead times, order constraints and "
            "forecast assumptions before placing actual purchase orders."
        )

else:
    st.info(
        "Validate your files and run the complete analysis to view "
        "the inventory action centre."
    )
