
-- ==================================================
-- ZIPPTO NIGHT OWL
-- Q1: Total delivered orders after cleaning
-- Period: All 16 weeks
-- ==================================================

SELECT
    COUNT(*) AS delivered_orders
FROM orders
WHERE status = 'DELIVERED';

-- Expected result: 316981



-- =====================================================
-- Q2: NET GMV BY CITY SINCE LAUNCH
-- Launch date: 28 September 2026
-- =====================================================

WITH delivered AS (
    SELECT
        order_id,
        city,
        gmv
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),

refunds AS (
    SELECT
        REGEXP_REPLACE(order_id, '-R$', '') AS original_order_id,
        gmv AS refund_gmv
    FROM orders
    WHERE status = 'REFUNDED'
)

SELECT
    d.city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(d.gmv), 2) AS gross_gmv,
    ROUND(COALESCE(SUM(r.refund_gmv), 0), 2) AS refund_gmv,
    ROUND(
        SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0),
        2
    ) AS net_gmv
FROM delivered d
LEFT JOIN refunds r
    ON d.order_id = r.original_order_id
GROUP BY d.city
ORDER BY net_gmv DESC;
