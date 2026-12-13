-- Staging -> warehouse. Every statement is an upsert, so re-running is safe.

INSERT INTO warehouse.dim_region (country_code, country_name, region, sub_region)
SELECT country_code, country_name, region, sub_region FROM staging.stg_regions
ON CONFLICT (country_code) DO UPDATE
SET country_name = EXCLUDED.country_name,
    region       = EXCLUDED.region,
    sub_region   = EXCLUDED.sub_region;

INSERT INTO warehouse.dim_customer (customer_id, name, email, country_code, signup_date)
SELECT customer_id, name, email, country_code, signup_date FROM staging.stg_customers
ON CONFLICT (customer_id) DO UPDATE
SET name         = EXCLUDED.name,
    email        = EXCLUDED.email,
    country_code = EXCLUDED.country_code,
    signup_date  = EXCLUDED.signup_date;

INSERT INTO warehouse.dim_product (product_id, title, category, brand, list_price)
SELECT product_id, title, category, brand, list_price FROM staging.stg_products
ON CONFLICT (product_id) DO UPDATE
SET title      = EXCLUDED.title,
    category   = EXCLUDED.category,
    brand      = EXCLUDED.brand,
    list_price = EXCLUDED.list_price;

INSERT INTO warehouse.dim_channel (channel_name)
SELECT DISTINCT channel FROM staging.stg_orders
ON CONFLICT (channel_name) DO NOTHING;

INSERT INTO warehouse.fact_sales (
    order_id, line_no, date_key, customer_key, product_key, region_key, channel_key,
    quantity, unit_price_local, discount, currency, revenue_local, revenue_usd
)
SELECT
    o.order_id,
    o.line_no,
    TO_CHAR(o.order_date, 'YYYYMMDD')::INTEGER,
    c.customer_key,
    p.product_key,
    r.region_key,
    ch.channel_key,
    o.quantity,
    o.unit_price,
    o.discount,
    o.currency,
    o.revenue_local,
    o.revenue_usd
FROM staging.stg_orders o
JOIN warehouse.dim_customer c ON c.customer_id = o.customer_id
JOIN warehouse.dim_product  p ON p.product_id  = o.product_id
JOIN warehouse.dim_channel  ch ON ch.channel_name = o.channel
LEFT JOIN warehouse.dim_region r ON r.country_code = c.country_code
ON CONFLICT (order_id, line_no) DO UPDATE
SET date_key         = EXCLUDED.date_key,
    customer_key     = EXCLUDED.customer_key,
    product_key      = EXCLUDED.product_key,
    region_key       = EXCLUDED.region_key,
    channel_key      = EXCLUDED.channel_key,
    quantity         = EXCLUDED.quantity,
    unit_price_local = EXCLUDED.unit_price_local,
    discount         = EXCLUDED.discount,
    currency         = EXCLUDED.currency,
    revenue_local    = EXCLUDED.revenue_local,
    revenue_usd      = EXCLUDED.revenue_usd;

-- Cohort key on the customer dimension.
UPDATE warehouse.dim_customer dc
SET first_purchase_month = x.first_month
FROM (
    SELECT f.customer_key, DATE_TRUNC('month', MIN(d.full_date))::DATE AS first_month
    FROM warehouse.fact_sales f
    JOIN warehouse.dim_date d USING (date_key)
    GROUP BY f.customer_key
) x
WHERE dc.customer_key = x.customer_key;
