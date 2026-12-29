# E-commerce SQL analytics (synthetic data)

> **The data is synthetic.** `gen_data.py` simulates 6,000 customers, 72 products and their orders with a fixed random seed (42) and writes them to SQLite. No real company or customer data is used, and the findings describe this simulation, not a real business. The purpose of the project is the SQL and the pipeline around it.

![overview](results/overview.png)

## What it does
1. **Generates** a reproducible dataset into `ecommerce.db` (tables: `customers`, `products`, `orders`, `order_items`).
2. **Runs five commented SQL files** from Python (`sql/`), using window functions (`LAG`, `NTILE`, `RANK`, `SUM() OVER`) and CTEs:
   | File | Question |
   |---|---|
   | `01_revenue_trend.sql` | Monthly revenue, orders, buyers, average order value, gross margin, month-over-month growth |
   | `02_cohort_retention.sql` | Of the customers whose first order was in month X, what % order again N months later? |
   | `03_rfm_segments.sql` | Recency / Frequency / Monetary quintile scores and named segments |
   | `04_top_products.sql` | Top 15 products by revenue with margin and share of total |
   | `05_category_summary.sql` | Revenue, margin and buyers per category |
3. **Saves** CSVs, two charts and a generated `results/findings.md`.
4. **Tests** (`pytest`) check the generator and reconcile the SQL results against independent pandas calculations.

## Run it
```bash
pip install -r requirements.txt
python run_analysis.py      # about 5 seconds; rewrites ecommerce.db and everything in results/
python -m pytest -q         # 8 tests
```
Running it twice gives byte-identical CSVs (checked with `md5sum`).

## Results (measured on the synthetic data, `results/findings.md`)
- 6,000 customers, 18,469 orders, 35,088 order lines, 24 synthetic months (2023-01 to 2024-12).
- Completed-order revenue INR 118.3 million in total. 2024 is 69.7% above 2023, which mostly reflects the generator letting signups grow over time.
- Retention, size-weighted over cohorts: **36.5%** of customers order again one month after their first order, 22.3% at month 3, 9.5% at month 6.
- RFM: Champions (1,045 customers) bring 33.4% of revenue; the top 20% of buyers bring 54.7%.
- The top 10 products make 72.5% of revenue and Electronics is 64.5% of it (INR 76.3 M).

Segment definitions: Champions R>=4 & F>=4; Loyal R>=3 & F>=3; New / promising R>=4 & F<=2; At risk R<=2 & F>=4; Lost R<=2 & F<=2; everyone else "Needs attention".

## How the synthetic data is built (so you know what is baked in)
- Customers sign up over 24 months with a rising signup rate; five acquisition channels, eight cities.
- Each customer has a personal order rate that decays over time (churn). Referral customers order 30% more. October to December get a festive boost. 93% place a first order on signup day.
- 4% of orders are cancelled and about 5% of the rest are returned; only `completed` orders count as revenue.
- Product popularity follows a Zipf-like curve, **which is why a handful of products and the Electronics category dominate**. That concentration is a modelling choice, not a finding about real shoppers.

## Limitations
- Seasonality, churn and popularity were put in by the generator, so the analysis only shows that the SQL recovers what was built in.
- One seed, no confidence intervals. Cohorts near the end of the data have fewer observed months, so the long-offset retention averages use fewer cohorts.
- No discounts, shipping, tax, refunds amounts or stock are modelled. Prices are in INR but are not real prices.
- SQL is written for SQLite (`strftime`, `julianday`, `printf`); other databases need small changes.

## Files
`gen_data.py`, `run_analysis.py`, `sql/`, `test_pipeline.py`, `requirements.txt`, `results/`.
