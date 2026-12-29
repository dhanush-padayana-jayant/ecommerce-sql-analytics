-- Monthly revenue trend.
-- Revenue counts only 'completed' orders (cancelled and returned orders are excluded).
-- LAG() gives the previous month so we can show month-over-month growth.
WITH monthly AS (
    SELECT strftime('%Y-%m', o.order_date)               AS month,
           COUNT(DISTINCT o.order_id)                     AS orders,
           COUNT(DISTINCT o.customer_id)                  AS buyers,
           SUM(oi.quantity * oi.unit_price)               AS revenue,
           SUM(oi.quantity * (oi.unit_price - p.unit_cost)) AS gross_profit
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p     ON p.product_id = oi.product_id
    WHERE o.status = 'completed'
    GROUP BY month
)
SELECT month, orders, buyers,
       ROUND(revenue, 2)                                         AS revenue,
       ROUND(revenue * 1.0 / orders, 2)                          AS avg_order_value,
       ROUND(gross_profit * 100.0 / revenue, 1)                  AS gross_margin_pct,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
             / LAG(revenue) OVER (ORDER BY month), 1)            AS mom_growth_pct
FROM monthly
ORDER BY month;
