NAME = "guides/G11_Cost_Query_Library"

CELLS = [
("md", """
# Guide G11 · Cost & query optimization — query library and tuning reference
A library of ready-to-run monitoring queries over system tables, plus a tuning checklist. Companion to module `06_Cost_and_Query_Optimization`.

> All system-table queries run through `try_sql(...)`: if you lack access they print a note instead of failing. Ask an admin for `SELECT` on `system.query`, `system.billing`, `system.compute`.

Change the lookback window and filters in the next cell and re-run any query.
"""),
("run", "../00_Config"),
("py", r'''
DAYS = 14                 # lookback window for the library
TOP = 25                  # rows per "top N" query
WAREHOUSE_FILTER = ""     # e.g. "AND compute.warehouse_id = 'abc123'"  (leave empty for all)
print(f"lookback={DAYS} days, top={TOP}, filter='{WAREHOUSE_FILTER}'")
'''),
("md", """
{{img:05_cost_funnel}}

---
## A. Find — query history
### Q1 · Workload mix by source
"""),
("py", r'''
try_sql(f"""
SELECT CASE WHEN query_source.dashboard_id IS NOT NULL THEN 'Dashboard'
            WHEN query_source.genie_space_id IS NOT NULL THEN 'Genie'
            WHEN query_source.job_info.job_id IS NOT NULL THEN 'Job'
            WHEN query_source.notebook_id IS NOT NULL THEN 'Notebook'
            WHEN query_source.alert_id IS NOT NULL THEN 'Alert'
            ELSE coalesce(client_application, 'Other') END AS source,
       COUNT(*) AS queries, COUNT(DISTINCT executed_by) AS users,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 2) AS task_hours,
       ROUND(PERCENTILE(total_duration_ms, 0.5) / 1000, 2) AS p50_sec,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 2) AS p95_sec
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS {WAREHOUSE_FILTER}
GROUP BY ALL ORDER BY task_hours DESC
""", "system.query.history")
'''),
("md", "### Q2 · Top repeated statements by total compute (tuning / caching / materialization candidates)"),
("py", r'''
try_sql(f"""
SELECT sha2(statement_text, 256) AS statement_hash,
       left(trim(any_value(statement_text)), 160) AS statement_preview,
       COUNT(*) AS runs, COUNT(DISTINCT executed_by) AS users,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 2) AS task_hours,
       ROUND(AVG(total_duration_ms) / 1000, 2) AS avg_sec,
       ROUND(SUM(read_bytes) / POWER(1024, 3), 1) AS gb_read,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS cache_hit_pct
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND execution_status = 'FINISHED' {WAREHOUSE_FILTER}
GROUP BY 1
HAVING runs >= 3
ORDER BY task_hours DESC LIMIT {TOP}
""", "system.query.history")
'''),
("md", "### Q3 · Slowest individual queries (p99 outliers)"),
("py", r'''
try_sql(f"""
SELECT statement_id, executed_by, compute.warehouse_id AS warehouse_id, start_time,
       ROUND(total_duration_ms / 1000, 1) AS total_sec, ROUND(execution_duration_ms / 1000, 1) AS exec_sec,
       ROUND(compilation_duration_ms / 1000, 1) AS compile_sec,
       ROUND(waiting_at_capacity_duration_ms / 1000, 1) AS queued_sec,
       ROUND(result_fetch_duration_ms / 1000, 1) AS fetch_sec,
       ROUND(read_bytes / POWER(1024, 3), 2) AS gb_read, produced_rows,
       left(trim(statement_text), 120) AS preview
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND execution_status = 'FINISHED' {WAREHOUSE_FILTER}
ORDER BY total_duration_ms DESC LIMIT {TOP}
""", "system.query.history")
'''),
("md", "### Q4 · Queueing, cold starts and spill per warehouse"),
("py", r'''
try_sql(f"""
SELECT compute.warehouse_id AS warehouse_id, COUNT(*) AS queries,
       ROUND(SUM(waiting_at_capacity_duration_ms) / 3.6e6, 2) AS hours_queued,
       ROUND(SUM(waiting_for_compute_duration_ms) / 3.6e6, 2) AS hours_cold_start,
       ROUND(SUM(execution_duration_ms) / 3.6e6, 2) AS hours_executing,
       SUM(CASE WHEN waiting_at_capacity_duration_ms > 5000 THEN 1 ELSE 0 END) AS queries_queued_over_5s,
       ROUND(SUM(spilled_local_bytes) / POWER(1024, 3), 1) AS gb_spilled
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND compute.warehouse_id IS NOT NULL {WAREHOUSE_FILTER}
GROUP BY ALL ORDER BY hours_queued DESC
""", "system.query.history")
'''),
("md", "### Q5 · Queueing by hour of day (when do you need more clusters?)"),
("py", r'''
try_sql(f"""
SELECT compute.warehouse_id AS warehouse_id, hour(start_time) AS hour_utc, COUNT(*) AS queries,
       ROUND(AVG(waiting_at_capacity_duration_ms) / 1000, 2) AS avg_queue_sec,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1) AS p95_sec
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND compute.warehouse_id IS NOT NULL {WAREHOUSE_FILTER}
GROUP BY ALL ORDER BY warehouse_id, hour_utc
""", "system.query.history")
'''),
("md", "### Q6 · Data skipping effectiveness (files pruned vs read) for the heaviest scans"),
("py", r'''
try_sql(f"""
SELECT left(trim(statement_text), 120) AS preview, COUNT(*) AS runs,
       ROUND(AVG(read_bytes) / POWER(1024, 3), 2) AS avg_gb_read,
       ROUND(AVG(read_files), 0) AS avg_files_read, ROUND(AVG(pruned_files), 0) AS avg_files_pruned,
       ROUND(AVG(pruned_files / NULLIF(pruned_files + read_files, 0)) * 100, 1) AS pruning_pct,
       ROUND(AVG(read_rows), 0) AS avg_rows_read, ROUND(AVG(produced_rows), 0) AS avg_rows_out
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND execution_status = 'FINISHED' AND read_bytes > 0 {WAREHOUSE_FILTER}
GROUP BY 1 ORDER BY avg_gb_read DESC LIMIT {TOP}
""", "system.query.history")
'''),
("md", "### Q7 · Dashboards and Genie Agents ranked by compute (approximate cost driver)"),
("py", r'''
try_sql(f"""
SELECT coalesce(query_source.dashboard_id, query_source.genie_space_id) AS asset_id,
       CASE WHEN query_source.dashboard_id IS NOT NULL THEN 'Dashboard' ELSE 'Genie' END AS asset_type,
       COUNT(*) AS queries, COUNT(DISTINCT executed_by) AS users,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 2) AS task_hours,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS cache_hit_pct,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1) AS p95_sec
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS
  AND (query_source.dashboard_id IS NOT NULL OR query_source.genie_space_id IS NOT NULL) {WAREHOUSE_FILTER}
GROUP BY ALL ORDER BY task_hours DESC LIMIT {TOP}
""", "system.query.history")
'''),
("md", "### Q8 · Heaviest users / service principals"),
("py", r'''
try_sql(f"""
SELECT executed_by, COUNT(*) AS queries, ROUND(SUM(total_task_duration_ms) / 3.6e6, 2) AS task_hours,
       ROUND(SUM(read_bytes) / POWER(1024, 4), 3) AS tb_read,
       SUM(CASE WHEN execution_status = 'FAILED' THEN 1 ELSE 0 END) AS failed
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS {WAREHOUSE_FILTER}
GROUP BY ALL ORDER BY task_hours DESC LIMIT {TOP}
""", "system.query.history")
'''),
("md", """
---
## B. Warehouses & billing
### Q9 · Current warehouse configuration
"""),
("py", r'''
try_sql("""
SELECT warehouse_id, warehouse_name, warehouse_type, warehouse_size, min_clusters, max_clusters, auto_stop_minutes
FROM system.compute.warehouses
WHERE delete_time IS NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY warehouse_id ORDER BY change_time DESC) = 1
ORDER BY warehouse_name
""", "system.compute.warehouses")
'''),
("md", "### Q10 · Scaling events (how often does each warehouse scale, max clusters reached)"),
("py", r'''
try_sql(f"""
SELECT warehouse_id, event_type, COUNT(*) AS events, MAX(cluster_count) AS max_clusters_seen,
       MIN(event_time) AS first_event, MAX(event_time) AS last_event
FROM system.compute.warehouse_events
WHERE event_time >= current_date() - INTERVAL {DAYS} DAYS
GROUP BY ALL ORDER BY warehouse_id, events DESC
""", "system.compute.warehouse_events")
'''),
("md", "### Q11 · Daily SQL spend per warehouse (list price)"),
("py", r'''
try_sql(f"""
SELECT u.usage_date, u.usage_metadata.warehouse_id AS warehouse_id, u.sku_name,
       ROUND(SUM(u.usage_quantity), 2) AS dbus,
       ROUND(SUM(u.usage_quantity * p.pricing.default), 2) AS list_cost_usd
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.billing_origin_product = 'SQL' AND u.usage_date >= current_date() - INTERVAL {DAYS} DAYS
GROUP BY ALL ORDER BY u.usage_date DESC, list_cost_usd DESC
""", "system.billing")
'''),
("md", "### Q12 · Idle spend: warehouse-days with DBUs but (almost) no queries"),
("py", r'''
try_sql(f"""
WITH spend AS (
  SELECT usage_date AS day, usage_metadata.warehouse_id AS warehouse_id, SUM(usage_quantity) AS dbus
  FROM system.billing.usage
  WHERE billing_origin_product = 'SQL' AND usage_date >= current_date() - INTERVAL {DAYS} DAYS
  GROUP BY ALL),
q AS (
  SELECT date(start_time) AS day, compute.warehouse_id AS warehouse_id, COUNT(*) AS queries
  FROM system.query.history
  WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND compute.warehouse_id IS NOT NULL
  GROUP BY ALL)
SELECT s.day, s.warehouse_id, ROUND(s.dbus, 2) AS dbus, coalesce(q.queries, 0) AS queries,
       ROUND(s.dbus / GREATEST(coalesce(q.queries, 0), 1), 3) AS dbus_per_query
FROM spend s LEFT JOIN q USING (day, warehouse_id)
WHERE coalesce(q.queries, 0) < 20
ORDER BY s.dbus DESC LIMIT {TOP}
""", "system.billing + system.query.history")
'''),
("md", "### Q13 · Week-over-week spend change by product (anomaly spotting)"),
("py", r'''
try_sql("""
WITH w AS (
  SELECT billing_origin_product AS product, date_trunc('WEEK', usage_date) AS week, SUM(usage_quantity) AS dbus
  FROM system.billing.usage
  WHERE usage_date >= current_date() - INTERVAL 70 DAYS
  GROUP BY ALL)
SELECT product, week, ROUND(dbus, 1) AS dbus,
       ROUND((dbus - LAG(dbus) OVER (PARTITION BY product ORDER BY week))
             / NULLIF(LAG(dbus) OVER (PARTITION BY product ORDER BY week), 0) * 100, 1) AS wow_change_pct
FROM w ORDER BY product, week DESC
""", "system.billing.usage")
'''),
("md", "### Q14 · Approximate cost per workload source (warehouse $ split by share of task time)"),
("py", r'''
try_sql(f"""
WITH cost AS (
  SELECT u.usage_metadata.warehouse_id AS warehouse_id, SUM(u.usage_quantity * p.pricing.default) AS usd
  FROM system.billing.usage u
  JOIN system.billing.list_prices p
    ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
   AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
  WHERE u.billing_origin_product = 'SQL' AND u.usage_date >= current_date() - INTERVAL {DAYS} DAYS
  GROUP BY ALL),
work AS (
  SELECT compute.warehouse_id AS warehouse_id,
         CASE WHEN query_source.dashboard_id IS NOT NULL THEN 'Dashboards'
              WHEN query_source.genie_space_id IS NOT NULL THEN 'Genie'
              WHEN query_source.job_info.job_id IS NOT NULL THEN 'Jobs'
              ELSE 'Ad hoc / other' END AS source,
         SUM(total_task_duration_ms) AS task_ms
  FROM system.query.history
  WHERE start_time >= current_date() - INTERVAL {DAYS} DAYS AND compute.warehouse_id IS NOT NULL
  GROUP BY ALL)
SELECT w.warehouse_id, w.source,
       ROUND(w.task_ms / SUM(w.task_ms) OVER (PARTITION BY w.warehouse_id) * 100, 1) AS pct_of_work,
       ROUND(c.usd * w.task_ms / SUM(w.task_ms) OVER (PARTITION BY w.warehouse_id), 2) AS approx_usd
FROM work w JOIN cost c USING (warehouse_id)
ORDER BY approx_usd DESC
""", "system.billing + system.query.history")
'''),
("md", "### Q15 · Before / after a change (same statement pattern, 14 days each side)"),
("py", r'''
CHANGE_DATE = "2026-12-01"          # date you deployed the fix
PATTERN = "%orders_metrics%"        # LIKE pattern identifying the workload
try_sql("""
SELECT CASE WHEN start_time < :change_date THEN '1 before' ELSE '2 after' END AS period,
       COUNT(*) AS runs,
       ROUND(PERCENTILE(total_duration_ms, 0.5) / 1000, 2) AS p50_sec,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 2) AS p95_sec,
       ROUND(AVG(read_bytes) / POWER(1024, 2), 1) AS avg_mb_read,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS cache_hit_pct,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 3) AS task_hours
FROM system.query.history
WHERE statement_text LIKE :pattern
  AND start_time >= date_sub(to_date(:change_date), 14) AND start_time < date_add(to_date(:change_date), 14)
GROUP BY ALL ORDER BY period
""", "system.query.history", change_date=CHANGE_DATE, pattern=PATTERN)
'''),
("md", """
---
## C. Tuning reference

{{img:05_query_path}}

### Reading the Query Profile
| Look at | Healthy | Red flag → action |
|---|---|---|
| **Scan: files read vs. pruned** | Most files pruned for selective filters | Few pruned → filter on raw columns, Liquid Clustering on filter keys |
| **Bytes read** | Close to what the query needs | ≫ needed → select fewer columns, pre-aggregate |
| **Join type** | Broadcast for small dims | Sort-merge on small tables → `ANALYZE TABLE`, check filters |
| **Shuffle / spill** | Little or none | Spill → reduce rows early, then scale up |
| **Task time skew** | Tasks similar | One long task → hot key: pre-aggregate / salt |
| **Time breakdown** | Mostly execution | Queued → scale out · Compilation high → simplify SQL / many tiny files · Fetch high → return fewer rows |

### Tuning checklist
- [ ] Filter on **raw** date/key columns (`order_date >= '2025-01-01'`, not `year(order_date) = 2025`)
- [ ] Select only needed columns; no `SELECT *` in dashboards
- [ ] Aggregate before joining large facts; fix fan-out instead of `DISTINCT`
- [ ] `approx_count_distinct` where ±1–2 % is acceptable
- [ ] Window functions / `FILTER (WHERE …)` instead of repeated subqueries
- [ ] Return aggregates, not millions of rows
- [ ] Liquid Clustering on frequent filter/join columns (or `CLUSTER BY AUTO`)
- [ ] Predictive optimization on (runs `OPTIMIZE`, `VACUUM`, `ANALYZE`)
- [ ] Repeated heavy aggregations → materialized view or metric view materialization
- [ ] Benchmark with `SET use_cached_result = false` on a SQL warehouse

### Warehouse sizing decision table

{{img:05_warehouse_sizing}}

| Signal | Action |
|---|---|
| Heavy single queries, spill | Fix SQL/layout → then **bigger size** |
| Queue time at peak | **More max clusters** |
| Slow first query of the day | Serverless, schedule a warm-up, review auto-stop |
| BI and ETL interfere | **Separate warehouses** by workload |
| DBUs with few queries (Q12) | Shorter auto-stop, consolidate or delete warehouses |
"""),
("md", """
---
## D. Runnable tuning demo on the workshop data
Compare plans for a function predicate vs. a range predicate, and inspect a multi-join plan (look for broadcast joins and pushed filters).
"""),
("py", r'''
print("---- function on column (no data skipping) ----")
display(spark.sql(f"EXPLAIN FORMATTED SELECT SUM(extended_price) FROM {FQ}.lineitem WHERE year(ship_date) = 2025"))
print("---- range predicate (data skipping possible) ----")
display(spark.sql(f"EXPLAIN FORMATTED SELECT SUM(extended_price) FROM {FQ}.lineitem WHERE ship_date >= '2025-01-01' AND ship_date < '2026-01-01'"))
'''),
("py", r'''
display(spark.sql(f"""
EXPLAIN FORMATTED
SELECT r.region_name, SUM(l.extended_price * (1 - l.discount)) AS net_revenue
FROM {FQ}.lineitem l
JOIN {FQ}.orders o ON o.order_key = l.order_key
JOIN {FQ}.customers c ON c.customer_key = o.customer_key
JOIN {FQ}.nations n ON n.nation_key = c.nation_key
JOIN {FQ}.regions r ON r.region_key = n.region_key
WHERE l.ship_date >= '2026-01-01' AND r.region_name = 'Europe'
GROUP BY r.region_name
"""))
'''),
("md", """
### Layout notes
* **Liquid Clustering:** `ALTER TABLE t CLUSTER BY (col1, col2)` then `OPTIMIZE t`; pick columns used in filters/joins (max a few). `CLUSTER BY AUTO` lets Databricks choose from observed queries.
* **Statistics:** `ANALYZE TABLE t COMPUTE STATISTICS FOR ALL COLUMNS` improves join planning; predictive optimization keeps them fresh.
* **Predictive optimization:** enabled at account/catalog/schema level for UC managed tables — removes manual `OPTIMIZE`/`VACUUM` scheduling.

## 📚 References
* [Query history](https://docs.databricks.com/aws/en/admin/system-tables/query-history) · [Billing](https://docs.databricks.com/aws/en/admin/system-tables/billing) · [Warehouse events](https://docs.databricks.com/aws/en/admin/system-tables/warehouse-events) · [Query profile](https://docs.databricks.com/aws/en/sql/user/queries/query-profile) · [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering)
"""),
]
