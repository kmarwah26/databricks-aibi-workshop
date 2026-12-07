NAME = "guides/G08_Dashboards_Design_Guide"

CELLS = [
("md", """
# Guide G08 · AI/BI Dashboards — design system & recipes
A practical reference to keep open while building dashboards for Distribuidora Brasil. Companion to module `03_AIBI_Dashboards`.

| Section | What you get |
|---|---|
| 1. Design system | Layout grid, KPI patterns, chart chooser, colour & format rules |
| 2. Dataset strategy | Metric view vs. view vs. custom SQL — and how to decide |
| 3. Interactivity recipes | Filters, parameters, cross-filtering, drill-through, calculated fields (runnable SQL) |
| 4. Performance | Fewer, smaller, cached datasets |
| 5. Publishing & sharing | Data permissions, audiences, schedules, subscriptions, embedding, Databricks One |
| 6. Dashboards as code | API / Git / bundles (flag-guarded example) |
| 7. Review checklist | Before you publish |
"""),
("run", "../00_Config"),
("md", """
---
## 1. Design system

{{img:02_dashboard_design}}

### Layout grid (top → bottom = summary → detail)
| Band | Content | Typical widgets |
|---|---|---|
| **Header** | Title, one-line purpose, owner, data freshness, global filters | Text, filter widgets |
| **KPI row** | 3–5 headline numbers with comparison (vs. prior period / target) | Counters |
| **Trend band** | How the KPIs moved over time | Line / area |
| **Breakdown band** | Which region, supplier, brand or channel drives the change | Sorted bar, heatmap |
| **Detail band** | Records to act on | Table with conditional formatting |
| **Footer** | Definitions, links to metric views / Pages, feedback link | Text |

Rules of thumb: one page = one audience question set · most important KPI top-left · ≤ 8–10 visuals per page · move "nice to have" analysis to a second page.

### KPI patterns
| Pattern | When | Implementation tip |
|---|---|---|
| Value + period comparison | "Are we growing?" | Counter with comparison to the prior period (MoM/YoY from `sales_trends`) |
| Value vs. target | "Are we on plan?" | `plan_vs_actual_metrics.attainment` as a percentage counter |
| Value + sparkline | Trend at a glance | Counter next to a small line chart of the same measure |
| Ratio KPI | Gross margin %, AOV, OTIF | Always from a **measure** (`gross_margin_pct`, `otif_rate`), never average a ratio column |
| Health KPI | Late deliveries, fill rate, return rate | Use conditional colour only when a threshold is defined and agreed (e.g. OTIF < 85 % red) |

### Chart chooser
| Question | Best chart | Avoid |
|---|---|---|
| How much right now? | Counter | Gauge, 3-D |
| Trend over time | Line (time on x) | 36 vertical bars |
| Ranking | Sorted horizontal bar | Pie > 5 slices |
| Composition over time | Stacked area / 100 % stacked bar | Many stacked series |
| Relationship of two measures | Scatter | Dual axes with different units |
| Distribution | Histogram / box plot | Average only |
| Two-dimensional pattern | Heatmap (e.g. DC × month OTIF, category × month seasonality) | Huge pivot as first view |
| Geography | Map by state (UF) only if location matters | Maps just because data has a state |
| Look-up | Table / pivot | Charts with every label |

### Colour & format rules
* **One accent colour** for the focus series, muted greys for context. Same category = same colour across charts (e.g. *AB InBev* is always the same colour).
* **Red/green only for good/bad**, and pair with an icon/label for colour-blind users.
* Formats come from the **metric view** (`format:` currency/percentage/compact) — don't re-format per widget.
* Bars start at zero; sort by value; label directly; remove gridlines and legends you don't need.
* Use full words in titles: "Net revenue by region, 2026 YTD (BRL)" beats "rev_reg".
"""),
("md", """
---
## 2. Dataset strategy

| Dataset type | Use for | Strengths | Watch-outs |
|---|---|---|---|
| **Metric view** | Certified KPIs, any grouping | Correct aggregation at every grain; formats, synonyms & definitions reused by Genie | New measures go through the metric owner |
| **Table / view** | Detail tables, already-shaped data | Simple, fast | Logic duplicated if copied into many dashboards |
| **Custom SQL** | Parameters inside the query, one-off shaping, combining sources | Flexible | Logic is local to the dashboard — promote to a view/metric view when reused |

**Decision rule:** *KPIs and breakdowns → metric view · records → view/table · only dashboard-specific logic → SQL.*

The cell below previews typical datasets built **on top of metric views**. Paste any of them into the dashboard *Data* tab.
"""),
("py", r'''
DATASETS = {
"kpis_by_month_region": f"""
SELECT order_month, region, supplier, channel,
       MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gross_margin_pct,
       MEASURE(active_customers) AS active_customers, MEASURE(avg_order_value) AS aov
FROM {FQ_PLAIN}.sales_metrics
WHERE order_year >= 2025
GROUP BY ALL""",
"growth": f"""
SELECT order_month, category, MEASURE(revenue_current) AS net_revenue, MEASURE(mom_growth_pct) AS mom_growth_pct,
       MEASURE(yoy_growth_pct) AS yoy_growth_pct, MEASURE(revenue_ytd) AS revenue_ytd
FROM {FQ_PLAIN}.sales_trends
WHERE order_month >= DATE'2025-01-01'
GROUP BY ALL""",
"plan_vs_actual": f"""
SELECT region, month, MEASURE(actual_revenue) AS actual, MEASURE(target_revenue) AS target,
       MEASURE(attainment) AS attainment
FROM {FQ_PLAIN}.plan_vs_actual_metrics
WHERE month >= DATE'2026-01-01'
GROUP BY ALL""",
"service_level": f"""
SELECT delivery_month, distribution_center, carrier,
       MEASURE(otif_rate) AS otif, MEASURE(fill_rate) AS fill_rate, MEASURE(late_rate) AS late_rate,
       MEASURE(return_rate) AS return_rate
FROM {FQ_PLAIN}.fulfillment_metrics
WHERE delivery_month >= DATE'2026-01-01'
GROUP BY ALL""",
}
for name, q in DATASETS.items():
    print(f"---- {name} ----{q}\n")
    try:
        display(spark.sql(q + " LIMIT 10"))
    except Exception as e:
        print(f"ℹ️ {name}: {str(e).splitlines()[0][:200]}  (run 02_Metric_Views first)")
'''),
("md", """
---
## 3. Interactivity recipes

{{img:02_dashboard_filters}}

| Need | Recipe |
|---|---|
| Same filter on every page | **Global filter** on a field present in all datasets (name fields consistently: `region`, `supplier`, `order_month`) |
| Filter only one page | **Page filter** widget, scoped to that page's datasets |
| Fix a visual to a subset | **Widget-level filter** in the visual editor (e.g. supplier = AB InBev for the JBP chart) |
| Click to focus | **Cross-filtering** (on by default for visuals on the same page that share a field) |
| Jump to detail with context | **Drill-through** to a detail page; the clicked value is passed as a filter |
| Value must be *inside* the SQL (top-N, threshold, year in a CTE) | **Parameter** `:name` in the dataset SQL + parameter filter widget |
| A metric only this dashboard needs | **Calculated field / custom calculation** on the dataset — promote to the metric view if reused |
| Date range presets | Date-range filter on a date field (e.g. `order_date`) with relative ranges |

### Parameter recipe — top customers for a supplier in a region (runnable)
Parameters are bound by name. The same SQL works in the dashboard (bind `:region`, `:supplier` and `:start_date` to filter widgets). It runs on the certified metric view, so margin and orders are computed correctly.
"""),
("py", r'''
TOP_N_SQL = f"""
SELECT customer_name, state, channel,
       MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gross_margin_pct, MEASURE(order_count) AS orders
FROM {FQ_PLAIN}.sales_metrics
WHERE region = :region AND supplier = :supplier AND order_date >= :start_date
GROUP BY ALL
ORDER BY net_revenue DESC
LIMIT 10
"""
display(spark.sql(TOP_N_SQL, args={"region": "Nordeste", "supplier": "PepsiCo", "start_date": "2026-01-01"}))
'''),
("md", """
### Parameter on a metric view
Parameterised metric views (YAML `parameters:`) are queried like table-valued functions, e.g. `FROM my_mv(fx_rate => 5.4)` (see Part 4 of the deep dive). In dashboards, you can pass a dashboard parameter into that call inside a SQL dataset.

### Calculated field examples (dashboard *custom calculation*)
| Name | Expression (on a dataset with `actual` and `target` columns) | Note |
|---|---|---|
| `gap` | `SUM(actual) - SUM(target)` | Aggregate first, then subtract |
| `attainment_calc` | `SUM(actual) / SUM(target)` | Never `AVG(actual/target)` |
| `is_on_target` | `CASE WHEN SUM(actual) >= SUM(target) THEN 'On target' ELSE 'Below' END` | Good for colour-by |

### Drill-through recipe
1. Create page *Region detail* with a table on a dataset that has `region`.
2. On the overview bar chart (y = region) open the visual's drill-through setting and choose *Region detail* as the target.
3. Viewers right-click/click a bar → land on the detail page filtered to that region. Add a text box telling users this is possible.
"""),
("md", """
---
## 4. Performance tips
| Tip | Why |
|---|---|
| Aggregate in SQL / metric views; return hundreds of rows, not millions | Less data to transfer and render |
| Fewer datasets, reused by many visuals | Each dataset is a query |
| Select only needed columns, filter on raw date columns | Data skipping, smaller scans |
| Use **schedules** to pre-run queries before peak hours | Warms the result cache — viewers get cached results |
| Put heavy history (> 2 years) behind a parameter or separate page | Default view stays fast |
| Consider **metric view materialization** for top dashboard queries | Queries are rewritten to pre-aggregations |
| Use a **serverless SQL warehouse** sized for concurrency (max clusters) | Avoid queueing at 9 am |
| Check `system.query.history` where `query_source.dashboard_id` is set | Find the slowest dashboard datasets |
"""),
("py", r'''
# Which dashboards generate the most warehouse time? (needs system tables)
try_sql("""
SELECT query_source.dashboard_id AS dashboard_id, COUNT(*) AS queries,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1) AS p95_sec,
       ROUND(AVG(CASE WHEN from_result_cache THEN 1 ELSE 0 END) * 100, 1) AS cache_hit_pct,
       ROUND(SUM(total_task_duration_ms) / 3.6e6, 2) AS task_hours
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL 14 DAYS AND query_source.dashboard_id IS NOT NULL
GROUP BY ALL ORDER BY task_hours DESC LIMIT 20
""", "needs SELECT on system.query.history")
'''),
("md", """
---
## 5. Publishing & sharing

{{img:02_dashboard_publish}}

### Data permissions decision table
| Situation | Choose | Why |
|---|---|---|
| Broad audience, same numbers for everyone, viewers lack table access | **Shared data permissions** (embed publisher credentials) | Simple; publisher's access is used |
| Row-level security / masks must apply per viewer | **Individual data permissions** | Each viewer's UC permissions apply |
| External or account-level users without workspace access | Share at account level, consumed in **Databricks One** | Business-user friendly UI |
| Dashboard inside a portal or app | **Embedding** (iframe) of the published dashboard | Reuse instead of rebuild |

### Permission levels (dashboard object)
| Level | Typical holder |
|---|---|
| `CAN VIEW` / `CAN RUN` | Consumers |
| `CAN EDIT` | Co-authors |
| `CAN MANAGE` | Owner group |

### Schedules & subscriptions
* Schedule refreshes shortly before peak use (e.g. 07:30 Mon–Fri) on an appropriately sized warehouse.
* Subscribe users or notification destinations (email, Slack, Teams) to a schedule to deliver snapshots.
* Avoid very frequent schedules on large dashboards — each run costs warehouse time.

### Genie on dashboards
Enable Genie on the published dashboard so viewers can ask follow-up questions in natural language on the same datasets.
"""),
("md", """
---
## 6. Dashboards as code
Dashboards are JSON documents (`serialized_dashboard`) you can create/update through the API, store in **Git folders**, and deploy with **Declarative Automation Bundles** (`resources.dashboards` in `databricks.yml`). The cell below creates a draft with two SQL datasets — **off by default**.
"""),
("py", r'''
import json

CREATE_DASHBOARD = False   # set True to create a draft dashboard in your home folder

def upsert_dashboard(cfg_key, display_name, serialized):
    """Create the draft dashboard, or update it if it already exists (safe to re-run)."""
    body = {"display_name": display_name, "warehouse_id": WAREHOUSE_ID, "serialized_dashboard": json.dumps(serialized)}
    dash_id = CFG.get(cfg_key)
    if not dash_id:
        try:
            st = api("GET", "/api/2.0/workspace/get-status", query={"path": f"/Users/{USER}/{display_name}.lvdash.json"})
            dash_id = st.get("resource_id")
        except Exception:
            dash_id = None
    if dash_id:
        try:
            api("PATCH", f"/api/2.0/lakeview/dashboards/{dash_id}", body=body)
            save_config(**{cfg_key: dash_id})
            return dash_id
        except Exception:
            pass
    d = api("POST", "/api/2.0/lakeview/dashboards", body={**body, "parent_path": f"/Users/{USER}"})
    save_config(**{cfg_key: d["dashboard_id"]})
    return d["dashboard_id"]


if CREATE_DASHBOARD:
    serialized = {
        "datasets": [
            {"name": "kpis", "displayName": "kpis_by_month_region", "queryLines": [DATASETS["kpis_by_month_region"]]},
            {"name": "plan", "displayName": "plan_vs_actual", "queryLines": [DATASETS["plan_vs_actual"]]},
        ],
        "pages": [{"name": "overview", "displayName": "Overview"}],
    }

    dash_id = upsert_dashboard('g08_dashboard_id', f"G08 demo - {USER.split('@')[0]}", serialized)
    d = {'dashboard_id': dash_id}
    print(f"✅ {w.config.host}/dashboardsv3/{d['dashboard_id']}")
else:
    print("Skipped (CREATE_DASHBOARD = False).")
'''),
("md", """
```yaml
# databricks.yml fragment — deploy a dashboard exported to ./dashboards/commercial_overview.lvdash.json
resources:
  dashboards:
    commercial_overview:
      display_name: "Commercial Overview"
      file_path: ./dashboards/commercial_overview.lvdash.json
      warehouse_id: ${var.warehouse_id}
```
"""),
("md", """
---
## 7. Review checklist (before publishing)
- [ ] Purpose, audience, owner and refresh cadence written in a header text box
- [ ] KPIs come from **certified metric views**; no re-implemented ratios
- [ ] Every chart answers a named question; titles are full sentences or clear labels
- [ ] Filters: global vs. page scope is deliberate; defaults show the most common view
- [ ] Numbers checked against a trusted source for one or two slices
- [ ] Data permission mode (shared vs individual) chosen consciously
- [ ] Schedule set before peak; subscriptions for the people who need snapshots
- [ ] Performance: p95 dataset query < a few seconds (check `system.query.history`)
- [ ] Feedback channel and link to definitions (metric views / Pages) included

### Anti-patterns
| Anti-pattern | Fix |
|---|---|
| 30 visuals on one page | Split by audience question; add a detail page |
| `AVG(gm_pct)` across brands or regions | Use the `gross_margin_pct` measure |
| Same KPI defined differently in two dashboards | Move it to the metric view |
| One dataset per visual with `SELECT *` | Reuse aggregated datasets |
| Pie chart with 12 slices | Sorted bar |

## 📚 References
* [AI/BI Dashboards](https://docs.databricks.com/aws/en/dashboards/) · [Filters](https://docs.databricks.com/aws/en/dashboards/filters) · [Parameters](https://docs.databricks.com/aws/en/dashboards/parameters) · [Share & embed](https://docs.databricks.com/aws/en/dashboards/share)
"""),
]
