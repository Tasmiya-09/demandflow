import re
import sys
from datetime import date, timedelta

from db import get_clickhouse_client
from llm_client import generate
from rag import retrieve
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
    "Rules:\n"
    "- Only add a date filter if the question mentions a time period.\n"
    "- For last month, last quarter or this year, copy the exact range from the Calendar section. "
    "Never use today() or now().\n"
    "- Use a business definition only if it applies to the question.\n"
    "- Use exact column values.\n"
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


def calendar_context(today: date) -> str:
    this_month = today.replace(day=1)
    last_month = (this_month - timedelta(days=1)).replace(day=1)
    this_quarter = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
    prev_quarter_end = this_quarter - timedelta(days=1)
    last_quarter = date(prev_quarter_end.year, 3 * ((prev_quarter_end.month - 1) // 3) + 1, 1)
    return (
        "Calendar:\n"
        f"- Last month: sale_date >= '{last_month}' AND sale_date < '{this_month}'\n"
        f"- Last quarter: sale_date >= '{last_quarter}' AND sale_date < '{this_quarter}'\n"
        f"- This year: sale_date >= '{date(today.year, 1, 1)}' AND sale_date < '{date(today.year + 1, 1, 1)}'"
    )


def build_prompt(question: str, today: date) -> str:
    definitions = "\n\n".join(retrieve(question))
    return (
        f"{calendar_context(today)}\n\n"
        f"Business definitions:\n{definitions}\n\n"
        f"Question: {question}"
    )


def ask(question: str, today: date | None = None):
    today = today or date.today()
    sql = validate_sql(clean_sql(generate(SYSTEM_PROMPT, build_prompt(question, today))))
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