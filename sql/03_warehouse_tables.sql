-- Star schema. Dimensions use surrogate keys; fact rows are keyed by (order_id, line_no)
-- so reloads are idempotent (ON CONFLICT DO UPDATE).

CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_key     INTEGER PRIMARY KEY,         -- yyyymmdd
    full_date    DATE NOT NULL UNIQUE,
    year         SMALLINT NOT NULL,
    quarter      SMALLINT NOT NULL,
    month        SMALLINT NOT NULL,
    month_name   TEXT NOT NULL,
    week         SMALLINT NOT NULL,
    day_of_week  SMALLINT NOT NULL,
    is_weekend   BOOLEAN NOT NULL
);

-- TIL: generate_series builds a whole calendar in a single statement.
INSERT INTO warehouse.dim_date
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INTEGER,
    d::DATE,
    EXTRACT(YEAR FROM d)::SMALLINT,
    EXTRACT(QUARTER FROM d)::SMALLINT,
    EXTRACT(MONTH FROM d)::SMALLINT,
    TO_CHAR(d, 'Mon'),
    EXTRACT(WEEK FROM d)::SMALLINT,
    EXTRACT(ISODOW FROM d)::SMALLINT,
    EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series('2020-01-01'::DATE, '2030-12-31'::DATE, INTERVAL '1 day') AS d
ON CONFLICT (date_key) DO NOTHING;

CREATE TABLE IF NOT EXISTS warehouse.dim_region (
    region_key    SERIAL PRIMARY KEY,
    country_code  CHAR(2) NOT NULL UNIQUE,
    country_name  TEXT NOT NULL,
    region        TEXT NOT NULL,
    sub_region    TEXT
);

CREATE TABLE IF NOT EXISTS warehouse.dim_customer (
    customer_key          SERIAL PRIMARY KEY,
    customer_id           INTEGER NOT NULL UNIQUE,
    name                  TEXT,
    email                 TEXT,
    country_code          CHAR(2),
    signup_date           DATE,
    first_purchase_month  DATE
);

CREATE TABLE IF NOT EXISTS warehouse.dim_product (
    product_key  SERIAL PRIMARY KEY,
    product_id   INTEGER NOT NULL UNIQUE,
    title        TEXT,
    category     TEXT,
    brand        TEXT,
    list_price   NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_channel (
    channel_key   SERIAL PRIMARY KEY,
    channel_name  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS warehouse.fact_sales (
    order_id          INTEGER NOT NULL,
    line_no           INTEGER NOT NULL,
    date_key          INTEGER NOT NULL REFERENCES warehouse.dim_date (date_key),
    customer_key      INTEGER NOT NULL REFERENCES warehouse.dim_customer (customer_key),
    product_key       INTEGER NOT NULL REFERENCES warehouse.dim_product (product_key),
    region_key        INTEGER REFERENCES warehouse.dim_region (region_key),
    channel_key       INTEGER NOT NULL REFERENCES warehouse.dim_channel (channel_key),
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_local  NUMERIC(12, 2) NOT NULL,
    discount          NUMERIC(5, 4) NOT NULL DEFAULT 0,
    currency          CHAR(3) NOT NULL,
    revenue_local     NUMERIC(14, 2) NOT NULL,
    revenue_usd       NUMERIC(14, 2) NOT NULL,
    PRIMARY KEY (order_id, line_no)
);

CREATE INDEX IF NOT EXISTS ix_fact_sales_date_region
    ON warehouse.fact_sales (date_key, region_key);
CREATE INDEX IF NOT EXISTS ix_fact_sales_customer
    ON warehouse.fact_sales (customer_key);
