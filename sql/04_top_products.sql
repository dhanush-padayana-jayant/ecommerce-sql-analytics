-- Top products by revenue, with units, gross margin and each product's share of total revenue.
-- RANK() lets ties share a rank; the share uses a window SUM over all products.
WITH sales AS (
    SELECT p.product_id, p.name, p.category,
           SUM(oi.quantity)                                   AS units,
           SUM(oi.quantity * oi.unit_price)                   AS revenue,
           SUM(oi.quantity * (oi.unit_price - p.unit_cost))   AS gross_profit
    FROM order_items oi
    JOIN orders o   ON o.order_id = oi.order_id AND o.status = 'completed'
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.product_id
)
SELECT RANK() OVER (ORDER BY revenue DESC)                    AS rank,
       name, category, units,
       ROUND(revenue, 2)                                      AS revenue,
       ROUND(gross_profit * 100.0 / revenue, 1)               AS gross_margin_pct,
       ROUND(revenue * 100.0 / SUM(revenue) OVER (), 2)       AS revenue_share_pct
FROM sales
ORDER BY revenue DESC
LIMIT 15;
