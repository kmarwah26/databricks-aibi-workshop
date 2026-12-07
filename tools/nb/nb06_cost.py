NAME = '06_Cost_and_Query_Optimization'

CELLS = [
('md', r"""
# Module 5 · Cost and query optimization
**⏱ 25 minutes** &nbsp;|&nbsp; Find the biggest opportunities (7) · Query-level tuning (8) · Advanced performance choices (5) · Cost management (5)

**By the end of this module you can:**
1. Use query history and warehouse monitoring to find slow, frequent or costly workloads — including dashboard and Genie queries.
2. Read an execution plan / query profile and fix scans, joins, filters and data layout.
3. Decide when to use caching and materialization, and how to size, scale and separate warehouses.
4. Track cost trends, reason about latency vs. spend, and verify the effect of changes.

> System tables (`system.query`, `system.billing`, `system.compute`) need to be enabled and granted by an admin. If you don't have access, follow on the presenter's screen.
"""),
('run', r"""./00_Config"""),
('md', r"""
{{img:05_cost_funnel}}

---
## 1. Find the biggest opportunities (7 min)
**Prioritise by impact = frequency × duration × cost**, not by the single slowest query. A 4-second dashboard query that runs 20,000 times a week beats a 10-minute monthly report.
"""),
('py', r'''try_sql(r"""
-- Top workloads by total time over the last 7 days, grouped by what issued them
SELECT CASE
         WHEN query_source.dashboard_id    IS NOT NULL THEN 'AI/BI dashboard'
         WHEN query_source.genie_space_id  IS NOT NULL THEN 'Genie'
         WHEN query_source.job_info.job_id IS NOT NULL THEN 'Job'
         WHEN query_source.notebook_id     IS NOT NULL THEN 'Notebook'
         WHEN query_source.alert_id        IS NOT NULL THEN 'Alert'
         ELSE coalesce(client_application, 'Other')
       END                                                 AS source,
       COUNT(*)                                            AS queries,
       ROUND(SUM(total_duration_ms) / 3.6e6, 2)            AS total_hours,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1) AS p95_sec,
       ROUND(SUM(read_bytes) / POWER(1024, 4), 3)          AS tb_read,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS result_cache_hit_pct
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL 7 DAYS
GROUP BY ALL
ORDER BY total_hours DESC
""", note="needs SELECT on system tables")'''),
('py', r'''try_sql(r"""
-- Most expensive repeated statements (same text) - prime candidates for tuning, caching or materialization
SELECT left(regexp_replace(statement_text, '\\s+', ' '), 160) AS statement_preview,
       COUNT(*)                                              AS runs,
       COUNT(DISTINCT executed_by)                           AS users,
       ROUND(SUM(total_duration_ms) / 3.6e6, 2)              AS total_hours,
       ROUND(AVG(total_duration_ms) / 1000, 1)               AS avg_sec,
       ROUND(SUM(read_bytes) / POWER(1024, 3), 1)            AS gb_read,
       MAX(query_source.dashboard_id)                        AS example_dashboard_id
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL 7 DAYS
  AND execution_status = 'FINISHED'
GROUP BY 1
HAVING runs >= 5
ORDER BY total_hours DESC
LIMIT 25
""", note="needs SELECT on system tables")'''),
('py', r'''try_sql(r"""
-- Where does the time go? Queueing vs. compute startup vs. execution, per warehouse
SELECT compute.warehouse_id                                           AS warehouse_id,
       COUNT(*)                                                       AS queries,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1)           AS p95_total_sec,
       ROUND(SUM(waiting_at_capacity_duration_ms) / 3.6e6, 2)         AS hours_queued_at_capacity,
       ROUND(SUM(waiting_for_compute_duration_ms) / 3.6e6, 2)         AS hours_waiting_for_compute,
       ROUND(SUM(execution_duration_ms) / 3.6e6, 2)                   AS hours_executing,
       ROUND(SUM(spilled_local_bytes) / POWER(1024, 3), 1)            AS gb_spilled
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL 7 DAYS AND compute.warehouse_id IS NOT NULL
GROUP BY ALL
ORDER BY hours_queued_at_capacity DESC
""", note="needs SELECT on system tables")'''),
('md', r"""
**How to read it**
* **Queued at capacity** high → more *clusters* (scale out) or spread workloads across warehouses.
* **Waiting for compute** high → warehouse cold starts: use serverless, adjust auto-stop, or schedule a warm-up before peak.
* **Spill** high → queries too big for the size (scale up) *or* poorly written (fix the SQL first).
* Also check the **warehouse monitoring** page (running/queued queries & cluster count over time) and the **Query Profile** of the top offenders.
"""),
('py', r'''try_sql(r"""
-- Warehouse scaling activity: how often do warehouses scale out, and to how many clusters?
SELECT warehouse_id, event_type, COUNT(*) AS events, MAX(cluster_count) AS max_clusters_seen
FROM system.compute.warehouse_events
WHERE event_time >= current_date() - INTERVAL 7 DAYS
GROUP BY ALL
ORDER BY warehouse_id, events DESC
""", note="needs SELECT on system tables")'''),
('md', r"""
---
## 2. Query-level tuning (8 min) — **hands-on**

{{img:05_query_path}}

### Reading a plan / query profile — what to look for
| Signal (Query Profile) | Usually means | Typical fix |
|---|---|---|
| **Files/bytes read ≫ needed**, few files pruned | Filter can't use data skipping | Filter on raw columns (no functions), Liquid Clustering on filter columns |
| Large **shuffle** / **sort-merge join** on a small table | Join strategy / stats issue | `ANALYZE TABLE … COMPUTE STATISTICS`, keep dimension filters selective |
| **Spill** to disk | Memory pressure | Reduce rows/columns early, pre-aggregate, then scale up |
| One task much slower (**skew**) | Hot key | AQE handles most cases; salt or pre-aggregate the hot key |
| Most time in **result fetch** | Too many rows returned | Aggregate in SQL; paginate; don't return 1M rows to a dashboard |
| Many tiny files | Write pattern | Predictive optimization / `OPTIMIZE`, auto-compaction |

Let's create a **clustered copy** of `lineitem` and compare patterns. Open each cell's *See performance → Query profile* link to compare **files read / pruned** and **bytes read**.
"""),
('py', r'''
import time

spark.sql(f"""
CREATE OR REPLACE TABLE {FQ}.lineitem_clustered CLUSTER BY (ship_date)
AS SELECT * FROM {FQ}.lineitem
""")
spark.sql(f"OPTIMIZE {FQ}.lineitem_clustered")
spark.sql(f"ANALYZE TABLE {FQ}.lineitem_clustered COMPUTE STATISTICS FOR ALL COLUMNS")
print("✅ lineitem_clustered created (Liquid Clustering on ship_date), optimized and analyzed")


def timed(label, q, runs=2):
    best = None
    for _ in range(runs):
        t = time.time(); spark.sql(q).collect(); d = time.time() - t
        best = d if best is None else min(best, d)
    print(f"{label:55s} best of {runs}: {best:6.2f}s")
'''),
('py', r"""
# A) Function on the filter column vs. a range predicate (data skipping)
timed("A1 year()/month() on column      (no file skipping)",
      f"SELECT SUM(extended_price) FROM {FQ}.lineitem_clustered WHERE year(ship_date) = 2025 AND month(ship_date) = 6")
timed("A2 range predicate on raw column (file skipping)",
      f"SELECT SUM(extended_price) FROM {FQ}.lineitem_clustered WHERE ship_date >= '2025-06-01' AND ship_date < '2025-07-01'")

# B) Same range query on the unclustered table - layout matters
timed("B  range predicate, unclustered table",
      f"SELECT SUM(extended_price) FROM {FQ}.lineitem WHERE ship_date >= '2025-06-01' AND ship_date < '2025-07-01'")

# C) SELECT * vs. only the needed columns (columnar storage)
timed("C1 SELECT * (all columns)",
      f"SELECT * FROM {FQ}.lineitem_clustered WHERE ship_date >= '2025-06-01' AND ship_date < '2025-07-01'")
timed("C2 only needed columns",
      f"SELECT order_key, extended_price FROM {FQ}.lineitem_clustered WHERE ship_date >= '2025-06-01' AND ship_date < '2025-07-01'")

# D) Exact vs. approximate distinct counts (when +/-1-2% is acceptable)
timed("D1 COUNT(DISTINCT)", f"SELECT COUNT(DISTINCT part_key) FROM {FQ}.lineitem")
timed("D2 approx_count_distinct", f"SELECT approx_count_distinct(part_key) FROM {FQ}.lineitem")
"""),
('md', r"""
> Timings in a shared room are noisy and caches warm up — the **query profile** (files pruned, bytes read) is the reliable signal. Expect A2 to read far fewer files than A1 and B.

### Inspect a join plan
Look for **PhotonBroadcastHashJoin** (small side broadcast — good), **PushedFilters / data filters** on scans, and whether the date filter is applied *before* the join.
"""),
('sql', r"""
EXPLAIN FORMATTED
SELECT r.region_name, SUM(l.extended_price * (1 - l.discount)) AS net_revenue
FROM lineitem_clustered l
JOIN orders    o ON o.order_key = l.order_key
JOIN customers c ON c.customer_key = o.customer_key
JOIN nations   n ON n.nation_key = c.nation_key
JOIN regions   r ON r.region_key = n.region_key
WHERE l.ship_date >= '2026-01-01' AND r.region_name = 'Europe'
GROUP BY r.region_name
"""),
('md', r"""
### SQL changes that remove unnecessary work
* Filter **early and on raw columns**; avoid `CAST`/functions on the filtered side (`WHERE order_date >= '2025-01-01'`, not `WHERE year(order_date) >= 2025`).
* Select only the columns you need — especially for wide tables and dashboard datasets.
* Aggregate **before** joining large facts when possible; avoid `DISTINCT` to "fix" a fan-out — fix the join.
* Replace correlated subqueries and repeated CTE scans with a single pass (window functions, `FILTER (WHERE …)`).
* Use `LIMIT` / top-N in exploratory queries; let dashboards aggregate in SQL rather than returning raw rows.

### Data layout
* **Liquid Clustering** on the columns you filter/join by most (dates, region, customer). `CLUSTER BY AUTO` lets Databricks choose from the workload.
* **Predictive optimization** (on by default for many UC managed tables) runs `OPTIMIZE`, `VACUUM` and `ANALYZE` automatically.
"""),
('md', r"""
---
## 3. Advanced performance choices (5 min)

### Caching
| Cache | What it does | Notes |
|---|---|---|
| **Query result cache** | Identical query + unchanged data → result in milliseconds, no compute | Biggest win for dashboards & Genie; invalidated on table changes. Disable for benchmarks with `SET use_cached_result = false` (SQL warehouse) |
| **Disk (local SSD) cache** | Recently read data files kept on warehouse nodes | Warm after first runs; lost when the warehouse stops |
| **Dashboard schedules** | Scheduled refresh pre-runs dataset queries | Warm caches before peak usage |

### Materialization — pay once, read many times
* **Materialized views** for heavy, frequently repeated aggregations (incremental refresh where possible).
* **Metric view materialization** (module 1) — queries on the metric view are rewritten automatically to the pre-aggregations.
* Gold tables at the right grain for dashboards. Rule: materialize when *(query cost × frequency)* ≫ *refresh cost*, and freshness requirements allow it.
"""),
('py', r'''
CREATE_MV_DEMO = RUN_OPTIONAL_DEMOS   # creating a materialized view starts a serverless pipeline

if CREATE_MV_DEMO:
    spark.sql(f"""
    CREATE OR REPLACE MATERIALIZED VIEW {FQ}.daily_region_sales
    SCHEDULE EVERY 1 DAY
    AS SELECT o.order_date, r.region_name, c.market_segment,
              COUNT(*) AS orders, SUM(o.total_price) AS revenue
       FROM {FQ}.orders o
       JOIN {FQ}.customers c USING (customer_key)
       JOIN {FQ}.nations n USING (nation_key)
       JOIN {FQ}.regions r USING (region_key)
       GROUP BY ALL""")
    print("✅ daily_region_sales created")
else:
    print("Skipped. Set CREATE_MV_DEMO = True to create a daily aggregate materialized view.")
'''),
('md', r"""
### Warehouse sizing, scaling, concurrency and queuing
{{img:05_warehouse_sizing}}

| Symptom | Lever |
|---|---|
| Individual heavy queries slow, spilling | **Scale up** (bigger T-shirt size) — after fixing SQL/layout |
| Many users at peak, queries **queued** | **Scale out** — raise *max clusters*; keep *min* low for cost |
| Slow first query of the day | Serverless (fast start), dashboard schedule to warm up, review auto-stop |
| ETL and BI fighting for the same warehouse | **Separate warehouses** per workload; tag each for chargeback |
| Costly idle time | Short auto-stop (serverless: a few minutes), turn off unused warehouses |

Serverless SQL warehouses add **Intelligent Workload Management** (predictive scaling and admission) — the most effective default for BI, Genie and app traffic.
"""),
('py', r'''try_sql(r"""
-- Current warehouse configuration (latest record per warehouse)
SELECT warehouse_name, warehouse_type, warehouse_size, min_clusters, max_clusters, auto_stop_minutes
FROM system.compute.warehouses
WHERE delete_time IS NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY warehouse_id ORDER BY change_time DESC) = 1
ORDER BY warehouse_name
""", note="needs SELECT on system tables")'''),
('md', r"""
---
## 4. Cost management (5 min)

{{img:05_latency_cost}}

The goal is not the lowest cost but **the lowest cost that meets the latency SLA**. Each step up in size or clusters buys less latency than the previous one — find the knee of the curve for each workload.
"""),
('py', r'''try_sql(r"""
-- Daily SQL warehouse spend (list price) per warehouse, last 30 days
SELECT u.usage_date,
       u.usage_metadata.warehouse_id                         AS warehouse_id,
       ROUND(SUM(u.usage_quantity), 1)                       AS dbus,
       ROUND(SUM(u.usage_quantity * p.pricing.default), 2)   AS list_cost_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.billing_origin_product = 'SQL'
  AND u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL
ORDER BY u.usage_date DESC, list_cost_usd DESC
""", note="needs SELECT on system tables")'''),
('py', r'''try_sql(r"""
-- Approximate cost attribution: share of warehouse task time by workload source (last 30 days)
WITH t AS (
  SELECT compute.warehouse_id AS warehouse_id,
         CASE WHEN query_source.dashboard_id IS NOT NULL THEN 'Dashboards'
              WHEN query_source.genie_space_id IS NOT NULL THEN 'Genie'
              WHEN query_source.job_info.job_id IS NOT NULL THEN 'Jobs'
              ELSE 'Ad hoc / other' END AS source,
         SUM(total_task_duration_ms) AS task_ms
  FROM system.query.history
  WHERE start_time >= current_date() - INTERVAL 30 DAYS AND compute.warehouse_id IS NOT NULL
  GROUP BY ALL)
SELECT warehouse_id, source,
       ROUND(task_ms / SUM(task_ms) OVER (PARTITION BY warehouse_id) * 100, 1) AS pct_of_warehouse_work
FROM t
ORDER BY warehouse_id, pct_of_warehouse_work DESC
""", note="needs SELECT on system tables")'''),
('md', r"""
### Verify after every change — before/after on the same workload
Use the statement pattern or dashboard ID of the workload you tuned, and compare a window before and after the change date.
"""),
('py', r'''
CHANGE_DATE = "2026-12-01"                       # edit: the day you deployed the change
STATEMENT_LIKE = f"%{SCHEMA}%orders_metrics%"       # edit: pattern identifying the tuned workload

try_sql("""
SELECT CASE WHEN start_time < :change_date THEN '1 before' ELSE '2 after' END AS period,
       COUNT(*)                                             AS runs,
       ROUND(PERCENTILE(total_duration_ms, 0.5)  / 1000, 2) AS p50_sec,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 2) AS p95_sec,
       ROUND(AVG(read_bytes) / POWER(1024, 2), 1)           AS avg_mb_read,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS cache_hit_pct,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 2)         AS task_hours
FROM system.query.history
WHERE statement_text LIKE :pattern
  AND start_time >= date_sub(to_date(:change_date), 14)
  AND start_time <  date_add(to_date(:change_date), 14)
GROUP BY ALL ORDER BY period
""", note="needs SELECT on system.query.history", change_date=CHANGE_DATE, pattern=STATEMENT_LIKE)
'''),
('md', r"""
### Cost governance checklist
- [ ] Every warehouse, app and job **tagged** (team, cost center, environment) → chargeback from `system.billing.usage`
- [ ] **Budgets** with alerts per team / workspace; serverless **budget policies** for attribution
- [ ] Monthly review: top 25 statements, queueing, idle warehouses, unused dashboards & apps
- [ ] SQL **alerts** on spikes (e.g. daily DBUs > 1.5× the 30-day average)
- [ ] After each change: p50/p95, queue time, bytes read, cache hit %, DBUs/day (see diagram above)

---
## ✅ Check your understanding
1. A dashboard query runs 15,000 times a week at 3 s. What three things would you check first?
2. Queue time is high but individual queries are fast. Scale up or scale out?
3. Why is `WHERE year(ship_date) = 2025` slower than a range predicate on a clustered table?

## 📚 References
* [Query history system table](https://docs.databricks.com/aws/en/admin/system-tables/query-history) · [Billing system tables](https://docs.databricks.com/aws/en/admin/system-tables/billing) · [Warehouse events](https://docs.databricks.com/aws/en/admin/system-tables/warehouse-events)
* [Query profile](https://docs.databricks.com/aws/en/sql/user/queries/query-profile) · [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering) · [SQL warehouse sizing & scaling](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-behavior)

---
# 🎯 Wrap-up & next steps (5 min)
| Module | One thing to do next week |
|---|---|
| Metric Views | Pick 3–5 contested KPIs, model them in one metric view, reconcile, certify |
| AI/BI Dashboards | Rebuild one high-traffic report on that metric view; publish with the right data permissions |
| Genie | Launch one domain Genie Agent to 5 pilot users with 20 benchmarks; review feedback weekly |
| Databricks Apps | Validate one app opportunity from the canvas with a template app and 3–5 users |
| Cost & performance | Stand up the "top 25 statements" and daily cost queries as a monitoring dashboard |

**Thank you!** Remember to clean up your schema, Genie Agents and draft Pages (see the end of `01_Setup_and_Agenda`). Deep dive: **`guides/G11_Cost_Query_Library`**.
"""),
]
