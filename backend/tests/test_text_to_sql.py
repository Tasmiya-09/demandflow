from datetime import date

from eval_text_to_sql import matches
from text_to_sql import calendar_context, clean_sql


def test_clean_sql_strips_fences_and_semicolon():
    assert clean_sql("```sql\nSELECT 1;\n```") == "SELECT 1"


def test_calendar_mid_year():
    ctx = calendar_context(date(2026, 10, 12))
    assert "sale_date >= '2026-09-01' AND sale_date < '2026-10-01'" in ctx
    assert "sale_date >= '2026-07-01' AND sale_date < '2026-10-01'" in ctx


def test_calendar_crosses_year_boundary():
    ctx = calendar_context(date(2026, 1, 15))
    assert "sale_date >= '2025-12-01' AND sale_date < '2026-01-01'" in ctx
    assert "sale_date >= '2025-10-01' AND sale_date < '2026-01-01'" in ctx


def test_matches_allows_extra_columns():
    assert matches([("Model Y",)], [("Model Y", 2290207)])


def test_matches_rejects_different_row_count():
    assert not matches([("A",), ("B",)], [("A",)])


def test_matches_rounds_floats():
    assert matches([(77.004,)], [(77.0,)])