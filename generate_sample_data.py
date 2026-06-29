"""Run once to generate all raw datasets."""
import csv, random, os
from datetime import date, timedelta

random.seed(42)
os.makedirs("data/raw", exist_ok=True)

base = date(2023, 1, 1)

# --- customers.csv ---
regions   = ["North", "South", "East", "West"]
segments  = ["Consumer", "Corporate", "Home Office"]
customers = []
for i in range(1, 201):
    customers.append({
        "customer_id": f"C{i:04d}",
        "name":        f"Customer_{i}",
        "age":         random.randint(22, 65) if random.random() > 0.08 else "",
        "region":      random.choice(regions) if random.random() > 0.05 else "",
        "segment":     random.choice(segments),
        "email":       f"user{i}@example.com" if random.random() > 0.1 else "",
    })
for _ in range(5):
    customers.append(random.choice(customers[:50]))

with open("data/raw/customers.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=customers[0].keys())
    writer.writeheader()
    writer.writerows(customers)
print("Generated: data/raw/customers.csv")

# --- orders.csv ---
categories = ["Electronics", "Clothing", "Furniture", "Stationery"]
orders = []
for i in range(1, 501):
    orders.append({
        "order_id":    f"O{i:05d}",
        "customer_id": f"C{random.randint(1, 200):04d}",
        "category":    random.choice(categories),
        "amount":      round(random.uniform(10, 2000), 2) if random.random() > 0.04 else "",
        "quantity":    random.randint(1, 10),
        "order_date":  (base + timedelta(days=random.randint(0, 364))).isoformat(),
        "returned":    random.choice(["Yes", "No", "no", "YES"]),
    })

with open("data/raw/orders.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=orders[0].keys())
    writer.writeheader()
    writer.writerows(orders)
print("Generated: data/raw/orders.csv")

# --- superstore.csv ---
cats     = ["Electronics", "Clothing", "Furniture", "Stationery", "Office Supplies"]
sub_cats = {"Electronics": ["Phones","Laptops","Tablets"],
            "Clothing":    ["Shirts","Pants","Shoes"],
            "Furniture":   ["Chairs","Tables","Shelves"],
            "Stationery":  ["Pens","Notebooks","Binders"],
            "Office Supplies": ["Paper","Envelopes","Labels"]}
cities     = ["New York","Los Angeles","Chicago","Houston","Phoenix","Seattle","Boston","Dallas"]
ship_modes = ["Standard Class","Second Class","First Class","Same Day"]
superstore = []
for i in range(1, 1001):
    cat = random.choice(cats)
    superstore.append({
        "row_id":       i,
        "order_id":     f"US-2023-{random.randint(100000,999999)}",
        "order_date":   (base + timedelta(days=random.randint(0, 729))).isoformat(),
        "ship_mode":    random.choice(ship_modes),
        "customer_id":  f"CG-{random.randint(10000,99999)}",
        "city":         random.choice(cities),
        "category":     cat,
        "sub_category": random.choice(sub_cats[cat]),
        "sales":        round(random.uniform(5, 5000), 2) if random.random() > 0.03 else "",
        "quantity":     random.randint(1, 14),
        "discount":     round(random.choice([0, 0.1, 0.2, 0.3, 0.4, 0.5]), 2),
        "profit":       round(random.uniform(-500, 2000), 2) if random.random() > 0.03 else "",
    })

with open("data/raw/superstore.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=superstore[0].keys())
    writer.writeheader()
    writer.writerows(superstore)
print("Generated: data/raw/superstore.csv")