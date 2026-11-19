from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

def summarize_sales(df):
    s = (df.groupby(["store_id","sku_id"]).sales_qty
         .agg(total_sales="sum", mean_daily_sales="mean", std_daily_sales="std",
              zero_sales_days=lambda x: int((x == 0).sum()),
              active_days=lambda x: int((x > 0).sum()), observations="count")
         .reset_index())
    s["zero_sales_ratio"] = s.zero_sales_days / s.observations.replace(0, pd.NA)
    s["cv"] = s.std_daily_sales / s.mean_daily_sales.replace(0, pd.NA)
    return s

def _save(fig, output_dir, name):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(Path(output_dir) / name, dpi=150)
    plt.close(fig)

def run_eda(df, output_dir, top_n=10):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    d = df.copy(); d["date"] = pd.to_datetime(d.date)
    summary = summarize_sales(d)
    summary.to_csv(out / "sku_summary.csv", index=False)

    daily = d.groupby("date").sales_qty.sum()
    fig, ax = plt.subplots(figsize=(13,5)); daily.plot(ax=ax)
    ax.set(title="Total Daily Sales", xlabel="Date", ylabel="Units sold")
    _save(fig, out, "total_daily_sales.png")

    top = summary.groupby("sku_id").total_sales.sum().nlargest(top_n).index
    p = d[d.sku_id.isin(top)].pivot_table(index="date", columns="sku_id",
                                          values="sales_qty", aggfunc="sum", fill_value=0)
    fig, ax = plt.subplots(figsize=(13,6)); p.plot(ax=ax)
    ax.set(title=f"Daily Sales - Top {top_n} SKUs", xlabel="Date", ylabel="Units sold")
    _save(fig, out, "top_sku_daily_sales.png")

    fig, ax = plt.subplots(figsize=(10,5)); ax.hist(d.sales_qty.clip(lower=0), bins=50)
    ax.set(title="Daily Sales Distribution", xlabel="Units sold", ylabel="Observations")
    _save(fig, out, "sales_distribution.png")

    d["day_name"] = d.date.dt.day_name()
    order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    dow = d.groupby("day_name").sales_qty.mean().reindex(order)
    fig, ax = plt.subplots(figsize=(10,5)); dow.plot(kind="bar", ax=ax)
    ax.set(title="Average Sales by Day of Week", xlabel="Day", ylabel="Average units")
    _save(fig, out, "day_of_week_pattern.png")

    print("Rows:", len(d), "SKUs:", d.sku_id.nunique(), "Stores:", d.store_id.nunique())
    print("Date range:", d.date.min(), "to", d.date.max())
    print("\nTop SKUs by sales:\n", summary.nlargest(10,"total_sales").to_string(index=False))
    return summary
