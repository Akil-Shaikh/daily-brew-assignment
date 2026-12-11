"""Deterministic script to expand orders.csv to 1,000 rows while preserving the 4 seed records."""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ORDERS_CSV = BASE_DIR / "data" / "orders.csv"

SEED_ORDER_IDS = {"DB10231", "DB10232", "DB10233", "DB10234"}

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Myra",
    "Pari", "Navya", "Riya", "Kavya", "Neha", "Pooja", "Rahul", "Siddharth",
    "Vikram", "Karan", "Nikhil", "Sneha", "Tanvi", "Priya",
]
LAST_INITIALS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

PINCODES = [
    "560034", "560001", "400050", "400001", "110017", "110001",
    "500081", "600001", "411001", "700001", "380015", "302001",
]

CATALOG = [
    ("Cold Brew 6-pack", 540),
    ("Hazelnut Cold Brew 6-pack", 570),
    ("Beans 250g", 399),
    ("Instant Coffee", 249),
    ("Cold Brew Single", 100),
]

COURIERS = [
    ("Delhivery", "DL"),
    ("BlueDart", "BD"),
    ("Xpressbees", "XB"),
]

STATUSES = ["delivered", "delivered", "delivered", "shipped", "packed", "returned"]


def load_seed_rows() -> list[dict]:
    """Read and preserve the 4 original assignment sample orders."""
    with open(ORDERS_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seeds = [r for r in rows if r["order_id"] in SEED_ORDER_IDS]
    if len(seeds) != len(SEED_ORDER_IDS):
        raise RuntimeError("Missing one or more original seed orders in data/orders.csv")
    return seeds


def generate_orders(target_total: int = 1000, seed: int = 42) -> list[dict]:
    """Deterministically generate realistic fictional orders starting from the 4 seed rows."""
    rng = random.Random(seed)
    seed_rows = load_seed_rows()

    # Build ~350 consistent fictional customer profiles (phone, name, pincode)
    customers = []
    for i in range(350):
        phone = f"98765{10000 + i:05d}"
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        pincode = rng.choice(PINCODES)
        customers.append((phone, name, pincode))

    base_start = datetime(2026, 11, 1, 8, 0, 0)
    generated = list(seed_rows)
    next_num = 10235

    while len(generated) < target_total:
        order_id = f"DB{next_num}"
        next_num += 1
        phone, name, pincode = rng.choice(customers)

        offset_seconds = rng.randint(0, 38 * 24 * 3600)
        created_dt = base_start + timedelta(seconds=offset_seconds)
        status = rng.choice(STATUSES)

        if status == "packed":
            courier = ""
            awb = ""
        else:
            courier_name, prefix = rng.choice(COURIERS)
            courier = courier_name
            awb = f"{prefix}{100000 + next_num}"

        product_name, unit_price = rng.choice(CATALOG)
        qty = rng.randint(1, 3)
        items = f"{product_name} x{qty}"
        total = unit_price * qty

        generated.append({
            "order_id": order_id,
            "customer_phone": phone,
            "customer_name": name,
            "created_at": created_dt.strftime("%Y-%m-%dT%H:%M:%S"),
            "status": status,
            "courier": courier,
            "awb": awb,
            "pincode": pincode,
            "items": items,
            "total": str(total),
        })

    return generated


def write_orders(rows: list[dict]) -> None:
    fieldnames = [
        "order_id", "customer_phone", "customer_name", "created_at",
        "status", "courier", "awb", "pincode", "items", "total",
    ]
    with open(ORDERS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    all_rows = generate_orders(target_total=1000, seed=42)
    write_orders(all_rows)
    print(f"Generated {len(all_rows)} rows in {ORDERS_CSV}")
