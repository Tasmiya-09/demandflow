CREATE TABLE sales (
    id SERIAL PRIMARY KEY,
    sale_date DATE,
    region VARCHAR(50),
    product VARCHAR(50),
    units_sold INTEGER
);

INSERT INTO sales (sale_date, region, product, units_sold)
VALUES ('2026-03-15', 'North America', 'Model Y', 340);

SELECT * FROM sales;

INSERT INTO sales (id, sale_date, region, product, units_sold)
VALUES (1, '2026-04-01', 'Europe', 'Model 3', 200);

INSERT INTO sales (sale_date, region, product, units_sold)
VALUES
    ('2026-03-16', 'Europe', 'Model 3', 210),
    ('2026-03-17', 'China', 'Model Y', 500),
    ('2026-03-18', 'North America', 'Cybertruck', 150),
    ('2026-03-19', 'Asia Pacific', 'Model S', 80),
    ('2026-03-20', 'Europe', 'Model Y', 275);

SELECT * FROM sales;

SELECT * FROM sales
WHERE region='North America'

SELECT * FROM sales
ORDER BY units_sold DESC;

SELECT SUM(units_sold) FROM sales;

SELECT region, SUM(units_sold)
FROM sales
GROUP BY region;

SELECT region, COUNT(*)
FROM sales
GROUP BY region;

SELECT region, AVG(units_sold)
FROM sales
GROUP BY region;

SELECT region, COUNT(*)
FROM sales
GROUP BY region;

SELECT region, SUM(units_sold)
FROM sales
GROUP BY region
HAVING SUM(units_sold) > 400;

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50)
);

INSERT INTO products (name)
VALUES
    ('Model S'),
    ('Model 3'),
    ('Model X'),
    ('Model Y'),
    ('Cybertruck');

SELECT * FROM products;

ALTER TABLE sales
ADD COLUMN product_id INTEGER REFERENCES products(id);

SELECT * FROM sales;

UPDATE sales
SET product_id = 4
WHERE product = 'Model Y';

UPDATE sales
SET product_id = 2
WHERE product = 'Model 3';

UPDATE sales
SET product_id = 1
WHERE product = 'Model S';

UPDATE sales
SET product_id = 5
WHERE product = 'Cybertruck';

SELECT * FROM sales;

UPDATE sales
SET product_id = 99
WHERE id = 1;

SELECT * FROM sales;

SELECT sales.id, sales.sale_date, sales.region, products.name, sales.units_sold
FROM sales
JOIN products ON sales.product_id = products.id;

SELECT sales.id, sales.sale_date, sales.region, products.name, sales.units_sold

SELECT products.name, sales.units_sold
FROM products
LEFT JOIN sales ON products.id = sales.product_id;

EXPLAIN SELECT * FROM sales WHERE region = 'Europe';

CREATE INDEX idx_sales_region ON sales (region);

EXPLAIN SELECT * FROM sales WHERE region = 'Europe';

SELECT * FROM sales
ORDER BY units_sold ASC
LIMIT 2;

ALTER TABLE products
ADD CONSTRAINT unique_product_name UNIQUE (name);

INSERT INTO products (name) VALUES ('Model Y');