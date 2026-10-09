-- =============================================
-- Phase 5: SQL Performance Investigation
-- =============================================

-- Generate 500,000 realistic rows to create genuine scale
-- (product_id values 1-5 reference existing rows in `products`,
--  so the foreign key constraint is satisfied by construction)
INSERT INTO sales (sale_date, region, product, units_sold, product_id)
SELECT
    '2020-01-01'::date + (n % 2000),
    (ARRAY['North America', 'Europe', 'China', 'Asia Pacific'])[1 + (n % 4)],
    (ARRAY['Model S', 'Model 3', 'Model X', 'Model Y', 'Cybertruck'])[1 + (n % 5)],
    50 + (n % 500),
    1 + (n % 5)
FROM generate_series(1, 500000) AS n;

-- Confirm row count
SELECT count(*) FROM sales;

-- =============================================
-- Step 1: Baseline — no index
-- =============================================
-- Result: ~92.5 ms, Parallel Seq Scan
-- Bottleneck: parallel aggregation + merge + sort, NOT row lookup
EXPLAIN ANALYZE
SELECT region, product, AVG(units_sold), COUNT(*)
FROM sales
WHERE sale_date BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY region, product
ORDER BY AVG(units_sold) DESC;

-- =============================================
-- Step 2: Covering index
-- =============================================
-- Includes every column the query touches: filter column (sale_date),
-- group-by columns (region, product), and the aggregated column
-- (units_sold) — lets Postgres answer entirely from the index
-- (Index Only Scan), without reading the underlying table rows.
CREATE INDEX idx_sales_covering ON sales (sale_date, region, product, units_sold);

-- =============================================
-- Step 3: Re-run — first attempt (cold cache)
-- =============================================
-- Result: ~124.9 ms — appears SLOWER than baseline.
-- Buffers showed "read=121": the new index had never been cached,
-- so this run paid a one-time disk-read cost. Misleading if reported
-- as the final result.
EXPLAIN ANALYZE
SELECT region, product, AVG(units_sold), COUNT(*)
FROM sales
WHERE sale_date BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY region, product
ORDER BY AVG(units_sold) DESC;

-- =============================================
-- Step 4: Re-run — second attempt (warm cache, the real result)
-- =============================================
-- Result: ~65.8 ms, Parallel Index Only Scan, Heap Fetches: 0
-- Buffers showed "shared hit=133" with no "read" at all — fully cached.
-- This is the true, fair comparison against the ~92.5 ms baseline:
-- roughly a 29% improvement, achieved by eliminating table access
-- entirely rather than by speeding up row lookup.
EXPLAIN ANALYZE
SELECT region, product, AVG(units_sold), COUNT(*)
FROM sales
WHERE sale_date BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY region, product
ORDER BY AVG(units_sold) DESC;
