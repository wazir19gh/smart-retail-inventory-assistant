
from pathlib import Path
import subprocess
import sys

import pandas as pd
import streamlit as st
import plotly.express as px

from src.upload_validation import (
    validate_sales_upload,
    validate_inventory_upload,
)
from src.llm_alerts import generate_inventory_alert

# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
INVENTORY_OUTPUT_DIR = BASE_DIR / "outputs" / "inventory"
FORECAST_OUTPUT_DIR = BASE_DIR / "outputs" / "forecasting"

SALES_PATH = PROCESSED_DIR / "sales_standardized.csv"
INVENTORY_PATH = PROCESSED_DIR / "inventory_simulated.csv"

ACTION_QUEUE_PATH = (
    INVENTORY_OUTPUT_DIR / "prioritized_action_queue.csv"
)

REPLENISHMENT_PATH = (
    INVENTORY_OUTPUT_DIR / "replenishment_recommendations.csv"
)

PRIORITY_ORDER = [
    "P1 - Immediate",
    "P2 - Replenish",
    "P3 - Review",
    "Monitor",
]

PRIORITY_LABELS = {
    "P1 - Immediate": "Immediate attention",
    "P2 - Replenish": "Replenishment required",
    "P3 - Review": "Review required",
    "Monitor": "Monitor",
}

PRIORITY_ACTIONS = {
    "P1 - Immediate": (
        "Review stock availability and arrange replenishment "
        "as soon as possible."
    ),
    "P2 - Replenish": (
        "Place a replenishment order using the suggested quantity."
    ),
    "P3 - Review": (
        "Review product activity and inventory requirements."
    ),
    "Monitor": (
        "Continue monitoring. No immediate action is required."
    ),
}

# ---------------------------------------------------------
# Page configuration and compact styling
# ---------------------------------------------------------

st.set_page_config(
    page_title="Inventory Risk Assistant",
    page_icon="📦",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 1rem;
        max-width: 1450px;
    }

    h1 {
        padding-bottom: 0.1rem;
    }

    h2, h3 {
        margin-top: 0.5rem;
        margin-bottom: 0.35rem;
    }

    div[data-testid="stMetric"] {
        background-color: rgba(128,128,128,0.08);
        padding: 10px 12px;
        border-radius: 10px;
    }

    div[data-testid="stAlert"] {
        padding-top: 0.5rem;
        padding-bottom: 0.5rem;
    }

    .small-note {
        color: #888888;
        font-size: 0.82rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Utility functions
# ---------------------------------------------------------

def run_script(script_name):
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

def run_complete_pipeline():
    scripts = [
        "run_day4.py",
        "run_day5.py",
        "run_day7.py",
        "run_day8.py",
        "run_day9.py",
    ]

    progress = st.progress(0)
    status = st.empty()

    for i, script in enumerate(scripts, start=1):
        status.info(
            f"Analysing inventory... Step {i} of {len(scripts)}"
        )

        run_script(script)
        progress.progress(i / len(scripts))

    status.success("Inventory analysis completed.")

def load_csv(path):
    if not path.exists():
        return None

    return pd.read_csv(path)

def prepare_priority_summary(queue):
    summary = (
        queue.groupby("priority")
        .agg(
            sku_count=("sku_id", "nunique"),
            total_order_quantity=(
                "recommended_order_qty", "sum"
            ),
        )
    )

    output = {}

    for priority in PRIORITY_ORDER:
        if priority in summary.index:
            output[priority] = {
                "sku_count": int(
                    summary.loc[priority, "sku_count"]
                ),
                "total_order_quantity": int(
                    summary.loc[
                        priority, "total_order_quantity"
                    ]
                ),
            }
        else:
            output[priority] = {
                "sku_count": 0,
                "total_order_quantity": 0,
            }

    return output

def prepare_download(queue):
    download_df = queue[
        [
            "sku_id",
            "recommended_action",
            "recommended_order_qty",
        ]
    ].copy()

    download_df = download_df.rename(
        columns={
            "sku_id": "SKU_ID",
            "recommended_action": "ACTION_TO_TAKE",
            "recommended_order_qty": "QUANTITY_TO_ORDER",
        }
    )

    download_df["QUANTITY_TO_ORDER"] = (
        pd.to_numeric(
            download_df["QUANTITY_TO_ORDER"],
            errors="coerce",
        )
        .fillna(0)
        .astype(int)
    )

    return download_df

# ---------------------------------------------------------
# Header
# ---------------------------------------------------------

st.title("📦 Inventory Risk & Replenishment Assistant")

st.caption(
    "Identify high-risk products, prioritise replenishment "
    "and take action."
)

# ---------------------------------------------------------
# Upload section
# ---------------------------------------------------------

with st.container(border=True):
    st.subheader("Upload store data")

    col1, col2 = st.columns(2)

    with col1:
        sales_file = st.file_uploader(
            "Historical sales data",
            type=["csv"],
            key="sales_upload",
        )

    with col2:
        inventory_file = st.file_uploader(
            "Current inventory data",
            type=["csv"],
            key="inventory_upload",
        )

    default_store = st.text_input(
        "Store ID (used if store_id is absent)",
        value="STORE_1",
    )

    analyse_clicked = st.button(
        "Analyse Inventory",
        type="primary",
        use_container_width=True,
        disabled=(sales_file is None or inventory_file is None),
    )

# ---------------------------------------------------------
# Validate uploads and run pipeline
# ---------------------------------------------------------

if analyse_clicked:
    try:
        with st.spinner("Validating uploaded data..."):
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

        st.session_state["pipeline_completed"] = False

        st.session_state["upload_store_count"] = (
            sales_df["store_id"].nunique()
        )

        with st.spinner(
            "Forecasting demand and assessing inventory risks..."
        ):
            run_complete_pipeline()

        queue = load_csv(ACTION_QUEUE_PATH)

        if queue is None or queue.empty:
            raise ValueError(
                "The inventory action queue is empty or unavailable."
            )

        required_columns = [
            "sku_id",
            "priority",
            "priority_score",
            "recommended_action",
            "recommended_order_qty",
        ]

        missing = [
            col for col in required_columns
            if col not in queue.columns
        ]

        if missing:
            raise ValueError(
                f"Action queue is missing columns: {missing}"
            )

        st.session_state["pipeline_completed"] = True

        st.success(
            f"Analysis completed for "
            f"{queue['sku_id'].nunique()} SKUs."
        )

    except Exception as exc:
        st.session_state["pipeline_completed"] = False
        st.error(f"Unable to complete inventory analysis: {exc}")

# ---------------------------------------------------------
# Business dashboard
# ---------------------------------------------------------

if st.session_state.get("pipeline_completed", False):

    queue = load_csv(ACTION_QUEUE_PATH)

    if queue is None or queue.empty:
        st.error("No inventory results are available.")
        st.stop()

    # Sort using the business priority order.
    queue["priority"] = pd.Categorical(
        queue["priority"],
        categories=PRIORITY_ORDER,
        ordered=True,
    )

    queue = queue.sort_values(
        ["priority", "priority_score"],
        ascending=[True, False],
    ).copy()

    # Numeric safety.
    queue["priority_score"] = pd.to_numeric(
        queue["priority_score"],
        errors="coerce",
    ).fillna(0)

    queue["recommended_order_qty"] = pd.to_numeric(
        queue["recommended_order_qty"],
        errors="coerce",
    ).fillna(0)

    # -----------------------------------------------------
    # Overall KPIs
    # -----------------------------------------------------

    priority_summary = prepare_priority_summary(queue)

    total_skus = queue["sku_id"].nunique()

    immediate_count = priority_summary[
        "P1 - Immediate"
    ]["sku_count"]

    attention_count = (
        priority_summary["P1 - Immediate"]["sku_count"]
        + priority_summary["P2 - Replenish"]["sku_count"]
    )

    total_order_qty = int(
        queue["recommended_order_qty"].sum()
    )

    st.divider()
    st.subheader("Inventory at a glance")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total SKUs analysed", total_skus)
    c2.metric("SKUs needing replenishment attention", attention_count)
    c3.metric("Immediate attention required", immediate_count)

    # -----------------------------------------------------
    # LLM-generated alert
    # -----------------------------------------------------

    st.divider()
    st.subheader("🔔 Inventory alerts")

    top_10 = (
        queue[queue["priority"] == "P1 - Immediate"]
        .sort_values(
            ["priority_score", "recommended_order_qty"],
            ascending=[False, False],
        )
        .head(10)
        .copy()
    )

    # If fewer than 10 P1 SKUs exist, fill remaining positions
    # with the next-highest priority SKUs.
    if len(top_10) < 10:
        remaining = queue[
            ~queue.index.isin(top_10.index)
        ].head(10 - len(top_10))

        top_10 = pd.concat(
            [top_10, remaining],
            ignore_index=True,
        )

    alert_text = generate_inventory_alert(
        priority_summary,
        top_10,
    )

    st.info(alert_text)

    # -----------------------------------------------------
    # Priority distribution chart
    # -----------------------------------------------------

    st.divider()
    st.subheader("Priority-wise action summary")

    chart_df = pd.DataFrame([
        {
            "Priority": PRIORITY_LABELS[p],
            "Number of SKUs": priority_summary[p]["sku_count"],
        }
        for p in PRIORITY_ORDER
    ])

    chart_df = chart_df.set_index("Priority")

    # st.bar_chart(
    #     chart_df,
    #     horizontal=True,
    #     use_container_width=True,
    # )

    # Priority-wise SKU value counts
    chart_df = (
        queue.groupby("priority", observed=True)
        .agg(sku_count=("sku_id", "nunique"))
        .reset_index()
    )

    # Maintain the desired priority order
    priority_order = [
        "P1 - Immediate",
        "P2 - Replenish",
        "P3 - Review",
        "Monitor",
    ]

    chart_df["priority"] = pd.Categorical(
        chart_df["priority"],
        categories=priority_order,
        ordered=True,
    )

    chart_df = chart_df.sort_values("priority")

    fig = px.bar(
        chart_df,
        x="sku_count",
        y="priority",
        orientation="h",
        text="sku_count",
        labels={
            "sku_count": "Number of SKUs",
            "priority": "Priority Category",
        },
    )

    fig.update_layout(
        height=320,
        margin=dict(l=150, r=25, t=20, b=40),
        yaxis=dict(
            title=None,
            automargin=True,
            categoryorder="array",
            categoryarray=priority_order,
        ),
        xaxis=dict(
            title="Number of SKUs",
            rangemode="tozero",
        ),
        showlegend=False,
    )

    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    # -----------------------------------------------------
    # Four priority action cards
    # -----------------------------------------------------

    st.divider()
    st.subheader("Actions requiring your attention")

    for priority in PRIORITY_ORDER:
        details = priority_summary[priority]
        count = details["sku_count"]

        label = PRIORITY_LABELS[priority]
        action = PRIORITY_ACTIONS[priority]

        with st.expander(
            f"{label} — {count} SKUs",
            expanded=(priority == "P1 - Immediate"),
        ):
            st.write(action)

            priority_rows = queue[
                queue["priority"] == priority
            ]

            if priority_rows.empty:
                st.caption("No SKUs in this category.")
            else:
                display_df = priority_rows[
                    [
                        "sku_id",
                        "recommended_action",
                        "recommended_order_qty",
                    ]
                ].copy()

                display_df = display_df.rename(
                    columns={
                        "sku_id": "SKU",
                        "recommended_action": "Action",
                        "recommended_order_qty": "Quantity to order",
                    }
                )

                st.dataframe(
                    display_df,
                    use_container_width=True,
                    hide_index=True,
                )

    # -----------------------------------------------------
    # Top 10 high-risk SKUs
    # -----------------------------------------------------

    st.divider()
    st.subheader("🚨 Top 10 SKUs requiring attention")

    if not top_10.empty:

        top_display = top_10[
            [
                "sku_id",
                "priority",
                "recommended_action",
                "recommended_order_qty",
            ]
        ].copy()

        top_display = top_display.rename(
            columns={
                "sku_id": "SKU",
                "priority": "Priority",
                "recommended_action": "Action",
                "recommended_order_qty": "Quantity to order",
            }
        )

        st.dataframe(
            top_display,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.success("No high-priority SKUs were identified.")

    # -----------------------------------------------------
    # Download simple action CSV
    # -----------------------------------------------------

    st.divider()
    st.subheader("Download replenishment action list")

    download_df = prepare_download(queue)

    st.download_button(
        label="⬇ Download SKU action list",
        data=download_df.to_csv(index=False).encode("utf-8"),
        file_name="inventory_replenishment_actions.csv",
        mime="text/csv",
        type="primary",
        use_container_width=True,
    )

    st.caption(
        "The downloaded file contains only SKU ID, action to take "
        "and quantity to order. Review inventory and supplier "
        "availability before placing actual orders."
    )

else:
    st.info(
        "Upload the historical sales and current inventory CSV files, "
        "then select Analyse Inventory to view the prioritised actions."
    )