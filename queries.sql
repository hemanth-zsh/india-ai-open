-- Zippto Night Owl: Cleaned Views + All 12 Business Questions (PostgreSQL / DuckDB SQL)
-- Definitions:
--   Night = 00:00 to 03:59:59 IST (hours 0, 1, 2, 3)
--   Since launch = created_at_ist >= '2026-09-28 00:00:00+05:30'
--   Dataset window = 2026-08-03 to 2026-11-22 (16 weeks; 56 nights since launch)

WITH normalized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
        CASE LOWER(TRIM(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
        END AS city,
        CASE
            WHEN source_system = 'legacy_pos'
                THEN CAST(created_at AS TIMESTAMPTZ) AT TIME ZONE 'Asia/Kolkata'
            ELSE CAST(created_at AS TIMESTAMP)
        END AS created_at_ist,
        source_system,
        status,
        gmv,
        discount,
        delivery_fee,
        promo_code,
        promised_minutes,
        delivered_minutes,
        is_test,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system) AS rn
    FROM raw_orders
),
deduped AS (
    SELECT * FROM normalized WHERE rn = 1 AND is_test = FALSE
),
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS base_order_id,
        SUM(gmv) AS refund_gmv_neg
    FROM deduped
    WHERE status = 'REFUNDED'
    GROUP BY 1
),
clean_orders AS (
    SELECT
        d.*,
        COALESCE(r.refund_gmv_neg, 0.0) AS refund_gmv_neg,
        d.gmv + COALESCE(r.refund_gmv_neg, 0.0) AS net_gmv,
        EXTRACT(HOUR FROM d.created_at_ist)::INT AS hour_ist,
        (EXTRACT(HOUR FROM d.created_at_ist)::INT IN (0, 1, 2, 3)) AS is_night,
        (d.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00') AS since_launch,
        c.rider_cost_per_order AS rider_cost,
        (0.22 * (d.gmv - d.discount) + d.delivery_fee) AS net_revenue
    FROM deduped d
    LEFT JOIN refunds r ON d.order_id = r.base_order_id
    LEFT JOIN cost_rider_by_hour c
        ON EXTRACT(HOUR FROM d.created_at_ist)::INT = c.hour
    WHERE d.status = 'DELIVERED'
)

-- Q1. Delivered orders after cleaning (all 16 weeks) -> 316,981
SELECT COUNT(*) AS q1_delivered_orders FROM clean_orders;

-- Q2. Net GMV by city since launch (ranked)
SELECT
    city,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM clean_orders
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3. Share of orders since launch that are night (%) -> 16.89%
SELECT
    ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2) AS night_share_pct
FROM clean_orders
WHERE since_launch;

-- Q4. AOV (GMV) of night and day orders since launch -> Night 475.08, Day 575.30
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS day_part,
    ROUND(AVG(gmv), 2) AS aov
FROM clean_orders
WHERE since_launch
GROUP BY 1;

-- Q5. On-time % for night and day orders since launch -> Night 80.31%, Day 66.58%
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS day_part,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 2) AS on_time_pct
FROM clean_orders
WHERE since_launch
GROUP BY 1;

-- Q6. Contribution margin per order since launch -> Night -21.52, Day +97.17
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS day_part,
    ROUND(
        (SUM(net_revenue - rider_cost - 7.0)
         - CASE WHEN is_night THEN 16 * 56 * 2300.0 ELSE 0.0 END
        ) / COUNT(*), 2
    ) AS cm_per_order
FROM clean_orders
WHERE since_launch
GROUP BY is_night;

-- Q7. City with most negative CM per night order -> Hyderabad (-52.14)
SELECT
    city,
    ROUND((SUM(net_revenue - rider_cost - 7.0) - (4 * 56 * 2300.0)) / COUNT(*), 2) AS cm_per_night_order
FROM clean_orders
WHERE since_launch AND is_night
GROUP BY city
ORDER BY cm_per_night_order ASC
LIMIT 1;

-- Q8. Night repeat rate (2+ night orders since launch) -> 85.72%
SELECT
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM clean_orders
    WHERE since_launch AND is_night
    GROUP BY customer_id
) t;

-- Q9. Refund rate (refunded GMV as % of GMV) -> Night 2.72%, Day 1.81%
SELECT
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS day_part,
    ROUND(100.0 * SUM(-refund_gmv_neg) / SUM(gmv), 2) AS refund_rate_pct
FROM clean_orders
WHERE since_launch
GROUP BY 1;

-- Q10. Duplicate order rows removed -> 3,702
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM raw_orders;

-- Q11. Raw rows stamped in UTC -> 102,224
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z';

-- Q12. Experiment: night orders per assigned user & % lift -> 0.7467 vs 0.6501 (+14.85%)
WITH user_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN clean_orders o
        ON e.customer_id = o.customer_id
       AND o.since_launch
       AND o.is_night
    GROUP BY 1, 2
),
grp AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders::FLOAT) AS orders_per_user
    FROM user_orders
    GROUP BY 1
)
SELECT * FROM grp;
