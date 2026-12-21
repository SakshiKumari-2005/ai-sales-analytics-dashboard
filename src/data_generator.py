"""Realistic synthetic sales dataset generator for immediate out-of-the-box demos."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.config import SAMPLE_DATA_PATH


# Rich catalog of realistic products: (product_name, category, sub_category, base_price, cost_ratio)
PRODUCT_CATALOG = [
    # Technology
    ("ProBook Ultra 15 Laptop", "Technology", "Laptops", 1199.0, 0.72),
    ("AeroSlim 13 Ultrabook", "Technology", "Laptops", 949.0, 0.70),
    ("VisionEdge 27\" 4K Monitor", "Technology", "Monitors", 429.0, 0.65),
    ("UltraWide 34\" Curved Display", "Technology", "Monitors", 649.0, 0.68),
    ("ErgoWave Mechanical Keyboard", "Technology", "Accessories", 129.0, 0.45),
    ("PrecisionGlide Wireless Mouse", "Technology", "Accessories", 69.0, 0.42),
    ("SoundPro ANC Headset", "Technology", "Audio", 249.0, 0.55),
    ("ClearCall USB Conference Mic", "Technology", "Audio", 119.0, 0.48),
    ("ThunderDock Pro Hub", "Technology", "Accessories", 189.0, 0.52),
    ("NovaTab 11\" Tablet", "Technology", "Tablets", 529.0, 0.71),
    # Office Furniture
    ("Executive Mesh Ergonomic Chair", "Furniture", "Chairs", 449.0, 0.58),
    ("Lumina Standing Desk 60\"", "Furniture", "Desks", 599.0, 0.63),
    ("Compact Home Studio Desk", "Furniture", "Desks", 279.0, 0.60),
    ("Nordic Bookshelf 5-Tier", "Furniture", "Storage", 189.0, 0.64),
    ("Acoustic Office Partition", "Furniture", "Furnishings", 329.0, 0.74),
    ("Leather Task Chair Classic", "Furniture", "Chairs", 259.0, 0.79),
    ("Mobile Steel File Cabinet", "Furniture", "Storage", 169.0, 0.66),
    # Office Supplies
    ("Premium Copy Paper (5-Ream)", "Office Supplies", "Paper", 42.0, 0.50),
    ("LaserJet High-Yield Toner", "Office Supplies", "Printing", 145.0, 0.46),
    ("Smart Planner Bound Set", "Office Supplies", "Binders", 28.0, 0.35),
    ("Archival Storage Boxes (10pk)", "Office Supplies", "Storage", 54.0, 0.52),
    ("Magnetic Glass Whiteboard", "Office Supplies", "Presentation", 139.0, 0.54),
    ("Eco Ballpoint Pen Pack (50ct)", "Office Supplies", "Writing", 22.0, 0.38),
    # Cloud & Software
    ("TeamSync Pro Annual License", "Software", "Collaboration", 299.0, 0.22),
    ("DataVault Backup Suite", "Software", "Security", 399.0, 0.25),
    ("InsightFlow Analytics Add-on", "Software", "Analytics", 499.0, 0.20),
    ("ShieldGuard Endpoint Security", "Software", "Security", 199.0, 0.24),
    ("DesignCanvas Studio Plan", "Software", "Creative", 249.0, 0.28),
    # Smart Electronics
    ("SmartTherm Wi-Fi Controller", "Smart Devices", "Automation", 179.0, 0.59),
    ("PowerGrid 1500VA UPS", "Smart Devices", "Power", 219.0, 0.67),
    ("MeshLink AX6000 Router", "Smart Devices", "Networking", 269.0, 0.61),
    ("AirPure HEPA Desk Purifier", "Smart Devices", "Appliances", 159.0, 0.62),
]

REGIONS_CITIES = {
    "North": [
        ("New York", 0.38),
        ("Boston", 0.24),
        ("Chicago", 0.22),
        ("Detroit", 0.16),
    ],
    "South": [
        ("Austin", 0.32),
        ("Atlanta", 0.28),
        ("Miami", 0.24),
        ("Dallas", 0.16),
    ],
    "East": [
        ("Philadelphia", 0.30),
        ("Charlotte", 0.26),
        ("Washington DC", 0.28),
        ("Pittsburgh", 0.16),
    ],
    "West": [
        ("San Francisco", 0.34),
        ("Seattle", 0.28),
        ("Los Angeles", 0.24),
        ("Denver", 0.14),
    ],
}

SEGMENTS = ["Consumer", "Corporate", "Small Business", "Enterprise"]
SEGMENT_PROBS = [0.38, 0.28, 0.22, 0.12]

PAYMENT_METHODS = ["Credit Card", "UPI / Instant Pay", "Bank Transfer", "Debit Card", "Digital Wallet"]
PAYMENT_PROBS = [0.36, 0.22, 0.16, 0.14, 0.12]

FIRST_NAMES = [
    "Aarav", "Maya", "Liam", "Sophia", "Noah", "Priya", "Ethan", "Olivia",
    "Lucas", "Ananya", "Mason", "Emma", "Rohan", "Ava", "Logan", "Isabella",
    "Arjun", "Mia", "Oliver", "Charlotte", "Daniel", "Amelia", "Kabir", "Harper",
    "James", "Evelyn", "Benjamin", "Neha", "Elijah", "Grace", "Vikram", "Chloe",
]
LAST_NAMES = [
    "Sharma", "Patel", "Johnson", "Williams", "Brown", "Miller", "Davis", "Garcia",
    "Mehta", "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Martin", "Lee",
    "Verma", "Clark", "Lewis", "Walker", "Hall", "Young", "Allen", "King",
    "Kapoor", "Nair", "Wright", "Scott", "Torres", "Hill", "Green", "Adams",
]


def generate_sample_sales_data(
    n_customers: int = 340,
    start_date: str = "2024-01-01",
    end_date: str = "2026-11-30",
    seed: int = 42,
    save_path: Path | None = SAMPLE_DATA_PATH,
) -> pd.DataFrame:
    """Generate a realistic multi-year transactional sales dataset.

    Includes upward trend, Q4 holiday seasonality, day-of-week patterns,
    segment-dependent order sizes, promotional discounts, and a couple of
    intentionally low-margin / heavily discounted items so analytics and
    insights surface genuine business findings.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start=start_date, end=end_date, freq="D")

    # Build customer master table for consistent RFM & repeat behavior
    customer_ids = [f"CUST-{1001 + i}" for i in range(n_customers)]
    customer_names = [
        f"{FIRST_NAMES[i % len(FIRST_NAMES)]} {LAST_NAMES[(i * 7 + i // 4) % len(LAST_NAMES)]}"
        for i in range(n_customers)
    ]
    regions = list(REGIONS_CITIES.keys())
    customer_regions = rng.choice(regions, size=n_customers, p=[0.28, 0.23, 0.20, 0.29])
    customer_cities = []
    for reg in customer_regions:
        cities, probs = zip(*REGIONS_CITIES[reg])
        customer_cities.append(rng.choice(cities, p=probs))
    customer_segments = rng.choice(SEGMENTS, size=n_customers, p=SEGMENT_PROBS)
    customer_activity = rng.lognormal(mean=0.0, sigma=0.72, size=n_customers)
    customer_activity /= customer_activity.sum()

    # Pre-compute product weights
    product_weights = np.array([
        1.1, 0.9, 1.3, 0.8, 1.6, 1.7, 1.4, 0.9, 1.1, 0.85,
        1.25, 0.95, 1.1, 0.75, 0.35, 0.55, 0.65,
        1.8, 1.5, 1.4, 0.9, 0.65, 1.55,
        1.15, 0.85, 0.95, 1.1, 0.8,
        0.9, 0.7, 0.95, 0.6,
    ])
    product_weights /= product_weights.sum()

    records: list[dict] = []
    order_seq = 100001
    total_days = len(dates)

    for day_idx, dt in enumerate(dates):
        # Growth trend: ~34% expansion across the period
        trend_factor = 1.0 + 0.38 * (day_idx / max(total_days - 1, 1))
        # Annual seasonality: Q4 surge, gentle Q2 bump, slower Jan/Feb
        month = dt.month
        season_map = {
            1: 0.78, 2: 0.82, 3: 0.95, 4: 0.98, 5: 1.04, 6: 1.08,
            7: 0.97, 8: 1.01, 9: 1.07, 10: 1.15, 11: 1.34, 12: 1.42,
        }
        season_factor = season_map[month]
        # Weekly pattern: stronger mid-week & Saturday, quieter Sunday
        dow_map = {0: 0.94, 1: 1.06, 2: 1.12, 3: 1.10, 4: 1.15, 5: 0.92, 6: 0.72}
        dow_factor = dow_map[dt.dayofweek]

        expected_orders = 4.6 * trend_factor * season_factor * dow_factor
        n_orders = max(1, int(rng.poisson(expected_orders)))

        for _ in range(n_orders):
            c_idx = int(rng.choice(n_customers, p=customer_activity))
            seg = customer_segments[c_idx]
            reg = customer_regions[c_idx]
            city = customer_cities[c_idx]

            # Segment-aware payment method bias
            if seg in ("Enterprise", "Corporate"):
                pay = str(rng.choice(PAYMENT_METHODS, p=[0.44, 0.08, 0.34, 0.08, 0.06]))
            else:
                pay = str(rng.choice(PAYMENT_METHODS, p=[0.32, 0.28, 0.06, 0.18, 0.16]))

            p_idx = int(rng.choice(len(PRODUCT_CATALOG), p=product_weights))
            prod_name, cat, sub_cat, base_price, cost_ratio = PRODUCT_CATALOG[p_idx]

            # Quantity scaled by segment & product type
            if cat == "Office Supplies":
                qty_base = rng.integers(2, 10)
            elif seg == "Enterprise":
                qty_base = rng.integers(2, 8)
            elif seg == "Corporate":
                qty_base = rng.integers(1, 5)
            else:
                qty_base = rng.integers(1, 4)
            qty = int(qty_base)

            # Slight price fluctuation (+/- 4%)
            unit_price = round(float(base_price * rng.uniform(0.96, 1.04)), 2)

            # Promotional discount (stronger in Nov/Dec and on selected low-margin furniture)
            if prod_name in ("Leather Task Chair Classic", "Acoustic Office Partition"):
                discount = float(rng.choice([0.15, 0.20, 0.25, 0.30], p=[0.2, 0.3, 0.3, 0.2]))
            elif month in (11, 12):
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.15, 0.20], p=[0.20, 0.22, 0.28, 0.20, 0.10]))
            elif seg == "Enterprise":
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.12], p=[0.25, 0.35, 0.25, 0.15]))
            else:
                discount = float(rng.choice([0.0, 0.05, 0.10, 0.15], p=[0.50, 0.25, 0.17, 0.08]))

            gross_sales = unit_price * qty
            net_sales = round(gross_sales * (1.0 - discount), 2)
            unit_cost = base_price * cost_ratio * rng.uniform(0.97, 1.03)
            total_cost = round(unit_cost * qty, 2)
            profit = round(net_sales - total_cost, 2)

            records.append(
                {
                    "order_id": f"ORD-{order_seq}",
                    "order_date": dt.strftime("%Y-%m-%d"),
                    "customer_id": customer_ids[c_idx],
                    "customer_name": customer_names[c_idx],
                    "customer_segment": seg,
                    "product_name": prod_name,
                    "category": cat,
                    "sub_category": sub_cat,
                    "region": reg,
                    "city": city,
                    "payment_method": pay,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "discount": discount,
                    "sales": net_sales,
                    "cost": total_cost,
                    "profit": profit,
                }
            )
            order_seq += 1

    df = pd.DataFrame(records)
    df["order_date"] = pd.to_datetime(df["order_date"])

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(save_path, index=False)

    return df


def load_or_create_sample_data(path: Path = SAMPLE_DATA_PATH) -> pd.DataFrame:
    """Load the saved sample CSV if present, otherwise generate and persist it."""
    if path.exists():
        df = pd.read_csv(path)
        df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
        return df
    return generate_sample_sales_data(save_path=path)
