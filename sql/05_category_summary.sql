-- Revenue, margin and number of distinct buyers per product category (completed orders only).
SELECT p.category,
       COUNT(DISTINCT o.customer_id)                          AS buyers,
       SUM(oi.quantity)                                       AS units,
       ROUND(SUM(oi.quantity * oi.unit_price), 2)             AS revenue,
       ROUND(SUM(oi.quantity * (oi.unit_price - p.unit_cost)) * 100.0 / SUM(oi.quantity * oi.unit_price), 1) AS gross_margin_pct
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id AND o.status = 'completed'
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY revenue DESC;
