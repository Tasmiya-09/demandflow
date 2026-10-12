import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"sales_analytics"}
MAX_ROWS = 1000


class UnsafeQueryError(ValueError):
    pass


def validate_sql(sql: str) -> str:
    try:
        statements = [s for s in sqlglot.parse(sql, read="clickhouse") if s is not None]
    except sqlglot.errors.ParseError as e:
        raise UnsafeQueryError(f"Could not parse SQL: {e}") from e

    if len(statements) != 1:
        raise UnsafeQueryError("Exactly one SQL statement is allowed.")

    stmt = statements[0]
    if not isinstance(stmt, exp.Query):
        raise UnsafeQueryError("Only SELECT queries are allowed.")

    cte_names = {cte.alias for cte in stmt.find_all(exp.CTE)}
    for table in stmt.find_all(exp.Table):
        if table.db or table.name not in ALLOWED_TABLES | cte_names:
            raise UnsafeQueryError(f"Table not allowed: {table.sql(dialect='clickhouse')}")

    if stmt.args.get("limit") is None:
        stmt = stmt.limit(MAX_ROWS)

    return stmt.sql(dialect="clickhouse")