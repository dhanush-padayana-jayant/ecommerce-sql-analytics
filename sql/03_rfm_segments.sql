-- RFM segmentation as of a fixed analysis date (the day after the last order in the data, passed in as :as_of).
--   Recency   = days since the last completed order (lower is better)
--   Frequency = number of completed orders
--   Monetary  = total revenue from completed orders
-- Each is split into quintiles with NTILE(5); 5 is best. Segment names come from the R and F scores.
WITH cust AS (
    SELECT o.customer_id,
           CAST(julianday(:as_of) - julianday(MAX(o.order_date)) AS INT) AS recency_days,
           COUNT(DISTINCT o.order_id)                                    AS frequency,
           SUM(oi.quantity * oi.unit_price)                              AS monetary
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY o.customer_id
),
scored AS (
    SELECT *,
           6 - NTILE(5) OVER (ORDER BY recency_days ASC)      AS r_score,   -- most recent buyers get 5
           NTILE(5) OVER (ORDER BY frequency ASC, monetary ASC) AS f_score,
           NTILE(5) OVER (ORDER BY monetary ASC)              AS m_score
    FROM cust
)
SELECT customer_id, recency_days, frequency, ROUND(monetary, 2) AS monetary, r_score, f_score, m_score,
       CASE WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New / promising'
            WHEN r_score <= 2 AND f_score >= 4 THEN 'At risk (was loyal)'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost / hibernating'
            ELSE 'Needs attention' END AS segment
FROM scored
ORDER BY monetary DESC;
