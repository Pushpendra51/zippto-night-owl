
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


-- Q3: Night order share among delivered orders since launch

WITH launch_orders AS (
    SELECT
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    COUNT(*) AS total_delivered_orders,
    SUM(CASE
        WHEN order_hour >= 0 AND order_hour < 4 THEN 1
        ELSE 0
    END) AS night_orders,
    ROUND(
        100.0 * SUM(CASE
            WHEN order_hour >= 0 AND order_hour < 4 THEN 1
            ELSE 0
        END) / COUNT(*),
        2
    ) AS night_order_share_pct
FROM launch_orders;


-- Q4: Compare AOV between night and day orders since launch

WITH launch_orders AS (
    SELECT
        gmv,
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT
    CASE
        WHEN order_hour < 4 THEN 'Night'
        ELSE 'Day'
    END AS time_period,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM launch_orders
GROUP BY time_period
ORDER BY
    CASE WHEN time_period = 'Night' THEN 1 ELSE 2 END;


-- Q5: On-time delivery percentage — Night vs Day

WITH launch_orders AS (
    SELECT
        promised_minutes,
        delivered_minutes,
        EXTRACT(HOUR FROM created_at_ist) AS order_hour
    FROM orders
    WHERE status = 'DELIVERED'
      AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
classified_orders AS (
    SELECT
        CASE
            WHEN order_hour < 4 THEN 'Night'
            ELSE 'Day'
        END AS time_period,
        CASE
            WHEN delivered_minutes <= promised_minutes THEN 1
            ELSE 0
        END AS on_time
    FROM launch_orders
)
SELECT
    time_period,
    COUNT(*) AS total_delivered_orders,
    SUM(on_time) AS on_time_orders,
    ROUND(100.0 * SUM(on_time) / COUNT(*), 2) AS on_time_percentage
FROM classified_orders
GROUP BY time_period
ORDER BY
    CASE WHEN time_period = 'Night' THEN 1 ELSE 2 END;