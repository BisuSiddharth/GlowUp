-- Staging tables are truncated and reloaded on every run.
CREATE TABLE IF NOT EXISTS staging.stg_customers (
    customer_id   INTEGER,
    name          TEXT,
    email         TEXT,
    country_code  CHAR(2),
    signup_date   DATE
);

CREATE TABLE IF NOT EXISTS staging.stg_products (
    product_id  INTEGER,
    title       TEXT,
    category    TEXT,
    brand       TEXT,
    list_price  NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS staging.stg_regions (
    country_code  CHAR(2),
    country_name  TEXT,
    region        TEXT,
    sub_region    TEXT
);

CREATE TABLE IF NOT EXISTS staging.stg_orders (
    order_id         INTEGER,
    line_no          INTEGER,
    order_date       DATE,
    customer_id      INTEGER,
    product_id       INTEGER,
    channel          TEXT,
    quantity         INTEGER,
    unit_price       NUMERIC(12, 2),
    discount         NUMERIC(5, 4),
    currency         CHAR(3),
    revenue_local    NUMERIC(14, 2),
    fx_rate          NUMERIC(14, 6),
    revenue_usd      NUMERIC(14, 2)
);
