import re
import sys

from db import get_clickhouse_client
from llm_client import generate
from sql_guard import validate_sql

SCHEMA = """Table: sales_analytics
Columns:
- id UInt64
- sale_date Date
- region String
- product String
- units_sold UInt32"""

SYSTEM_PROMPT = (
    "You translate a question into one ClickHouse SQL query.\n"
    "Return only the SQL. No explanation, no markdown.\n"
    "Use only this table:\n" + SCHEMA
)

QUERY_SETTINGS = {
    "max_execution_time": 10,
    "max_result_rows": 1000,
    "result_overflow_mode": "throw",
}


def clean_sql(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip().rstrip(";").strip()


def ask(question: str):
    sql = validate_sql(clean_sql(generate(SYSTEM_PROMPT, question)))
    client = get_clickhouse_client()
    try:
        result = client.query(sql, settings=QUERY_SETTINGS)
        return sql, result.column_names, result.result_rows
    finally:
        client.close()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:])
    sql, columns, rows = ask(question)
    print("SQL:", sql)
    print("Columns:", columns)
    for row in rows[:20]:
        print(row)