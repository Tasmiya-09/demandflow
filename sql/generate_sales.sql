-- Regenerates the sales table with realistic, reproducible synthetic data.
-- Each row = one batch of sales for a day x region x product.
-- units = base x region weight x product weight x trend x quarter-end push x noise

BEGIN;

TRUNCATE sales RESTART IDENTITY;

SELECT setseed(0.42);

INSERT INTO sales (sale_date, region, product, product_id, units_sold)
SELECT
    d.day,
    r.region,
    p.name,
    p.id,
    GREATEST(1, round(
        30
        * r.weight
        * p.weight
        * (1 + 0.35 * (d.day - DATE '2024-01-01') / 1000.0)
        * CASE
              WHEN ((date_trunc('quarter', d.day) + INTERVAL '3 months')::date - d.day) <= 14
              THEN 1.6 ELSE 1.0
          END
        * (0.6 + random() * 0.8)
    ))::int
FROM (
    SELECT gs::date AS day
    FROM generate_series(DATE '2024-01-01', DATE '2026-09-30', INTERVAL '1 day') AS gs
) AS d
CROSS JOIN (VALUES
    ('North America', 1.30),
    ('China',         1.20),
    ('Europe',        0.90),
    ('Asia Pacific',  0.60)
) AS r(region, weight)
CROSS JOIN (
    SELECT id, name,
           CASE name
               WHEN 'Model Y'    THEN 1.60
               WHEN 'Model 3'    THEN 1.30
               WHEN 'Cybertruck' THEN 0.40
               WHEN 'Model S'    THEN 0.35
               WHEN 'Model X'    THEN 0.35
           END AS weight
    FROM products
) AS p
CROSS JOIN generate_series(1, 25) AS batch(n);

SELECT count(*) AS new_rows FROM sales;

COMMIT;

ANALYZE sales;