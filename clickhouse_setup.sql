-- =============================================
-- ClickHouse setup for DemandFlow (Phase 2)
-- Everything run in this session, in order
-- =============================================

-- Check default databases available at start
SHOW DATABASES;

-- Create our own database, separate from 'default'
-- (same reasoning as Postgres: keep our work isolated)
CREATE DATABASE demandflow_analytics;

-- Confirm it now appears in the list
SHOW DATABASES;

-- Switch into our new database
USE demandflow_analytics;

-- Create the analytical table
-- MergeTree = ClickHouse's main table engine for analytics
-- ORDER BY physically sorts data on disk by these columns,
-- so range queries (by date/region) can skip irrelevant data
CREATE TABLE sales_analytics (
    sale_date Date,
    region String,
    product String,
    units_sold UInt32
)
ENGINE = MergeTree()
ORDER BY (sale_date, region);

-- Confirm the table structure
DESCRIBE sales_analytics;

-- Insert the same 6 rows that exist in Postgres's 'sales' table,
-- so results can be directly compared between the two systems
INSERT INTO sales_analytics (sale_date, region, product, units_sold) VALUES
('2026-03-15', 'North America', 'Model Y', 340),
('2026-03-16', 'Europe', 'Model 3', 210),
('2026-03-17', 'China', 'Model Y', 500),
('2026-03-18', 'North America', 'Cybertruck', 150),
('2026-03-19', 'Asia Pacific', 'Model S', 80),
('2026-03-20', 'Europe', 'Model Y', 275);

-- Confirm the data landed correctly
SELECT * FROM sales_analytics;

-- Run the same aggregation query used in Postgres, to compare results
SELECT region, SUM(units_sold) FROM sales_analytics GROUP BY region;

-- Inspect ClickHouse's execution plan for this query
-- (compared against Postgres's EXPLAIN output from Phase 1)
EXPLAIN SELECT region, SUM(units_sold) FROM sales_analytics GROUP BY region;

-- NOTE: generate_series() is Postgres-only syntax and does not exist
-- in ClickHouse. ClickHouse's equivalent is numbers().
-- SELECT generate_series(1, 5);  -- fails: Function does not exist

-- ClickHouse's row-generating table function, starts at 0
SELECT number FROM numbers(5);

-- Generate 1,000 rows of realistic fake sales data and insert them,
-- to test aggregation performance at a larger (though still small) scale
INSERT INTO sales_analytics (sale_date, region, product, units_sold)
SELECT
    toDate('2024-01-01') + number AS sale_date,
    arrayElement(['North America', 'Europe', 'China', 'Asia Pacific'], (number % 4) + 1) AS region,
    arrayElement(['Model S', 'Model 3', 'Model X', 'Model Y', 'Cybertruck'], (number % 5) + 1) AS product,
    (number % 500) + 50 AS units_sold
FROM numbers(1000);

-- Re-run the same aggregation now that the table has 1,000+ rows
SELECT region, SUM(units_sold) FROM sales_analytics GROUP BY region;
