NAME = "02_Metric_Views"

CELLS = [
("md", """
# Module 1 · Metric Views
Define the business metrics of *Distribuidora Brasil* once, in Unity Catalog, and reuse them in SQL, dashboards, Genie and apps.

| You build | From | Answers |
|---|---|---|
| `sales_metrics` | `sales` + `customers` + `products` | Net revenue, gross margin, cases, active customers, AOV, discount |
| `plan_vs_actual_metrics` | `sales` + `sales_targets` | Actual, target and attainment by region and month |
| `fulfillment_metrics` | `sales` (delivered lines) | OTIF, late deliveries |

### The KPIs, defined
| KPI | Definition | Calculation |
|---|---|---|
| **Net revenue** | Sales value after discounts, cancelled orders excluded | `SUM(net_amount)` |
| **COGS** (cost of goods sold) | What the products cost us | `SUM(cost_amount)` |
| **Gross margin %** | Share of net revenue left after product cost | `(net revenue − COGS) / net revenue` |
| **Discount rate** | Share of the list value given away as discounts | `1 − net revenue / gross sales` |
| **AOV** (average order value) | Average net revenue per order | `net revenue / orders` |
| **Active customers** (*positivação*) | Customers who bought at least once in the period | `COUNT(DISTINCT customer)` |
| **Target attainment** | Actual net revenue against the FP&A (Financial Planning & Analysis) target | `actual / target` |
| **OTIF** (on time in full) | Share of delivered order lines that arrived **by the promised date** and **with every case ordered** | `on-time and complete lines / delivered lines` |
| **Late delivery rate** | Share of delivered lines that arrived after the promised date | `late lines / delivered lines` |

*Also used:* **BRL** = Brazilian real (R$), **DC** = distribution center (*CD*, centro de distribuição), **SKU** = stock keeping unit (one product).
"""),
("run", "./00_Config"),
("md", """
---
## 1. The business problems
Two situations every distributor will recognise. We'll reproduce both on the raw tables, then fix them with metric views.

### Problem 1 · "What was revenue last year?" gets three answers
At the Monday leadership meeting, **Sales Ops**, **Commercial** and **Finance** each bring their own spreadsheet. Each one is "revenue", each one is built from the same `sales` table, and the numbers don't match. Sales Ops counts the gross order value, Commercial forgets to remove cancelled orders, and only Finance nets out both. The meeting is spent reconciling numbers instead of deciding anything.
"""),
("sql", """
-- Same table, same year, three definitions of "revenue"
SELECT 'Sales Ops: gross order value, all orders' AS team, ROUND(SUM(gross_amount) / 1e6, 1) AS revenue_2025_brl_m
FROM sales WHERE year(order_date) = 2025
UNION ALL
SELECT 'Commercial: after discounts, cancelled included', ROUND(SUM(net_amount) / 1e6, 1)
FROM sales WHERE year(order_date) = 2025
UNION ALL
SELECT 'Finance: after discounts, cancelled excluded', ROUND(SUM(net_amount) / 1e6, 1)
FROM sales WHERE year(order_date) = 2025 AND status <> 'Cancelled'
"""),
("md", """
### Problem 2 · "Is the Northeast behind plan, and why?"
The regional director wants to know whether the Northeast hit its Q1 2026 target, and whether a miss comes from **selling** too little or **delivering** badly. Answering means combining data at different grains:
* sales: one row per **order line**;
* targets: one row per **region × month**;
* delivery performance: only **delivered** lines, judged against the promised date.

The obvious query joins targets onto sales lines. It runs without errors and returns a target that is thousands of times too big, because each monthly target is repeated on every order line:
"""),
("sql", """
-- The natural-looking join silently multiplies the target
SELECT 'naive: targets joined onto sales lines' AS method, ROUND(SUM(t.target_net_revenue) / 1e6, 1) AS q1_2026_target_brl_m
FROM sales s
JOIN customers c ON s.customer_key = c.customer_key
JOIN sales_targets t ON t.region = c.region AND t.target_month = CAST(date_trunc('MONTH', s.order_date) AS DATE)
WHERE c.region = 'Northeast' AND s.status <> 'Cancelled' AND s.order_date BETWEEN DATE'2026-01-01' AND DATE'2026-03-31'
UNION ALL
SELECT 'correct: targets at their own grain', ROUND(SUM(target_net_revenue) / 1e6, 1)
FROM sales_targets
WHERE region = 'Northeast' AND target_month BETWEEN DATE'2026-01-01' AND DATE'2026-03-01'
"""),
("md", """
---
## 2. How metric views solve this
Both problems have the same root cause: **every report re-implements the business logic**, so filters get forgotten, grains get mixed and ratios get averaged. A **metric view** defines each KPI **once**, in Unity Catalog, and every tool (SQL, dashboards, Genie, apps) gets the same answer.

{{img:01_semantic_layer}}

| Problem | What goes wrong today | How the metric view fixes it | Built in |
|---|---|---|---|
| Three revenue numbers | Each team chooses its own filters and amounts | One `net_revenue` measure, with `filter: status <> 'Cancelled'` applied to every query | §3 `sales_metrics` |
| Wrong ratios | Margin % averaged across brands or months | Measures are computed **at query time** for whatever grouping is asked | §3 `gross_margin_pct` |
| Northeast vs. plan | Targets fan out when joined to sales lines | Targets and actuals aligned at **region × month** inside the view | §4 `plan_vs_actual_metrics` |
| Sales or delivery? | OTIF rebuilt by hand in Excel | A logistics view on the same table, with OTIF defined once | §4 `fulfillment_metrics` |

A metric view has **fields** (what you group and filter by) and **measures** (how you aggregate):

{{img:01_mv_anatomy}}
"""),
("md", """
---
## 3. Create your first metric view: `sales_metrics`
A metric view is one SQL statement: a YAML definition inside `CREATE VIEW … WITH METRICS`.
```sql
CREATE OR REPLACE VIEW my_catalog.my_schema.sales_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: my_catalog.my_schema.sales
fields:   [...]
measures: [...]
$$
```
In the cells below, `create_metric_view("name", yaml)` runs exactly this statement with **your** catalog and schema filled in. In production, keep the YAML in Git and deploy it the same way.

**Your views carry your name.** Everyone in the room builds the same views, so `create_metric_view("sales_metrics", …)` creates **`sales_metrics_<you>`**. That makes yours easy to find in Catalog Explorer, Discover, dashboards and Genie. The `%sql` cells refer to your views through a SQL session variable that only exists in your session, for example `FROM IDENTIFIER(sales_mv)`. It always points at your own view, even when everyone runs the same notebook.
"""),
("py", r'''
SALES_METRICS_YAML = f"""
version: 1.1
comment: "Certified sales KPIs. One row per order line. Excludes cancelled orders. Amounts in BRL. Owner: Commercial Analytics."

# grain: one row per order line
source: {FQ_PLAIN}.sales

# applied to every query on this view
filter: status <> 'Cancelled'

# star schema: each sales line matches one customer and one product
joins:
  - name: customer
    source: {FQ_PLAIN}.customers
    on: source.customer_key = customer.customer_key
  - name: product
    source: {FQ_PLAIN}.products
    on: source.product_key = product.product_key

# what users group and filter by
fields:
  - name: order_month
    expr: DATE_TRUNC('MONTH', source.order_date)
    display_name: Order Month
  - name: order_year
    expr: YEAR(source.order_date)
    display_name: Order Year
  - name: supplier
    expr: product.supplier
    display_name: Supplier
    synonyms: ['manufacturer', 'fornecedor']
  - name: brand
    expr: product.brand
    display_name: Brand
    synonyms: ['marca']
  - name: category
    expr: product.category
    display_name: Category
  - name: channel
    expr: customer.channel
    display_name: Customer Channel
    synonyms: ['trade channel', 'canal']
  - name: region
    expr: customer.region
    display_name: Region
    synonyms: ['regiao']
  - name: state
    expr: customer.state_name
    display_name: State
  - name: distribution_center
    expr: source.distribution_center
    display_name: Distribution Center
    synonyms: ['DC', 'CD']

# aggregations, computed at query time for whatever is grouped
measures:
  - name: net_revenue
    expr: SUM(source.net_amount)
    display_name: Net Revenue
    comment: "Value after discounts in BRL, cancelled orders excluded."
    synonyms: ['revenue', 'sales', 'faturamento', 'receita']
    format:
      type: currency
      currency_code: BRL
      abbreviation: compact
  - name: gross_sales
    expr: SUM(source.gross_amount)
    display_name: Gross Sales
  - name: cogs
    expr: SUM(source.cost_amount)
    display_name: Cost of Goods Sold
    synonyms: ['COGS', 'custo']
  - name: cases_sold
    expr: SUM(source.quantity_cases)
    display_name: Cases Sold
    synonyms: ['volume', 'caixas']
  - name: order_count
    expr: COUNT(DISTINCT source.order_key)
    display_name: Orders
  - name: active_customers
    expr: COUNT(DISTINCT source.customer_key)
    display_name: Active Customers
    comment: "Distinct customers with at least one order in the period."
    synonyms: ['positivacao', 'buying customers']

  # composed measures reuse other measures with MEASURE()
  - name: gross_margin_pct
    expr: (MEASURE(net_revenue) - MEASURE(cogs)) / MEASURE(net_revenue)
    display_name: Gross Margin %
    comment: "(Net revenue - COGS) / net revenue."
    synonyms: ['margin', 'margem']
    format:
      type: percentage
  - name: discount_rate
    expr: 1 - MEASURE(net_revenue) / MEASURE(gross_sales)
    display_name: Discount Rate
    comment: "1 - net revenue / gross sales."
    format:
      type: percentage
  - name: avg_order_value
    expr: MEASURE(net_revenue) / MEASURE(order_count)
    display_name: Average Order Value
    comment: "AOV: net revenue / number of orders."
    synonyms: ['AOV', 'ticket medio']
    format:
      type: currency
      currency_code: BRL
"""
create_metric_view("sales_metrics", SALES_METRICS_YAML)
'''),
("md", """
**What to notice**
* `source` is the `sales` table, so the view's **grain** is one order line. `filter` removes cancelled orders for everyone.
* `joins` bring in customer and product attributes. Fields can use them (`customer.region`, `product.supplier`).
* `gross_margin_pct`, `discount_rate` and `avg_order_value` are **composed** from other measures with `MEASURE()`.
* `display_name`, `synonyms`, `format` and `comment` are picked up by dashboards and Genie.

### Query it with `MEASURE()`
Select fields, wrap measures in `MEASURE()`, and `GROUP BY ALL`. (`IDENTIFIER(sales_mv)` is your `sales_metrics_<you>`.)

> **Common errors:** a measure without `MEASURE()`, a field without `GROUP BY`, `SELECT *` (not allowed on a metric view), a measure in `WHERE` (use `HAVING`), or a `display_name` instead of the `name`. And a wrong number that runs fine: **never add up distinct counts or average ratios** across groups. Ask the metric view for the total instead.

{{img:01_measure_query_time}}
"""),
("md", """
**Query 1 · KPIs by supplier.** Pick a field to group by (`supplier`), wrap each KPI in `MEASURE()`, filter with a normal `WHERE`. The view applies the join to `products`, the cancelled-orders filter and the margin and AOV formulas for you.

*Look for:* the three suppliers sell about the same, but Mondelez's margin (about 25%) is almost twice AB InBev's (about 14%).
"""),
("sql", """
-- Net revenue, margin and AOV by supplier in 2025
SELECT supplier, MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gross_margin_pct,
       MEASURE(avg_order_value) AS aov, MEASURE(active_customers) AS active_customers
FROM IDENTIFIER(sales_mv)
WHERE order_year = 2025
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("md", """
**Query 2 · same view, different question.** Now by month, for beer in the Northeast. Nothing in the view changes: you just group and filter by other fields.

*Look for:* beer sells most in the Brazilian summer (October to February, highest in December) and least in June and July.
"""),
("sql", """
-- Same view, different grain: monthly beer revenue in the Northeast (summer & Carnival peaks)
SELECT order_month, MEASURE(net_revenue) AS net_revenue, MEASURE(cases_sold) AS cases
FROM IDENTIFIER(sales_mv)
WHERE category = 'Beer' AND region = 'Northeast' AND order_year = 2025
GROUP BY ALL ORDER BY order_month
"""),
("md", """
**Query 3 · why ratios must be computed by the view.** Averaging the margin of each PepsiCo brand is not the same as PepsiCo's margin, because big brands should weigh more. The first row does the common spreadsheet shortcut, the second asks the metric view.

*Look for:* the two numbers differ. Always ask the view for the total instead of averaging its rows.
"""),
("sql", """
-- Why query-time aggregation matters: averaging brand margins gives the wrong company margin
WITH per_brand AS (
  SELECT brand, MEASURE(gross_margin_pct) AS gm FROM IDENTIFIER(sales_mv) WHERE supplier = 'PepsiCo' AND order_year = 2026 GROUP BY ALL)
SELECT 'average of brand margins (wrong)' AS method, ROUND(AVG(gm) * 100, 2) AS gross_margin_pct FROM per_brand
UNION ALL
SELECT 'metric view (right)', ROUND(MEASURE(gross_margin_pct) * 100, 2)
FROM IDENTIFIER(sales_mv) WHERE supplier = 'PepsiCo' AND order_year = 2026
"""),
("md", """
---
## 4. Two more metric views: Finance and Supply Chain

### `plan_vs_actual_metrics`: targets and sales at different grains
FP&A sets **one target per region per month** (for example, *Northeast, March 2026*). Sales, on the other hand, are recorded **one row per order line**, so that same region and month has thousands of sales rows.

If you joined the targets straight onto the sales rows, the one Northeast March target would be copied onto every one of those thousands of rows, and adding them up would multiply it (Problem 2 in §1).

So this view's `source` is a SQL query that does the work first: it **adds up sales to one total per region and month**, then puts each total next to its target. The result has one row per region and month, with the actual and the target side by side.
"""),
("py", r'''
PLAN_VS_ACTUAL_YAML = f"""
version: 1.1
comment: "Certified plan vs. actual net revenue. Grain: region x month. Owner: FP&A."
source: >-
  SELECT t.region, t.target_month AS month, t.target_net_revenue AS target_revenue,
         coalesce(a.actual_revenue, 0) AS actual_revenue
  FROM {FQ_PLAIN}.sales_targets t
  LEFT JOIN (
    SELECT c.region, CAST(date_trunc('MONTH', s.order_date) AS DATE) AS month, SUM(s.net_amount) AS actual_revenue
    FROM {FQ_PLAIN}.sales s JOIN {FQ_PLAIN}.customers c ON s.customer_key = c.customer_key
    WHERE s.status <> 'Cancelled'
    GROUP BY ALL) a
  ON a.region = t.region AND a.month = t.target_month

fields:
  - name: region
    expr: region
  - name: month
    expr: month
  - name: year
    expr: YEAR(month)
  - name: quarter
    expr: CONCAT(YEAR(month), '-Q', QUARTER(month))

measures:
  - name: actual_revenue
    expr: SUM(actual_revenue)
    display_name: Actual Net Revenue
  - name: target_revenue
    expr: SUM(target_revenue)
    display_name: Target Net Revenue
    synonyms: ['plan', 'budget', 'meta']
  - name: attainment
    expr: MEASURE(actual_revenue) / MEASURE(target_revenue)
    display_name: Target Attainment
    comment: "Actual net revenue / FP&A target."
    format:
      type: percentage
"""
create_metric_view("plan_vs_actual_metrics", PLAN_VS_ACTUAL_YAML)
'''),
("md", """
**How this one is defined differently from `sales_metrics`**

| | `sales_metrics` | `plan_vs_actual_metrics` |
|---|---|---|
| `source` | A **table** (`sales`) | A **SQL query** that first sums sales to region × month, then joins them to the targets |
| Grain | One order line | One **region × month** |
| `joins` | Customer and product in the YAML | None: the join happens inside the source query, where any join type is allowed (here a `LEFT JOIN`, so a month with no sales still shows its target) |
| Measures | Sums over raw line amounts | Sums over values that are **already aggregated**, which is safe because each region-month appears exactly once |
"""),
("md", """
**Query 4 · target attainment by region and quarter, 2026.** Actual, target and attainment come from the same view, already at the right grain, so a quarter adds up its three months correctly.

*Look for:* in Q1 the Southeast and the Northeast miss their targets, while the North beats its own.
"""),
("sql", """
SELECT quarter, region, MEASURE(actual_revenue) AS actual, MEASURE(target_revenue) AS target,
       ROUND(MEASURE(attainment) * 100, 1) AS attainment_pct
FROM IDENTIFIER(plan_vs_actual_mv)
WHERE year = 2026
GROUP BY ALL ORDER BY quarter, attainment_pct
"""),
("md", """
### `fulfillment_metrics`: the same sales table through a logistics lens
Filtered to delivered lines, it measures how well we served customers.
"""),
("py", r'''
FULFILLMENT_YAML = f"""
version: 1.1
comment: "Certified delivery KPIs. One row per delivered order line. Owner: Logistics."
source: {FQ_PLAIN}.sales
filter: status = 'Delivered'
joins:
  - name: customer
    source: {FQ_PLAIN}.customers
    on: source.customer_key = customer.customer_key
fields:
  - name: delivery_month
    expr: DATE_TRUNC('MONTH', source.delivery_date)
  - name: delivery_year
    expr: YEAR(source.delivery_date)
  - name: distribution_center
    expr: source.distribution_center
    synonyms: ['DC', 'CD']
  - name: region
    expr: customer.region
measures:
  - name: delivered_lines
    expr: COUNT(1)
  - name: otif_rate
    expr: COUNT_IF(source.delivery_date <= source.promised_date AND source.delivered_cases = source.quantity_cases) / COUNT(1)
    display_name: OTIF
    comment: "OTIF (on time in full): share of delivered lines that arrived by the promised date with every case ordered."
    synonyms: ['on time in full']
    format:
      type: percentage
  - name: late_rate
    expr: COUNT_IF(source.delivery_date > source.promised_date) / COUNT(1)
    display_name: Late Delivery Rate
    comment: "Share of delivered lines that arrived after the promised date."
    synonyms: ['atraso']
    format:
      type: percentage
"""
create_metric_view("fulfillment_metrics", FULFILLMENT_YAML)
'''),
("md", """
**How this one is defined differently from the other two**

| | `sales_metrics` | `plan_vs_actual_metrics` | `fulfillment_metrics` |
|---|---|---|---|
| `source` | `sales` table | SQL query | The **same `sales` table** as `sales_metrics` |
| `filter` | `status <> 'Cancelled'` | in the query | **`status = 'Delivered'`**: only lines that reached the customer |
| Time fields | from `order_date` | from the target month | from **`delivery_date`**: a June order delivered in July counts in July |
| `joins` | customer + product | none | **customer only** (for region) |
| Measures | money: sums of BRL | money: sums of BRL | **rates**: share of lines (`COUNT_IF(...) / COUNT(1)`) |

Same table, different question: one view per business lens, instead of one view that tries to serve every team.
"""),
("md", """
**Query 5 · OTIF and late deliveries by distribution center, 2026.** The view only counts delivered lines and uses the delivery date for time, so the logistics team gets its own definitions without touching `sales_metrics`.

*Look for:* CD Recife at the bottom: it lost its main carrier in February.
"""),
("sql", """
SELECT distribution_center, ROUND(MEASURE(otif_rate) * 100, 1) AS otif_pct, ROUND(MEASURE(late_rate) * 100, 1) AS late_pct
FROM IDENTIFIER(fulfillment_mv)
WHERE delivery_year = 2026
GROUP BY ALL ORDER BY otif_pct
"""),
("md", """
---
## 5. Back to the business problems
**Problem 1 · one revenue number.** The same question as the Monday meeting, now asked of the certified view.

*Look for:* exactly one 2025 net revenue, and it matches Finance's number from §1.
"""),
("sql", """
SELECT MEASURE(net_revenue) / 1e6 AS net_revenue_2025_brl_m FROM IDENTIFIER(sales_mv) WHERE order_year = 2025
"""),
("md", """
**Problem 2 · is the Northeast behind because of sales or deliveries?** One query, two certified views: target attainment from `plan_vs_actual_metrics` and OTIF from `fulfillment_metrics`, each at its own grain. The last row gives the company-wide OTIF for comparison.
"""),
("sql", """
SELECT 'Q1 2026 target attainment' AS kpi, ROUND(MEASURE(attainment) * 100, 1) AS pct
FROM IDENTIFIER(plan_vs_actual_mv) WHERE region = 'Northeast' AND quarter = '2026-Q1'
UNION ALL
SELECT 'Q1 2026 OTIF', ROUND(MEASURE(otif_rate) * 100, 1)
FROM IDENTIFIER(fulfillment_mv) WHERE region = 'Northeast' AND delivery_month BETWEEN DATE'2026-01-01' AND DATE'2026-03-01'
UNION ALL
SELECT 'Q1 2026 OTIF, all regions', ROUND(MEASURE(otif_rate) * 100, 1)
FROM IDENTIFIER(fulfillment_mv) WHERE delivery_month BETWEEN DATE'2026-01-01' AND DATE'2026-03-01'
"""),
("md", """
**The answer: it's mostly deliveries, not sales.**

| Q1 2026 | Northeast | Whole company |
|---|---|---|
| Target attainment (sales vs. plan) | **97%**: close to target | |
| OTIF (deliveries on time and complete) | **67%**: only 2 in 3 | **84%** |

* **Sales** were nearly on plan: the Northeast sold 97% of its target.
* **Deliveries** were the problem: only two out of three Northeast deliveries arrived on time and complete, far below the rest of the company.
* **Why:** in February **CD Recife**, the distribution center that serves the Northeast, lost its main carrier, and its late deliveries nearly tripled.

The regional director gets this from two certified views in one query, instead of reconciling spreadsheets.
"""),
("md", """
---
## 6. Make it fast: materialize `sales_metrics`
**Why.** A metric view stores no data. Every dashboard tile, Genie answer and app request is turned into a query on the `sales` table and recomputed from millions of order lines, even when the same question was asked a minute ago. The *Commercial Overview* dashboard you build in `04_AIBI_Dashboards` asks the same thing over and over: net revenue, COGS and cases **by month, region, supplier and channel**.

**Materialization** tells Databricks to pre-compute those groupings and keep them fresh. When a query only needs what's in the pre-computed copy, Databricks **rewrites it to read the copy** instead of the raw lines. Nothing changes for the people asking: they still query `sales_metrics`, and the definitions stay in one place.

{{img:01_materialization}}

| Use it when | Skip it when |
|---|---|
| The source is large and the same groupings are asked again and again (dashboards, Genie) | The source is small, or queries are already fast |
| Users are fine with numbers a few hours old (the copy refreshes on a schedule) | Users need up-to-the-minute numbers |
| | The view uses row filters, column masks, `current_user()` or parameters (not supported) |

Try clustering the source table first (`02b_Metric_Views_Best_Practices`, best practice 4): it's free and helps every query. Materialization runs a managed pipeline, so it has a compute cost.
"""),
("md", """
### Add the materialization block
The same `sales_metrics` YAML as in §3, plus one block at the end:

| YAML | Meaning |
|---|---|
| `schedule: every 6 hours` | How often Databricks refreshes the pre-computed copy |
| `mode: relaxed` | Queries read the copy as of its last refresh, without checking for newer data |
| `type: aggregated` | Store pre-aggregated totals, not a copy of every row |
| `dimensions` | The groupings to pre-compute: the ones the dashboard uses. Queries grouped by **fewer** of them (for example, by month only) are served too |
| `measures` | Store **simple** measures (sums, counts). Ratios such as `gross_margin_pct` are worked out from them at query time |
"""),
("py", r'''
MATERIALIZATION_YAML = """
materialization:
  schedule: every 6 hours
  mode: relaxed
  materialized_views:
    - name: monthly_region_supplier_channel
      type: aggregated
      dimensions: [order_month, region, supplier, channel]
      measures: [net_revenue, cogs, cases_sold]
"""
create_metric_view("sales_metrics", SALES_METRICS_YAML + MATERIALIZATION_YAML)

# Creating the view starts the first refresh automatically (a serverless pipeline).
# Queries only use the copy once that refresh has finished, so wait for it here.
import time
for _ in range(90):
    info = {r[0]: r[1] for r in spark.sql(f"DESCRIBE EXTENDED {mvq('sales_metrics')}").collect()}
    status = info.get("Latest Refresh Status") or "Starting"
    if status.lower() in ("succeeded", "failed", "canceled", "cancelled"):
        break
    print(f"⏳ {status}…")
    time.sleep(20)
print(f"{'✅' if status.lower() == 'succeeded' else '⚠️'} first refresh: {status}  ·  pipeline: {info.get('Latest Refresh', '')}")
'''),
("md", """
**Check it's used.** `EXPLAIN EXTENDED` shows how Databricks will run a query. If it was rewritten to use the pre-computed copy, the plan mentions `__materialization`. The second query asks for a field that isn't in the copy (`brand`), so it falls back to the raw `sales` lines, and still returns the right answer.
"""),
("py", r'''
def uses_materialization(sql):
    plan = spark.sql("EXPLAIN EXTENDED " + sql).first()[0]
    return "__materialization" in plan

checks = {
    "net revenue by month and region (in the copy)":
        f"SELECT order_month, region, MEASURE(net_revenue) FROM {mv('sales_metrics')} GROUP BY ALL",
    "net revenue by brand (brand isn't in the copy)":
        f"SELECT brand, MEASURE(net_revenue) FROM {mv('sales_metrics')} GROUP BY ALL",
}
for label, sql in checks.items():
    print(("⚡ served from the materialization  " if uses_materialization(sql) else "🐢 computed from the sales table   ") + label)
'''),
("md", """
To see the refresh schedule, the last refresh and a link to the pipeline, run `DESCRIBE EXTENDED` on the view, or open it in Catalog Explorer (*Overview → Refresh Schedule*). To refresh outside the schedule, run `REFRESH MATERIALIZED VIEW <metric view>` (it fails if a refresh is already running).
"""),
("md", """
---
## 7. Certify
Once the numbers are right, mark the views as **certified**. Catalog Explorer, dashboards and Genie show the badge, and consumers only need `SELECT` on the metric view, not on the raw tables.
"""),
("py", r'''
for v in ["sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics"]:
    spark.sql(f"ALTER VIEW {mvq(v)} SET TAGS ('system.certification_status' = 'certified')")
    print(f"✅ certified {mv_name(v)}")
'''),
("md", """
{{img:01_mv_lifecycle}}

**Versioning:** keep one YAML file per metric view in Git; CI runs `CREATE OR REPLACE` plus a check that the view's totals match the source table. An additive change (new measure) is just a redeploy. A breaking change (rename, new grain) ships as `…_v2`: mark the old view `deprecated` with the `system.certification_status` tag and use lineage to move its consumers.
"""),
("md", """
---
## 8. Limits to design around
Metric views are powerful, but a few rules shape how you model them. Each card shows the limit and the usual way around it.

{{img:01_mv_limits}}

Customer grain, time comparisons, balances and clustering for speed are covered in `02b_Metric_Views_Best_Practices`.

## ✅ Check your understanding
1. What does `MEASURE()` do, and why can't you `SELECT *` from a metric view?
2. Why is `plan_vs_actual_metrics` built on a SQL source?
3. `sales_metrics` and `fulfillment_metrics` share a source table. Why two views?

📚 [Metric views](https://docs.databricks.com/aws/en/metric-views/) · [YAML reference](https://docs.databricks.com/aws/en/uc-semantics/metric-views/yaml-reference)

➡️ Next: **`02b_Metric_Views_Best_Practices`**
"""),
]
