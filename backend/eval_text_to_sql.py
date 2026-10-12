import time
from datetime import date, datetime
from decimal import Decimal

from db import get_clickhouse_client
from text_to_sql import ask
EVAL_TODAY = date(2026, 10, 12)

CASES = [
    ("easy", "Total units sold per region",
     "SELECT region, sum(units_sold) FROM sales_analytics GROUP BY region"),
    ("easy", "What is the total number of units sold overall?",
     "SELECT sum(units_sold) FROM sales_analytics"),
    ("easy", "Which product sold the most units in 2025?",
     "SELECT product FROM sales_analytics WHERE toYear(sale_date) = 2025 "
     "GROUP BY product ORDER BY sum(units_sold) DESC LIMIT 1"),
    ("easy", "How many sales records are there for Europe?",
     "SELECT count() FROM sales_analytics WHERE region = 'Europe'"),
    ("easy", "Total units of Model 3 sold in China",
     "SELECT sum(units_sold) FROM sales_analytics WHERE product = 'Model 3' AND region = 'China'"),
    ("easy", "Monthly units sold for Model Y in 2026",
     "SELECT toStartOfMonth(sale_date), sum(units_sold) FROM sales_analytics "
     "WHERE product = 'Model Y' AND toYear(sale_date) = 2026 GROUP BY 1"),
    ("easy", "Average units per sales record for each product",
     "SELECT product, avg(units_sold) FROM sales_analytics GROUP BY product"),
    ("easy", "Which region sold the fewest units?",
     "SELECT region FROM sales_analytics GROUP BY region ORDER BY sum(units_sold) ASC LIMIT 1"),
    ("easy", "Total units sold per year",
     "SELECT toYear(sale_date), sum(units_sold) FROM sales_analytics GROUP BY 1"),
    ("easy", "Top 3 products by units sold in North America",
     "SELECT product FROM sales_analytics WHERE region = 'North America' "
     "GROUP BY product ORDER BY sum(units_sold) DESC LIMIT 3"),
    ("hard", "Total units sold in NA",
     "SELECT sum(units_sold) FROM sales_analytics WHERE region = 'North America'"),
    ("hard", "Units sold in APAC in 2025",
     "SELECT sum(units_sold) FROM sales_analytics WHERE region = 'Asia Pacific' AND toYear(sale_date) = 2025"),
    ("hard", "How many units were sold last quarter?",
     "SELECT sum(units_sold) FROM sales_analytics WHERE sale_date BETWEEN '2026-07-01' AND '2026-09-30'"),
    ("hard", "Units sold per region last month",
     "SELECT region, sum(units_sold) FROM sales_analytics "
     "WHERE sale_date >= '2026-09-01' AND sale_date < '2026-10-01' GROUP BY region"),
    ("hard", "Total units sold for premium models",
     "SELECT sum(units_sold) FROM sales_analytics WHERE product IN ('Model S', 'Model X')"),
    ("hard", "Units sold during quarter-end periods in 2025",
     "SELECT sum(units_sold) FROM sales_analytics WHERE toYear(sale_date) = 2025 "
     "AND dateDiff('day', sale_date, addMonths(toStartOfQuarter(sale_date), 3)) <= 14"),
]


def norm(value):
    if isinstance(value, (float, Decimal)):
        return round(float(value), 2)
    if isinstance(value, (date, datetime)):
        return value.isoformat()[:10]
    return value


def columns_of(rows):
    if not rows:
        return []
    return [sorted(norm(row[i]) for row in rows) for i in range(len(rows[0]))]


def matches(ref_rows, pred_rows):
    if len(ref_rows) != len(pred_rows):
        return False
    pred_cols = columns_of(pred_rows)
    return all(col in pred_cols for col in columns_of(ref_rows))


def main():
    client = get_clickhouse_client()
    results = []
    try:
        for category, question, ref_sql in CASES:
            ref_rows = client.query(ref_sql).result_rows
            start = time.perf_counter()
            try:
                sql, _, pred_rows = ask(question, today=EVAL_TODAY)
                ok = matches(ref_rows, pred_rows)
                note = "" if ok else f"wrong result | {sql}"
            except Exception as e:
                ok, note = False, f"error: {type(e).__name__}: {e}"
            elapsed = time.perf_counter() - start
            results.append((category, ok, elapsed))
            print(f"[{'PASS' if ok else 'FAIL'}] ({category}, {elapsed:.1f}s) {question}")
            if note:
                print("      ", note[:200])
    finally:
        client.close()

    print()
    for label, cat in [("Easy", "easy"), ("Hard", "hard"), ("Overall", None)]:
        subset = [r for r in results if cat is None or r[0] == cat]
        passed = sum(1 for r in subset if r[1])
        print(f"{label}: {passed}/{len(subset)} = {100 * passed / len(subset):.0f}%")
    print(f"Average latency: {sum(r[2] for r in results) / len(results):.1f}s per question")


if __name__ == "__main__":
    main()