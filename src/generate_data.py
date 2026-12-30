"""
Generate a synthetic fashion & retail sales dataset.

This is SAMPLE / SYNTHETIC data created for portfolio purposes only.
It does not represent any real company, customer, or transaction.

Seed is fixed (42) so the dataset is fully reproducible.
Output: data/fashion_retail_orders.csv  (~2,000 orders, Jan 2024 - Jun 2025)
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
N_ORDERS = 2000
START = pd.Timestamp("2024-01-01")
END = pd.Timestamp("2025-06-30")  # 18 months

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT_ROOT / "data" / "fashion_retail_orders.csv"

# category -> (products, price range INR, cost ratio, base return rate, popularity weight)
CATALOGUE = {
    "Kurtas": (
        ["Cotton Straight Kurta", "Printed A-Line Kurta", "Chikankari Kurta", "Festive Anarkali Kurta"],
        (799, 2499), 0.52, 0.10, 0.22,
    ),
    "Sarees": (
        ["Cotton Handloom Saree", "Silk Blend Saree", "Printed Georgette Saree", "Banarasi Style Saree"],
        (1299, 5999), 0.58, 0.08, 0.16,
    ),
    "Western Dresses": (
        ["Floral Midi Dress", "Bodycon Evening Dress", "Casual Maxi Dress", "Shirt Dress"],
        (999, 3499), 0.50, 0.16, 0.18,
    ),
    "Ethnic Sets": (
        ["Kurta Palazzo Set", "Festive Lehenga Set", "Sharara Set", "Kurta Dupatta Set"],
        (1499, 4999), 0.55, 0.11, 0.18,
    ),
    "Footwear": (
        ["Embroidered Juttis", "Block Heel Sandals", "Casual Sneakers", "Kolhapuri Chappals"],
        (699, 2499), 0.48, 0.18, 0.14,
    ),
    "Accessories": (
        ["Statement Earrings", "Embroidered Clutch", "Silk Scarf", "Beaded Necklace Set"],
        (299, 1499), 0.42, 0.06, 0.12,
    ),
}

# region -> cities
REGIONS = {
    "North": ["Delhi", "Jaipur", "Lucknow"],
    "South": ["Bengaluru", "Chennai", "Hyderabad"],
    "West": ["Mumbai", "Pune", "Ahmedabad"],
    "East": ["Kolkata"],
    "Central": ["Indore", "Bhopal"],
}
REGION_WEIGHTS = [0.30, 0.28, 0.24, 0.10, 0.08]

# Seasonality: festive peak Oct-Nov, wedding/winter Dec, summer dip Jun
MONTH_SEASONALITY = {1: 0.90, 2: 0.95, 3: 1.05, 4: 1.00, 5: 0.95, 6: 0.88,
                     7: 0.95, 8: 1.05, 9: 1.10, 10: 1.42, 11: 1.36, 12: 1.20}

RETURN_REASONS_ONLINE = ["Size / Fit issue", "Colour mismatch", "Quality not as expected",
                         "Changed mind", "Damaged in transit", "Late delivery"]
RETURN_REASONS_STORE = ["Size / Fit issue", "Quality not as expected",
                        "Changed mind", "Colour mismatch"]


def main() -> None:
    rng = np.random.default_rng(SEED)

    categories = list(CATALOGUE.keys())
    cat_weights = np.array([CATALOGUE[c][4] for c in categories], dtype=float)
    cat_weights /= cat_weights.sum()

    # --- Order dates: sampled by day, weighted by seasonality + mild growth ---
    days = pd.date_range(START, END, freq="D")
    day_weights = np.array([
        MONTH_SEASONALITY[d.month] * (1 + 0.008 * ((d.year - 2024) * 12 + d.month - 1))
        for d in days
    ], dtype=float)
    day_weights /= day_weights.sum()
    order_dates = rng.choice(days, size=N_ORDERS, p=day_weights)
    order_dates = pd.to_datetime(sorted(order_dates))

    chosen_categories = rng.choice(categories, size=N_ORDERS, p=cat_weights)
    channels = rng.choice(["Online", "Store"], size=N_ORDERS, p=[0.62, 0.38])
    region_names = list(REGIONS.keys())
    chosen_regions = rng.choice(region_names, size=N_ORDERS, p=REGION_WEIGHTS)
    units = rng.choice([1, 2, 3], size=N_ORDERS, p=[0.72, 0.21, 0.07])

    rows = []
    for i in range(N_ORDERS):
        category = chosen_categories[i]
        products, (lo, hi), cost_ratio, base_return, _ = CATALOGUE[category]
        product = products[rng.integers(0, len(products))]
        channel = channels[i]
        region = chosen_regions[i]
        city = REGIONS[region][rng.integers(0, len(REGIONS[region]))]
        date = order_dates[i]

        unit_price = round(float(rng.uniform(lo, hi)) / 10) * 10 - 1  # e.g. 1,499 style pricing
        unit_price = max(unit_price, lo)

        # Discount: online deeper than store; festive months deeper still
        base_discount = rng.normal(0.18 if channel == "Online" else 0.10, 0.08)
        if date.month in (10, 11):
            base_discount += 0.05
        discount_pct = float(np.clip(base_discount, 0.0, 0.50))
        discount_pct = round(discount_pct, 2)

        qty = int(units[i])
        revenue = round(qty * unit_price * (1 - discount_pct), 2)   # gross, before returns
        cost = round(qty * unit_price * cost_ratio, 2)
        profit = round(revenue - cost, 2)

        # Return probability: category base, online higher, deep discount higher
        p_return = base_return * (1.6 if channel == "Online" else 0.7)
        if discount_pct >= 0.30:
            p_return += 0.04
        p_return = float(np.clip(p_return, 0.01, 0.45))
        returned = bool(rng.random() < p_return)
        if returned:
            reasons = RETURN_REASONS_ONLINE if channel == "Online" else RETURN_REASONS_STORE
            # Size/fit is the most common reason
            weights = np.array([0.38, 0.18, 0.16, 0.12, 0.09, 0.07][:len(reasons)], dtype=float)
            weights /= weights.sum()
            return_reason = str(rng.choice(reasons, p=weights))
        else:
            return_reason = ""

        rows.append({
            "order_id": f"ORD-{10001 + i}",
            "order_date": date.strftime("%Y-%m-%d"),
            "category": category,
            "product": product,
            "channel": channel,
            "region": region,
            "city": city,
            "units": qty,
            "unit_price": unit_price,
            "discount_pct": discount_pct,
            "revenue": revenue,
            "cost": cost,
            "profit": profit,
            "returned": returned,
            "return_reason": return_reason,
        })

    df = pd.DataFrame(rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(df):,} rows to {OUTPUT}")
    print(f"Date range: {df['order_date'].min()} to {df['order_date'].max()}")
    print(f"Gross revenue: INR {df['revenue'].sum():,.2f}")
    print(f"Net revenue (excl. returned): INR {df.loc[~df['returned'], 'revenue'].sum():,.2f}")
    print(f"Return rate: {df['returned'].mean() * 100:.2f}%")


if __name__ == "__main__":
    main()
