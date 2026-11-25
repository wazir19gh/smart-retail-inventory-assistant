
import os
from openai import OpenAI
import streamlit as st

if "OPENAI_API_KEY" in st.secrets:
    os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]

if "OPENAI_MODEL" in st.secrets:
    os.environ["OPENAI_MODEL"] = st.secrets["OPENAI_MODEL"]

PRIORITY_ACTIONS = {
    "P1 - Immediate": (
        "These SKUs may run out of stock soon."
        "Check them first and arrange orders as soon as possible."
    ),
    "P2 - Replenish": (
        "These SKUs need more stock. "
        "Place orders using the suggested quantities."
    ),
    "P3 - Review": (
        "These SKUs need to be checked. "
        "Some may have more stock than needed, while others "
        "may need a closer look before taking action."
    ),
    "Monitor": (
        "These SKUs are currently in a healthy range. "
        "No immediate action is needed. Keep checking them regularly."
    ),
}

def build_fallback_alert(summary):
    """Create a business-friendly alert without an LLM."""

    lines = []

    for priority, details in summary.items():
        count = details["sku_count"]
        action = PRIORITY_ACTIONS[priority]

        lines.append(
            f"{priority}: {count} SKUs. {action}"
        )

    return "\n\n".join(lines)

def generate_inventory_alert(summary, top_skus):
    """
    Generate a simple English inventory alert using an LLM.

    All counts, scores and quantities are calculated by the
    existing Python inventory pipeline.
    """

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        return build_fallback_alert(summary)

    try:
        client = OpenAI(api_key=api_key)

        priority_data = []

        for priority, details in summary.items():
            priority_data.append({
                "priority": priority,
                "sku_count": int(details["sku_count"]),
                "recommended_action": PRIORITY_ACTIONS[priority],
                "total_order_quantity": int(
                    details["total_order_quantity"]
                ),
            })

        top_sku_data = top_skus[
            ["sku_id", "priority_score", "recommended_action",
             "recommended_order_qty"]
        ].to_dict(orient="records")

        prompt = f"""
        You are an inventory assistant helping a non-technical
        company distributor or store manager.

        Explain the following inventory analysis in simple,
        concise business English.

        Priority summary:
        {priority_data}

        Top high-risk SKUs:
        {top_sku_data}

        Instructions:
        1. Start with the total number of SKUs requiring attention.
        2. Explain the four priority categories in descending order.
        3. State the number of SKUs in each category.
        4. Explain the action associated with each category.
        5. Briefly highlight the top high-risk SKUs.
        6. Do not invent quantities, scores, SKUs or actions.
        7. Do not change or reinterpret the supplied priority classes.
        8. Do not recommend a particular plant because plant
           availability information has not been provided.
        9. Keep the response concise and easy to understand.
        """

        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
            instructions=(
                "You are a business inventory assistant. "
                "Use only the supplied information. Never invent "
                "inventory figures or recommendations."
            ),
            input=prompt,
            max_output_tokens=500,
        )

        alert = response.output_text.strip()

        return alert if alert else build_fallback_alert(summary)

    except Exception:
        # Keep the application usable even if the LLM service fails.
        return build_fallback_alert(summary)