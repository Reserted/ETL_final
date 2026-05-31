-- =====================================================================
-- ETL: Japan + Myanmar stores  (PostgreSQL)
-- staging -> transformation -> presentation, then analytics
-- Run in psql:  psql "<your DATABASE_URL>" -f this_file.sql
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Schemas (the three layers)
-- ---------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS transformation;
CREATE SCHEMA IF NOT EXISTS presentation;


-- =====================================================================
-- 1. EXTRACT : source CSVs -> staging  (raw, all TEXT, as-is)
-- =====================================================================
DROP TABLE IF EXISTS staging.japan_branch, staging.japan_customers,
  staging.japan_items, staging.japan_payment, staging.japan_sales_data,
  staging.myanmar_branch, staging.myanmar_customers, staging.myanmar_items,
  staging.myanmar_payment, staging.myanmar_sales_data CASCADE;

CREATE TABLE staging.japan_branch       (id TEXT, name TEXT, city TEXT);
CREATE TABLE staging.japan_customers    (id TEXT, name TEXT, membership TEXT, gender TEXT);
CREATE TABLE staging.japan_items        (id TEXT, product_name TEXT, category TEXT, price TEXT);
CREATE TABLE staging.japan_payment      (id TEXT, name TEXT);
CREATE TABLE staging.japan_sales_data   (invoice_id TEXT, branch_id TEXT, customer_id TEXT,
                                         product_id TEXT, quantity TEXT, date TEXT,
                                         time TEXT, payment TEXT, rating TEXT);

CREATE TABLE staging.myanmar_branch     (id TEXT, name TEXT, city TEXT);
CREATE TABLE staging.myanmar_customers  (id TEXT, name TEXT, type TEXT, gender TEXT);
CREATE TABLE staging.myanmar_items      (id TEXT, name TEXT, type TEXT, price TEXT);
CREATE TABLE staging.myanmar_payment    (id TEXT, name TEXT);
CREATE TABLE staging.myanmar_sales_data (invoice_id TEXT, branch_id TEXT, customer_id TEXT,
                                         product_id TEXT, quantity TEXT, date TEXT,
                                         time TEXT, payment TEXT, rating TEXT);

-- Load the files.
--
-- IN psql:  uncomment the \copy lines below and run the whole file.
-- IN pgAdmin: \copy does NOT work. Instead, after running the CREATE TABLE
--   statements above, load each CSV via the GUI:
--     staging table  ->  right-click  ->  Import/Export Data...  ->  Import
--       Filename = the CSV,  Format = csv,  Header = ON
--       (for both *_sales_data tables only, set Quote = "  )
--   Mapping:
--     staging.japan_branch       <- japan_store/japan_branch.csv
--     staging.japan_customers    <- japan_store/japan_Customers.csv
--     staging.japan_items        <- japan_store/japan_items.csv
--     staging.japan_payment      <- japan_store/japan_payment.csv
--     staging.japan_sales_data   <- japan_store/sales_data.csv
--     staging.myanmar_branch     <- myanmar_store/myanmar_branch.csv
--     staging.myanmar_customers  <- myanmar_store/myanmar_customers.csv
--     staging.myanmar_items      <- myanmar_store/myanmar_items.csv
--     staging.myanmar_payment    <- myanmar_store/myanmar_payment.csv
--     staging.myanmar_sales_data <- myanmar_store/sales_data.csv
--   Then run everything from section 2 (TRANSFORM) onward.
--
\copy staging.japan_branch       FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/japan_store/japan_branch.csv'      WITH (FORMAT csv, HEADER true);
\copy staging.japan_customers    FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/japan_store/japan_Customers.csv'   WITH (FORMAT csv, HEADER true);
\copy staging.japan_items        FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/japan_store/japan_items.csv'       WITH (FORMAT csv, HEADER true);
\copy staging.japan_payment      FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/japan_store/japan_payment.csv'     WITH (FORMAT csv, HEADER true);
\copy staging.japan_sales_data   FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/japan_store/sales_data.csv'        WITH (FORMAT csv, HEADER true, QUOTE '"');
\copy staging.myanmar_branch     FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/myanmar_store/myanmar_branch.csv'    WITH (FORMAT csv, HEADER true);
\copy staging.myanmar_customers  FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/myanmar_store/myanmar_customers.csv' WITH (FORMAT csv, HEADER true);
\copy staging.myanmar_items      FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/myanmar_store/myanmar_items.csv'     WITH (FORMAT csv, HEADER true);
\copy staging.myanmar_payment    FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/myanmar_store/myanmar_payment.csv'   WITH (FORMAT csv, HEADER true);
\copy staging.myanmar_sales_data FROM 'C:/Users/selei/Documents/etl/etl-activity/data/source/myanmar_store/sales_data.csv'        WITH (FORMAT csv, HEADER true, QUOTE '"');


-- =====================================================================
-- 2. TRANSFORM : staging -> transformation  (clean + standardize)
--    - cast types, NULL out blanks, drop dupes / bad rows
--    - unify column names across stores
--    - standardize price to USD (Japan JPY -> USD @ 109; Myanmar already USD)
-- =====================================================================
DROP TABLE IF EXISTS
  transformation.japan_branch_cleaned, transformation.japan_customers_cleaned,
  transformation.japan_items_cleaned, transformation.japan_payment_cleaned,
  transformation.japan_sales_data_cleaned, transformation.myanmar_branch_cleaned,
  transformation.myanmar_customers_cleaned, transformation.myanmar_items_cleaned,
  transformation.myanmar_payment_cleaned, transformation.myanmar_sales_data_cleaned CASCADE;

-- NOTE: every staging column is cast to ::text before trim()/regex so this
-- works whether staging loaded as TEXT or pgAdmin auto-typed it (int/numeric).

-- --- BRANCH (lookup) -------------------------------------------------
CREATE TABLE transformation.japan_branch_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name,
       NULLIF(trim(city::text),'') AS city, 'Japan' AS country
FROM staging.japan_branch WHERE id::text ~ '^\d+$';

CREATE TABLE transformation.myanmar_branch_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name,
       NULLIF(trim(city::text),'') AS city, 'Myanmar' AS country
FROM staging.myanmar_branch WHERE id::text ~ '^\d+$';

-- --- PAYMENT (lookup) ------------------------------------------------
CREATE TABLE transformation.japan_payment_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name, 'Japan' AS country
FROM staging.japan_payment WHERE id::text ~ '^\d+$';

CREATE TABLE transformation.myanmar_payment_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name, 'Myanmar' AS country
FROM staging.myanmar_payment WHERE id::text ~ '^\d+$';

-- --- CUSTOMERS (Myanmar `type` -> `membership`) ----------------------
CREATE TABLE transformation.japan_customers_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name,
       NULLIF(trim(membership::text),'') AS membership,
       NULLIF(trim(gender::text),'') AS gender, 'Japan' AS country
FROM staging.japan_customers
WHERE id::text ~ '^\d+$' AND NULLIF(trim(name::text),'') IS NOT NULL;

CREATE TABLE transformation.myanmar_customers_cleaned AS
SELECT DISTINCT id::int AS id, NULLIF(trim(name::text),'') AS name,
       NULLIF(trim(type::text),'') AS membership,
       NULLIF(trim(gender::text),'') AS gender, 'Myanmar' AS country
FROM staging.myanmar_customers
WHERE id::text ~ '^\d+$' AND NULLIF(trim(name::text),'') IS NOT NULL;

-- --- ITEMS (unify names; standardize price to USD) -------------------
-- Japan: price in JPY -> /109 ; Myanmar: already USD
CREATE TABLE transformation.japan_items_cleaned AS
SELECT DISTINCT id::int AS id,
       NULLIF(trim(product_name::text),'') AS product_name,
       NULLIF(trim(category::text),'')     AS category,
       round(price::numeric, 2)               AS price_original,
       'JPY'                                   AS currency,
       round((price::numeric / 109.0), 2)      AS price_usd,
       'Japan'                                 AS country
FROM staging.japan_items
WHERE id::text ~ '^\d+$' AND price::text ~ '^[0-9.]+$'
  AND NULLIF(trim(product_name::text),'') IS NOT NULL;

CREATE TABLE transformation.myanmar_items_cleaned AS
SELECT DISTINCT id::int AS id,
       NULLIF(trim(name::text),'') AS product_name,
       NULLIF(trim(type::text),'') AS category,
       round(price::numeric, 2) AS price_original,
       'USD'                    AS currency,
       round(price::numeric, 2) AS price_usd,
       'Myanmar'                AS country
FROM staging.myanmar_items
WHERE id::text ~ '^\d+$' AND price::text ~ '^[0-9.]+$'
  AND NULLIF(trim(name::text),'') IS NOT NULL;

-- --- SALES (cast types, drop dupes & rows missing keys) --------------
CREATE TABLE transformation.japan_sales_data_cleaned AS
SELECT DISTINCT
       NULLIF(trim(invoice_id::text),'')          AS invoice_id,
       branch_id::int                             AS branch_id,
       customer_id::int                           AS customer_id,
       product_id::int                            AS product_id,
       quantity::int                              AS quantity,
       payment::int                               AS payment,
       date::date                                 AS date,
       time::time                                 AS time,
       NULLIF(trim(rating::text),'')::numeric     AS rating,
       'Japan'                                    AS country
FROM staging.japan_sales_data
WHERE NULLIF(trim(invoice_id::text),'') IS NOT NULL
  AND branch_id::text ~ '^\d+$' AND customer_id::text ~ '^\d+$' AND product_id::text ~ '^\d+$';

CREATE TABLE transformation.myanmar_sales_data_cleaned AS
SELECT DISTINCT
       NULLIF(trim(invoice_id::text),'')          AS invoice_id,
       branch_id::int                             AS branch_id,
       customer_id::int                           AS customer_id,
       product_id::int                            AS product_id,
       quantity::int                              AS quantity,
       payment::int                               AS payment,
       date::date                                 AS date,
       time::time                                 AS time,
       NULLIF(trim(rating::text),'')::numeric     AS rating,
       'Myanmar'                                  AS country
FROM staging.myanmar_sales_data
WHERE NULLIF(trim(invoice_id::text),'') IS NOT NULL
  AND branch_id::text ~ '^\d+$' AND customer_id::text ~ '^\d+$' AND product_id::text ~ '^\d+$';


-- =====================================================================
-- 3. LOAD : transformation -> presentation.big_table (consolidated)
-- =====================================================================
DROP TABLE IF EXISTS presentation.big_table;

CREATE TABLE presentation.big_table AS
WITH combined AS (
    -- JAPAN
    SELECT s.invoice_id, s.country, b.city,
           c.name AS customer_name, c.membership, c.gender,
           i.product_name, i.category, s.quantity,
           i.price_original, i.currency, i.price_usd,
           round(s.quantity * i.price_usd, 2) AS line_total_usd,
           p.name AS payment_type, s.date, s.time, s.rating
    FROM transformation.japan_sales_data_cleaned s
    LEFT JOIN transformation.japan_branch_cleaned    b ON s.branch_id   = b.id
    LEFT JOIN transformation.japan_customers_cleaned c ON s.customer_id = c.id
    LEFT JOIN transformation.japan_items_cleaned     i ON s.product_id  = i.id
    LEFT JOIN transformation.japan_payment_cleaned   p ON s.payment     = p.id

    UNION ALL

    -- MYANMAR
    SELECT s.invoice_id, s.country, b.city,
           c.name AS customer_name, c.membership, c.gender,
           i.product_name, i.category, s.quantity,
           i.price_original, i.currency, i.price_usd,
           round(s.quantity * i.price_usd, 2) AS line_total_usd,
           p.name AS payment_type, s.date, s.time, s.rating
    FROM transformation.myanmar_sales_data_cleaned s
    LEFT JOIN transformation.myanmar_branch_cleaned    b ON s.branch_id   = b.id
    LEFT JOIN transformation.myanmar_customers_cleaned c ON s.customer_id = c.id
    LEFT JOIN transformation.myanmar_items_cleaned     i ON s.product_id  = i.id
    LEFT JOIN transformation.myanmar_payment_cleaned   p ON s.payment     = p.id
)
SELECT * FROM combined;


-- =====================================================================
-- 4. ANALYTICS : 5 insights (all monetary values in USD)
-- =====================================================================

-- 1) Total revenue by country
SELECT country, round(sum(line_total_usd), 2) AS revenue_usd
FROM presentation.big_table
GROUP BY country
ORDER BY revenue_usd DESC;

-- 2) Top 5 product categories by revenue
SELECT category, round(sum(line_total_usd), 2) AS revenue_usd
FROM presentation.big_table
GROUP BY category
ORDER BY revenue_usd DESC
LIMIT 5;

-- 3) Top 5 individual products by units sold
SELECT country, product_name, sum(quantity) AS units_sold
FROM presentation.big_table
GROUP BY country, product_name
ORDER BY units_sold DESC
LIMIT 5;

-- 4) Payment method popularity (share of transactions)
SELECT payment_type,
       count(*) AS transactions,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_of_total
FROM presentation.big_table
GROUP BY payment_type
ORDER BY transactions DESC;

-- 5) Average rating overall and by membership tier
SELECT membership,
       round(avg(rating), 2)        AS avg_rating,
       round(avg(avg(rating)) OVER (), 2) AS overall_avg_rating
FROM presentation.big_table
GROUP BY membership
ORDER BY avg_rating DESC;
