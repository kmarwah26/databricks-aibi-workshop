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
    synonyms: ['positivacao', 'buying customers']

  # composed measures reuse other measures with MEASURE()
  - name: gross_margin_pct
    expr: (MEASURE(net_revenue) - MEASURE(cogs)) / MEASURE(net_revenue)
    display_name: Gross Margin %
    synonyms: ['margin', 'margem']
    format:
      type: percentage
  - name: discount_rate
    expr: 1 - MEASURE(net_revenue) / MEASURE(gross_sales)
    display_name: Discount Rate
    format:
      type: percentage
  - name: avg_order_value
    expr: MEASURE(net_revenue) / MEASURE(order_count)
    display_name: Average Order Value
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
("sql", """
-- Net revenue, margin and AOV by supplier in 2025
SELECT supplier, MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gross_margin_pct,
       MEASURE(avg_order_value) AS aov, MEASURE(active_customers) AS active_customers
FROM IDENTIFIER(sales_mv)
WHERE order_year = 2025
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("sql", """
-- Same view, different grain: monthly beer revenue in the Northeast (summer & Carnival peaks)
SELECT order_month, MEASURE(net_revenue) AS net_revenue, MEASURE(cases_sold) AS cases
FROM IDENTIFIER(sales_mv)
WHERE category = 'Beer' AND region = 'Northeast' AND order_year = 2025
GROUP BY ALL ORDER BY order_month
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
Targets exist per **region × month**, sales per **order line**. Joining targets onto every sales line would repeat each target thousands of times. Instead, the `source` is a SQL query that first brings both to region × month.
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
    comment: "Share of lines delivered on time AND in full."
    synonyms: ['on time in full']
    format:
      type: percentage
  - name: late_rate
    expr: COUNT_IF(source.delivery_date > source.promised_date) / COUNT(1)
    display_name: Late Delivery Rate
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
("sql", """
SELECT distribution_center, ROUND(MEASURE(otif_rate) * 100, 1) AS otif_pct, ROUND(MEASURE(late_rate) * 100, 1) AS late_pct
FROM IDENTIFIER(fulfillment_mv)
WHERE delivery_year = 2026
GROUP BY ALL ORDER BY otif_pct
"""),
("md", """
---
## 5. Certify
Mark trusted views as **certified**. Consumers then only need `SELECT` on the metric view, not on the raw tables.
"""),
("py", r'''
for v in ["sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics"]:
    spark.sql(f"ALTER VIEW {mvq(v)} SET TAGS ('system.certification_status' = 'certified')")
    print(f"✅ certified {mv_name(v)}")
'''),
("md", """
---
## 6. Before you publish: check the numbers
Reconcile the metric view against a plain query on the source table. Run this as a test whenever the YAML changes.
"""),
("sql", """
SELECT (SELECT MEASURE(net_revenue) FROM IDENTIFIER(sales_mv))                          AS metric_view,
       (SELECT SUM(net_amount) FROM sales WHERE status <> 'Cancelled')            AS source_table,
       metric_view = source_table                                                  AS reconciles
"""),
("md", """
### Back to the business problems
**Problem 1:** there is now exactly one 2025 net revenue, and it matches Finance's number from §1.
"""),
("sql", """
SELECT MEASURE(net_revenue) / 1e6 AS net_revenue_2025_brl_m FROM IDENTIFIER(sales_mv) WHERE order_year = 2025
"""),
("md", """
**Problem 2:** the Northeast's Q1 2026 result against target and its delivery performance, each from its certified view and each at the right grain.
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
The Northeast reached about **97%** of its Q1 target, and its OTIF is about **4.5 points below** the company average. So the gap isn't only commercial: deliveries out of **CD Recife** (see the OTIF-by-DC query in §4) are part of the story. Two certified views answered it in seconds, with no spreadsheet reconciliation.
"""),
("md", """
---
## 7. Limits to design around
Metric views are powerful, but a few rules shape how you model them. Each card shows the limit and the usual way around it.

{{img:01_mv_limits}}
"""),
("md", """
{{img:01_mv_lifecycle}}

**Versioning:** keep one YAML file per metric view in Git; CI runs `CREATE OR REPLACE` plus the reconciliation test above. An additive change (new measure) is just a redeploy. A breaking change (rename, new grain) ships as `…_v2`: mark the old view `deprecated` with the `system.certification_status` tag and use lineage to move its consumers.

Joins and grain, window measures, composability and materialization are covered in `03_Metric_Views_Deep_Dive`.

## ✅ Check your understanding
1. What does `MEASURE()` do, and why can't you `SELECT *` from a metric view?
2. Why is `plan_vs_actual_metrics` built on a SQL source?
3. `sales_metrics` and `fulfillment_metrics` share a source table. Why two views?

📚 [Metric views](https://docs.databricks.com/aws/en/metric-views/) · [YAML reference](https://docs.databricks.com/aws/en/uc-semantics/metric-views/yaml-reference)

➡️ Next: **`02b_Domains_and_Pages`**, then **`04_Genie_Self_Service`**
"""),
]
