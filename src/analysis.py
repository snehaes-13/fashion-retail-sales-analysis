"""
Fashion & Retail Sales Analysis (synthetic sample data).

Loads data/fashion_retail_orders.csv, computes KPIs, prints them,
saves summary tables to output/ and charts (PNG) to images/.

Definitions
-----------
- revenue column = gross revenue before returns
  (units * unit_price * (1 - discount_pct))
- net revenue = revenue from orders that were NOT returned
- return rate = returned orders / total orders
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA = PROJECT_ROOT / "data" / "fashion_retail_orders.csv"
IMAGES = PROJECT_ROOT / "images"
OUTPUT = PROJECT_ROOT / "output"

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.edgecolor": "#cccccc", "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": 0.7,
    "font.size": 10, "axes.titlesize": 13, "axes.titleweight": "bold",
})
TEAL, CORAL, GOLD, SLATE = "#0f766e", "#e0654a", "#d9a441", "#475569"
PALETTE = [TEAL, CORAL, GOLD, "#7c6aae", "#3b82a6", "#94a3b8"]


def inr_lakh(x, _pos=None):
    return f"₹{x / 100000:.1f}L"


def save(fig, name):
    IMAGES.mkdir(parents=True, exist_ok=True)
    path = IMAGES / name
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved chart: {path} ({path.stat().st_size:,} bytes)")


def main() -> None:
    df = pd.read_csv(DATA, parse_dates=["order_date"])
    df["month"] = df["order_date"].dt.to_period("M").dt.to_timestamp()
    df["net_revenue"] = np.where(df["returned"], 0.0, df["revenue"])
    df["net_profit"] = np.where(df["returned"], 0.0, df["profit"])

    # ---------------- KPIs ----------------
    total_orders = len(df)
    gross_revenue = df["revenue"].sum()
    net_revenue = df["net_revenue"].sum()
    returned_orders = int(df["returned"].sum())
    return_rate = df["returned"].mean() * 100
    aov_net = net_revenue / total_orders
    total_units = int(df["units"].sum())
    avg_discount = df["discount_pct"].mean() * 100
    net_profit = df["net_profit"].sum()
    net_margin = net_profit / net_revenue * 100 if net_revenue else 0

    monthly = (df.groupby("month")
                 .agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"),
                      net_revenue=("net_revenue", "sum"), returned=("returned", "sum"))
                 .reset_index())
    monthly["return_rate_pct"] = monthly["returned"] / monthly["orders"] * 100

    category = (df.groupby("category")
                  .agg(orders=("order_id", "count"), units=("units", "sum"),
                       gross_revenue=("revenue", "sum"), net_revenue=("net_revenue", "sum"),
                       net_profit=("net_profit", "sum"), returned=("returned", "sum"),
                       avg_discount_pct=("discount_pct", "mean"))
                  .reset_index())
    category["return_rate_pct"] = category["returned"] / category["orders"] * 100
    category["avg_discount_pct"] *= 100
    category["net_revenue_share_pct"] = category["net_revenue"] / net_revenue * 100
    category = category.sort_values("net_revenue", ascending=False)

    channel = (df.groupby("channel")
                 .agg(orders=("order_id", "count"), gross_revenue=("revenue", "sum"),
                      net_revenue=("net_revenue", "sum"), returned=("returned", "sum"),
                      avg_discount_pct=("discount_pct", "mean"))
                 .reset_index())
    channel["return_rate_pct"] = channel["returned"] / channel["orders"] * 100
    channel["avg_discount_pct"] *= 100
    channel["net_revenue_share_pct"] = channel["net_revenue"] / net_revenue * 100
    channel["aov_net"] = channel["net_revenue"] / channel["orders"]

    cat_channel = (df.groupby(["category", "channel"])
                     .agg(orders=("order_id", "count"), returned=("returned", "sum"))
                     .reset_index())
    cat_channel["return_rate_pct"] = cat_channel["returned"] / cat_channel["orders"] * 100

    products = (df.groupby(["category", "product"])
                  .agg(orders=("order_id", "count"), net_revenue=("net_revenue", "sum"),
                       returned=("returned", "sum"))
                  .reset_index())
    products["return_rate_pct"] = products["returned"] / products["orders"] * 100
    products = products.sort_values("net_revenue", ascending=False)

    region = (df.groupby("region")
                .agg(orders=("order_id", "count"), net_revenue=("net_revenue", "sum"),
                     returned=("returned", "sum"))
                .reset_index())
    region["return_rate_pct"] = region["returned"] / region["orders"] * 100
    region = region.sort_values("net_revenue", ascending=False)

    reasons = (df.loc[df["returned"], "return_reason"].value_counts()
                 .rename_axis("return_reason").reset_index(name="returned_orders"))
    reasons["share_of_returns_pct"] = reasons["returned_orders"] / returned_orders * 100

    df["discount_band"] = pd.cut(df["discount_pct"], bins=[-0.001, 0.10, 0.20, 0.30, 0.50],
                                 labels=["0-10%", "11-20%", "21-30%", "31-50%"])
    discount = (df.groupby("discount_band", observed=True)
                  .agg(orders=("order_id", "count"), returned=("returned", "sum"),
                       net_revenue=("net_revenue", "sum"))
                  .reset_index())
    discount["return_rate_pct"] = discount["returned"] / discount["orders"] * 100

    peak = monthly.loc[monthly["net_revenue"].idxmax()]
    best_cat = category.iloc[0]
    worst_return_cat = category.loc[category["return_rate_pct"].idxmax()]
    online = channel.set_index("channel").loc["Online"]
    store = channel.set_index("channel").loc["Store"]

    kpis = {
        "total_orders": int(total_orders),
        "date_min": str(df["order_date"].min().date()),
        "date_max": str(df["order_date"].max().date()),
        "gross_revenue_inr": round(float(gross_revenue), 2),
        "net_revenue_inr": round(float(net_revenue), 2),
        "returned_orders": returned_orders,
        "return_rate_pct": round(float(return_rate), 2),
        "aov_net_inr": round(float(aov_net), 2),
        "total_units": total_units,
        "avg_discount_pct": round(float(avg_discount), 2),
        "net_profit_inr": round(float(net_profit), 2),
        "net_margin_pct": round(float(net_margin), 2),
        "peak_month": peak["month"].strftime("%Y-%m"),
        "peak_month_net_revenue_inr": round(float(peak["net_revenue"]), 2),
        "top_category": str(best_cat["category"]),
        "top_category_net_revenue_inr": round(float(best_cat["net_revenue"]), 2),
        "top_category_share_pct": round(float(best_cat["net_revenue_share_pct"]), 2),
        "highest_return_category": str(worst_return_cat["category"]),
        "highest_return_category_pct": round(float(worst_return_cat["return_rate_pct"]), 2),
        "online_return_rate_pct": round(float(online["return_rate_pct"]), 2),
        "store_return_rate_pct": round(float(store["return_rate_pct"]), 2),
        "online_net_revenue_share_pct": round(float(online["net_revenue_share_pct"]), 2),
        "store_net_revenue_share_pct": round(float(store["net_revenue_share_pct"]), 2),
        "online_aov_net_inr": round(float(online["aov_net"]), 2),
        "store_aov_net_inr": round(float(store["aov_net"]), 2),
        "top_product": str(products.iloc[0]["product"]),
        "top_product_net_revenue_inr": round(float(products.iloc[0]["net_revenue"]), 2),
        "top_region": str(region.iloc[0]["region"]),
        "top_region_net_revenue_inr": round(float(region.iloc[0]["net_revenue"]), 2),
        "top_return_reason": str(reasons.iloc[0]["return_reason"]),
        "top_return_reason_share_pct": round(float(reasons.iloc[0]["share_of_returns_pct"]), 2),
    }
    print(json.dumps(kpis, indent=2))
    print("\nCategory summary:\n", category.to_string(index=False))
    print("\nChannel summary:\n", channel.to_string(index=False))
    print("\nMonthly summary:\n", monthly.to_string(index=False))
    print("\nDiscount bands:\n", discount.to_string(index=False))
    print("\nReturn reasons:\n", reasons.to_string(index=False))
    print("\nTop 5 products:\n", products.head(5).to_string(index=False))

    OUTPUT.mkdir(parents=True, exist_ok=True)
    pd.Series(kpis).to_csv(OUTPUT / "kpi_summary.csv", header=["value"])
    category.to_csv(OUTPUT / "category_summary.csv", index=False)
    monthly.to_csv(OUTPUT / "monthly_summary.csv", index=False)
    channel.to_csv(OUTPUT / "channel_summary.csv", index=False)

    # ---------------- Charts ----------------
    # 1. Monthly net revenue trend
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.plot(monthly["month"], monthly["net_revenue"], color=TEAL, lw=2.4, marker="o", ms=4)
    ax.fill_between(monthly["month"], monthly["net_revenue"], color=TEAL, alpha=0.12)
    ax.annotate(f"Peak: {peak['month'].strftime('%b %Y')}\n₹{peak['net_revenue']/100000:.2f}L",
                xy=(peak["month"], peak["net_revenue"]),
                xytext=(12, -28), textcoords="offset points", fontsize=9,
                arrowprops=dict(arrowstyle="->", color=SLATE))
    ax.set_title("Monthly Net Revenue Trend (excl. returned orders)")
    ax.set_xlabel("Month"); ax.set_ylabel("Net revenue")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(inr_lakh))
    fig.autofmt_xdate(rotation=35)
    save(fig, "01_monthly_revenue_trend.svg")

    # 2. Net revenue by category
    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.barh(category["category"][::-1], category["net_revenue"][::-1],
                   color=PALETTE[::-1])
    for bar, val, share in zip(bars, category["net_revenue"][::-1],
                               category["net_revenue_share_pct"][::-1]):
        ax.text(val * 1.01, bar.get_y() + bar.get_height() / 2,
                f"₹{val/100000:.2f}L ({share:.1f}%)", va="center", fontsize=9)
    ax.set_title("Net Revenue by Category")
    ax.set_xlabel("Net revenue"); ax.set_ylabel("Category")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(inr_lakh))
    ax.set_xlim(0, category["net_revenue"].max() * 1.28)
    save(fig, "02_revenue_by_category.svg")

    # 3. Return rate by category and channel
    pivot = cat_channel.pivot(index="category", columns="channel", values="return_rate_pct")
    pivot = pivot.reindex(category["category"])  # revenue order
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(pivot)); width = 0.38
    for i, (ch, colour) in enumerate([("Online", CORAL), ("Store", TEAL)]):
        vals = pivot[ch].values
        bars = ax.bar(x + (i - 0.5) * width, vals, width, label=ch, color=colour)
        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.4, f"{val:.1f}%",
                    ha="center", fontsize=8.5)
    ax.axhline(return_rate, color=SLATE, ls="--", lw=1.2,
               label=f"Overall ({return_rate:.1f}%)")
    ax.set_xticks(x, pivot.index, rotation=18, ha="right")
    ax.set_title("Return Rate by Category and Channel")
    ax.set_xlabel("Category"); ax.set_ylabel("Return rate (%)")
    ax.set_ylim(0, max(30, pivot.max().max() * 1.2))
    ax.legend(frameon=False)
    save(fig, "03_return_rate_by_channel_category.svg")

    # 4. Channel share of net revenue (donut)
    fig, ax = plt.subplots(figsize=(6.5, 5))
    vals = channel.set_index("channel").loc[["Online", "Store"], "net_revenue"]
    ax.pie(vals, labels=[f"{idx}\n₹{v/100000:.2f}L ({v/net_revenue*100:.1f}%)"
                         for idx, v in vals.items()],
           colors=[CORAL, TEAL], startangle=90, counterclock=False,
           wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2),
           textprops={"fontsize": 10})
    ax.set_title("Share of Net Revenue by Channel")
    save(fig, "04_channel_share.svg")

    # 5. Discount band vs return rate
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    bars = ax.bar(discount["discount_band"].astype(str), discount["return_rate_pct"],
                  color=[TEAL, "#3b82a6", GOLD, CORAL])
    for bar, val, n in zip(bars, discount["return_rate_pct"], discount["orders"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.4,
                f"{val:.1f}%\n(n={n:,})", ha="center", fontsize=9)
    ax.set_title("Return Rate by Discount Band")
    ax.set_xlabel("Discount band"); ax.set_ylabel("Return rate (%)")
    ax.set_ylim(0, discount["return_rate_pct"].max() * 1.3)
    save(fig, "05_discount_vs_returns.svg")


if __name__ == "__main__":
    main()
