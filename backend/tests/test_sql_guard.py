import pytest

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


@pytest.mark.parametrize("sql", ATTACKS)
def test_blocks_unsafe_queries(sql):
    with pytest.raises(UnsafeQueryError):
        validate_sql(sql)


def test_allows_simple_select():
    assert "sales_analytics" in validate_sql("SELECT region FROM sales_analytics")


def test_allows_cte():
    validate_sql("WITH t AS (SELECT * FROM sales_analytics) SELECT count() FROM t")


def test_adds_limit_when_missing():
    assert validate_sql("SELECT region FROM sales_analytics").endswith("LIMIT 1000")


def test_keeps_existing_limit():
    sql = validate_sql("SELECT region FROM sales_analytics LIMIT 5")
    assert "LIMIT 5" in sql and "1000" not in sql