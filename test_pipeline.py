"""Tests: the generator is reproducible and consistent, and the SQL results reconcile with independent pandas calculations."""
import os, sqlite3, pandas as pd, pytest
import gen_data, run_analysis

@pytest.fixture(scope="module")
def db(tmp_path_factory):
    p = str(tmp_path_factory.mktemp("d") / "t.db")
    counts = gen_data.build(p, seed=7, n_customers=800)
    return p, counts

def table(p, q):
    con = sqlite3.connect(p); df = pd.read_sql_query(q, con); con.close(); return df

def test_generator_is_deterministic(tmp_path):
    a, b = str(tmp_path / "a.db"), str(tmp_path / "b.db")
    gen_data.build(a, seed=3, n_customers=200); gen_data.build(b, seed=3, n_customers=200)
    q = "SELECT * FROM order_items ORDER BY order_id, product_id"
    assert table(a, q).equals(table(b, q))
    gen_data.build(b, seed=4, n_customers=200)
    assert not table(a, q).equals(table(b, q))

def test_counts_and_integrity(db):
    p, counts = db
    for t, n in counts.items(): assert table(p, f"SELECT COUNT(*) n FROM {t}")["n"][0] == n and n > 0
    con = sqlite3.connect(p)
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []
    assert con.execute("SELECT COUNT(*) FROM orders o JOIN customers c USING(customer_id) WHERE o.order_date < c.signup_date").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM orders WHERE status NOT IN ('completed','cancelled','returned')").fetchone()[0] == 0
    assert con.execute("SELECT MIN(order_date), MAX(order_date) FROM orders").fetchone()[0] >= "2023-01-01"
    assert con.execute("SELECT COUNT(*) FROM order_items WHERE quantity < 1 OR unit_price <= 0").fetchone()[0] == 0
    con.close()

def test_revenue_matches_pandas(db):
    p, _ = db; r = run_analysis.analyse(p)
    df = table(p, "SELECT o.order_date, oi.quantity*oi.unit_price AS rev FROM orders o JOIN order_items oi USING(order_id) WHERE o.status='completed'")
    expect = df.assign(m=df.order_date.str[:7]).groupby("m").rev.sum()
    got = r["revenue"].set_index("month")["revenue"]
    assert list(got.index) == list(expect.index)
    assert (got - expect.round(2)).abs().max() < 0.05
    assert r["revenue"]["mom_growth_pct"].isna().sum() == 1   # only the first month has no previous month

def test_cohort_month_zero_is_everyone_and_sizes_add_up(db):
    p, _ = db; c = run_analysis.analyse(p)["cohort"]
    m0 = c[c.month_offset == 0]
    assert (m0.retention_pct == 100).all()
    n_buyers = table(p, "SELECT COUNT(DISTINCT customer_id) n FROM orders WHERE status='completed'")["n"][0]
    assert m0.cohort_size.sum() == n_buyers
    assert (c.retention_pct <= 100).all() and (c.active_customers <= c.cohort_size).all()

def test_cohort_matches_pandas_for_one_cohort(db):
    p, _ = db; c = run_analysis.analyse(p)["cohort"]
    o = table(p, "SELECT customer_id, order_date FROM orders WHERE status='completed'")
    o["m"] = pd.to_datetime(o.order_date).dt.to_period("M")
    first = o.groupby("customer_id").m.min(); o = o.join(first.rename("f"), on="customer_id")
    o["off"] = (o.m - o.f).apply(lambda x: x.n)
    coh = first.value_counts().sort_index().index[3]
    size = (first == coh).sum()
    exp = o[o.f == coh].groupby("off").customer_id.nunique()
    got = c[c.cohort == str(coh)].set_index("month_offset").active_customers
    assert (got == exp).all() and len(got) == len(exp) and c[c.cohort == str(coh)].cohort_size.iloc[0] == size

def test_rfm_covers_every_buyer_and_scores_in_range(db):
    p, _ = db; r = run_analysis.analyse(p); rfm = r["rfm"]
    assert rfm.customer_id.is_unique
    assert len(rfm) == table(p, "SELECT COUNT(DISTINCT customer_id) n FROM orders WHERE status='completed'")["n"][0]
    for col in ("r_score", "f_score", "m_score"): assert rfm[col].between(1, 5).all()
    assert rfm.segment.notna().all()
    # best-recency customers must have lower recency_days than worst-recency ones
    assert rfm[rfm.r_score == 5].recency_days.max() <= rfm[rfm.r_score == 1].recency_days.min()
    assert abs(rfm.monetary.sum() - r["revenue"].revenue.sum()) < 1

def test_top_products_sorted_and_shares_valid(db):
    p, _ = db; t = run_analysis.analyse(p)["products"]
    assert t.revenue.is_monotonic_decreasing and t["rank"].iloc[0] == 1
    assert 0 < t.revenue_share_pct.sum() <= 100.0001

def test_category_revenue_adds_up(db):
    p, _ = db; r = run_analysis.analyse(p)
    assert abs(r["categories"].revenue.sum() - r["revenue"].revenue.sum()) < 1
