# Query Performance Investigation

## Context

`sales` holds 500,000+ rows of demand data. A common planner question —
regional/product averages over a date range — was profiled to establish a
real performance baseline, rather than assume indexes help by default.

## The query

```sql
SELECT region, product, AVG(units_sold), COUNT(*)
FROM sales
WHERE sale_date BETWEEN '2024-01-01' AND '2025-12-31'
GROUP BY region, product
ORDER BY AVG(units_sold) DESC;
```

## Step 1 — Baseline (no index)

`EXPLAIN ANALYZE` showed a parallel sequential scan across all 500,000 rows,
followed by partial aggregation per worker, a merge, and a final sort.

- **Execution time: ~92.5 ms**
- Scan itself: ~22 ms
- Remaining ~70 ms: parallel aggregation + merge + sort overhead

**Diagnosis:** the bottleneck was not row lookup — it was the cost of
aggregating and merging results across workers. An index on `sale_date`
alone would not address this, since it only speeds up *finding* rows, not
the aggregation work that follows.

## Step 2 — Covering index

Built an index containing every column the query actually touches —
`sale_date` (filter), `region`/`product` (group by), `units_sold`
(aggregated) — so Postgres could answer the query from the index alone,
without reading the underlying table rows (an "Index Only Scan").

```sql
CREATE INDEX idx_sales_covering ON sales (sale_date, region, product, units_sold);
```

## Step 3 — The measurement trap

First run after creating the index: **124.9 ms** — slower than baseline.

Reading the plan's buffer stats explained why: `Buffers: ... read=121`
showed the new index had to be read from disk, since it had never been
cached in memory. This is a cold-cache cost, not the index's real
steady-state performance, and reporting it as "the result" would have been
a misleading conclusion.

Re-running the identical query immediately after: **65.8 ms**, with
`Buffers: shared hit=133` and no `read` at all — every page now served
from memory. The plan confirmed `Heap Fetches: 0`, meaning the table itself
was never touched.

## Result

| Version | Execution time | Plan |
|---|---|---|
| No index (baseline) | ~92.5 ms | Parallel Seq Scan |
| Covering index, cold cache | ~124.9 ms (misleading) | Parallel Index Only Scan, disk reads |
| Covering index, warm cache | **~65.8 ms** | Parallel Index Only Scan, fully cached |

**~29% improvement**, achieved by eliminating table access entirely rather
than by speeding up row lookup — and only visible once the cold-cache
measurement was identified and re-tested correctly.

## Takeaway

The first "fix" looked like a regression. The actual lesson was about
*how* to measure, not just what to measure: a single `EXPLAIN ANALYZE` run
after a schema change reflects cache state as much as query plan quality,
and the buffer statistics (`hit` vs `read`) are what separate a real result
from a misleading one.
