"""Generate a reproducible SYNTHETIC e-commerce dataset into SQLite.

Nothing here is real customer data. Every number comes from the random model below, seeded for repeatability.
Tables: customers, products, orders, order_items.
"""
import sqlite3, sys
from datetime import date, timedelta
import numpy as np

SEED = 42
N_CUSTOMERS = 6000
START, END = date(2023, 1, 1), date(2024, 12, 31)      # synthetic calendar: 24 months
CATEGORIES = {  # category: (number of products, price range in INR)
    "Electronics": (10, (1500, 25000)), "Home & Kitchen": (12, (300, 6000)), "Fashion": (14, (400, 4000)),
    "Beauty": (8, (150, 2500)), "Books": (8, (150, 900)), "Sports": (8, (500, 8000)),
    "Toys": (6, (250, 3000)), "Grocery": (6, (60, 900)),
}
CHANNELS = ["organic", "paid_search", "social", "email", "referral"]
CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad"]

SCHEMA = """
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, signup_date TEXT NOT NULL, city TEXT NOT NULL, channel TEXT NOT NULL);
CREATE TABLE products  (product_id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, price REAL NOT NULL, unit_cost REAL NOT NULL);
CREATE TABLE orders    (order_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers, order_date TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE order_items (order_id INTEGER NOT NULL REFERENCES orders, product_id INTEGER NOT NULL REFERENCES products, quantity INTEGER NOT NULL, unit_price REAL NOT NULL,
                          PRIMARY KEY (order_id, product_id));
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_date ON orders(order_date);
"""

def build(db_path, seed=SEED, n_customers=N_CUSTOMERS):
    rng = np.random.default_rng(seed)
    days_total = (END - START).days + 1

    # products
    products, pid = [], 1
    for cat, (n, (lo, hi)) in CATEGORIES.items():
        prices = np.round(np.exp(rng.uniform(np.log(lo), np.log(hi), n)), -1)
        for k, p in enumerate(prices, 1):
            margin = rng.uniform(0.15, 0.55)
            products.append((pid, f"{cat} item {k:02d}", cat, float(p), float(round(p * (1 - margin), 2))))
            pid += 1
    n_prod = len(products)
    # a few products are far more popular (Zipf-like weights)
    pop = rng.permutation(1.0 / np.arange(1, n_prod + 1) ** 0.8)
    pop /= pop.sum()

    # customers: signups grow over time
    w = np.linspace(0.6, 1.4, days_total); w /= w.sum()
    signup_idx = rng.choice(days_total, n_customers, p=w)
    customers = [(i + 1, (START + timedelta(int(d))).isoformat(), CITIES[rng.integers(len(CITIES))],
                  CHANNELS[rng.choice(len(CHANNELS), p=[.35, .25, .2, .1, .1])]) for i, d in enumerate(signup_idx)]

    # orders: a customer buys on signup day (first order) and then at a personal rate that decays over time (churn)
    month_boost = {11: 1.5, 12: 1.4, 10: 1.15}   # festive season
    orders, items, oid = [], [], 1
    for (cid, sd, _, ch) in customers:
        d0 = (date.fromisoformat(sd) - START).days
        rate = rng.gamma(2.0, 0.012)                       # orders per day for this customer while active
        decay = rng.uniform(0.004, 0.02)                   # daily decay of interest
        if ch == "referral": rate *= 1.3
        day, first = d0, True
        while day < days_total:
            cur = START + timedelta(day)
            if first:
                buy = rng.random() < 0.93                  # most signups do place a first order
            else:
                p = rate * np.exp(-decay * (day - d0)) * month_boost.get(cur.month, 1.0)
                buy = rng.random() < min(p, 0.5)
            if buy:
                status = "cancelled" if rng.random() < 0.04 else ("returned" if rng.random() < 0.05 else "completed")
                orders.append((oid, cid, cur.isoformat(), status))
                k = int(min(1 + rng.poisson(0.9), 5))
                chosen = rng.choice(n_prod, size=k, replace=False, p=pop)
                for j in chosen:
                    items.append((oid, products[j][0], int(1 + rng.poisson(0.3)), products[j][3]))
                oid += 1
            first = False
            day += 1
    con = sqlite3.connect(db_path)
    con.executescript("DROP TABLE IF EXISTS order_items; DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS products; DROP TABLE IF EXISTS customers;")
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)
    con.executemany("INSERT INTO products VALUES (?,?,?,?,?)", products)
    con.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
    con.executemany("INSERT INTO order_items VALUES (?,?,?,?)", items)
    con.commit(); con.close()
    return dict(customers=len(customers), products=len(products), orders=len(orders), order_items=len(items))

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "ecommerce.db"
    print(build(path))
