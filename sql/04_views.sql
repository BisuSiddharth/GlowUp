-- Analytics views read by the dashboard.

CREATE OR REPLACE VIEW warehouse.vw_monthly_revenue AS
SELECT
    DATE_TRUNC('month', d.full_date)::DATE AS month,
    SUM(f.revenue_usd)                     AS revenue_usd,
    COUNT(DISTINCT f.order_id)             AS orders,
    COUNT(DISTINCT f.customer_key)         AS active_customers
FROM warehouse.fact_sales f
JOIN warehouse.dim_date d USING (date_key)
GROUP BY 1;

CREATE OR REPLACE VIEW warehouse.vw_regional_summary AS
SELECT
    r.region,
    r.country_code,
    r.country_name,
    SUM(f.revenue_usd)                                         AS revenue_usd,
    COUNT(DISTINCT f.order_id)                                 AS orders,
    ROUND(SUM(f.revenue_usd) / NULLIF(COUNT(DISTINCT f.order_id), 0), 2) AS avg_order_value
FROM warehouse.fact_sales f
JOIN warehouse.dim_region r USING (region_key)
GROUP BY r.region, r.country_code, r.country_name;

-- Cohorts: a window function gives each customer's first active month in one pass.
CREATE OR REPLACE VIEW warehouse.vw_customer_cohorts AS
WITH monthly AS (
    SELECT DISTINCT
        f.customer_key,
        DATE_TRUNC('month', d.full_date)::DATE AS order_month
    FROM warehouse.fact_sales f
    JOIN warehouse.dim_date d USING (date_key)
),
tagged AS (
    SELECT
        customer_key,
        order_month,
        MIN(order_month) OVER (PARTITION BY customer_key) AS cohort_month
    FROM monthly
)
SELECT
    cohort_month,
    ((EXTRACT(YEAR FROM order_month) - EXTRACT(YEAR FROM cohort_month)) * 12
     + (EXTRACT(MONTH FROM order_month) - EXTRACT(MONTH FROM cohort_month)))::INTEGER
        AS months_since_first,
    COUNT(DISTINCT customer_key) AS active_customers
FROM tagged
GROUP BY cohort_month, months_since_first;
