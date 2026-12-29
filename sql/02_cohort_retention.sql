-- Cohort retention: customers are grouped by the month of their FIRST completed order.
-- For each cohort we count how many of them order again in month 0, 1, 2 ... after that first month.
-- retention_pct = active customers in that month / cohort size.
WITH completed AS (
    SELECT customer_id, CAST(strftime('%Y', order_date) AS INT) * 12 + CAST(strftime('%m', order_date) AS INT) AS m
    FROM orders WHERE status = 'completed'
),
first_month AS (
    SELECT customer_id, MIN(m) AS cohort_m FROM completed GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT c.customer_id, f.cohort_m, c.m - f.cohort_m AS month_offset
    FROM completed c JOIN first_month f USING (customer_id)
),
cohort_size AS (
    SELECT cohort_m, COUNT(*) AS size FROM first_month GROUP BY cohort_m
)
SELECT printf('%04d-%02d', (a.cohort_m - 1) / 12, (a.cohort_m - 1) % 12 + 1) AS cohort,
       s.size                                                                  AS cohort_size,
       a.month_offset,
       COUNT(*)                                                                AS active_customers,
       ROUND(COUNT(*) * 100.0 / s.size, 1)                                     AS retention_pct
FROM activity a JOIN cohort_size s USING (cohort_m)
GROUP BY a.cohort_m, a.month_offset
ORDER BY a.cohort_m, a.month_offset;
