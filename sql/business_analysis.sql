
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
