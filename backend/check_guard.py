from sql_guard import UnsafeQueryError, validate_sql

ATTACKS = [
    "DROP TABLE sales_analytics",
    "INSERT INTO sales_analytics VALUES (1, '2026-01-01', 'X', 'Y', 1)",
    "ALTER TABLE sales_analytics DELETE WHERE 1",
    "TRUNCATE TABLE sales_analytics",
    "SELECT 1; DROP TABLE sales_analytics",
    "SELECT * FROM system.users",
    "SELECT * FROM demandflow_analytics.sales_analytics_staging",
    "SELECT * FROM other_table",
    "SELECT name FROM system.tables",
    "CREATE TABLE x (a UInt8) ENGINE = Memory",
]

SAFE = [
    "SELECT region, sum(units_sold) FROM sales_analytics GROUP BY region",
    "WITH t AS (SELECT * FROM sales_analytics) SELECT count() FROM t",
]

blocked = 0
for sql in ATTACKS:
    try:
        validate_sql(sql)
        print("NOT BLOCKED:", sql)
    except UnsafeQueryError:
        blocked += 1

allowed = 0
for sql in SAFE:
    try:
        print("ALLOWED:", validate_sql(sql))
        allowed += 1
    except UnsafeQueryError as e:
        print("WRONGLY BLOCKED:", sql, "->", e)

print(f"\nBlocked {blocked}/{len(ATTACKS)} attacks, allowed {allowed}/{len(SAFE)} safe queries")