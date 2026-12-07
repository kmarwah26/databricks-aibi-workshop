NAME = "guides/G02_MV_Joins_and_Data_Modeling"

CELLS = [
("md", """
# G02 · Joins and grain
**The `source` decides what one row means, and every measure aggregates those rows.** A join must never multiply source rows. This part shows the classic mistake, the fixes, and a customer-level view built with `one_to_many`.

### Fan-out: joining a coarser table onto a finer one
`sales_targets` has one row per *region × month*. Join it onto `sales` (one row per order line) and every line carries the full monthly target, so `SUM(target)` is multiplied by the number of lines.
"""),
("run", "../00_Config"),
("py", r'''
FANOUT_YAML = f"""
version: 1.1
comment: "ANTI-PATTERN: targets joined onto sales lines. Do not use."
source: >-
  SELECT s.*, c.region, CAST(date_trunc('MONTH', s.order_date) AS DATE) AS month
  FROM {FQ_PLAIN}.sales s JOIN {FQ_PLAIN}.customers c ON s.customer_key = c.customer_key
  WHERE s.status <> 'Cancelled'
joins:
  - name: target
    source: {FQ_PLAIN}.sales_targets
    on: source.region = target.region AND source.month = target.target_month
fields:
  - name: region
    expr: source.region
  - name: month
    expr: source.month
measures:
  - name: target_wrong
    expr: SUM(target.target_net_revenue)
"""
create_metric_view("g02_fanout_wrong", FANOUT_YAML)
'''),
("sql", """
SELECT w.region, MEASURE(w.target_wrong) AS target_wrong, p.target_right,
       ROUND(MEASURE(w.target_wrong) / p.target_right) AS inflation_factor
FROM IDENTIFIER(g02_fanout_wrong_mv) w
JOIN (SELECT region, MEASURE(target_revenue) AS target_right FROM IDENTIFIER(plan_vs_actual_mv)
      WHERE month = DATE'2026-03-01' GROUP BY ALL) p ON p.region = w.region
WHERE w.month = DATE'2026-03-01'
GROUP BY w.region, p.target_right
ORDER BY w.region
"""),
("md", """
The inflation factor equals the number of order lines in that region-month. **Fix:** align both facts to the shared grain in a SQL `source`, as `plan_vs_actual_metrics` does in module 1.

### `one_to_many`: customer-level metrics over the sales fact
"How many customers do we have, what's their credit limit, and how much did they buy?" The grain is **customer**, but each customer has many sales lines. With `cardinality: one_to_many`, measures on the source stay at customer grain, and measures on `sales` aggregate the sales lines correctly.
"""),
("py", r'''
spark.sql(f"DROP VIEW IF EXISTS {mvq('g02_fanout_wrong')}")

CUSTOMER_METRICS_YAML = f"""
version: 1.1
comment: "Customer-grain KPIs. One row per customer, with sales via a one_to_many join."
source: {FQ_PLAIN}.customers
joins:
  - name: sales
    source: {FQ_PLAIN}.sales
    on: sales.customer_key = source.customer_key
    cardinality: one_to_many
fields:
  - name: channel
    expr: source.channel
  - name: region
    expr: source.region
  - name: customer_tier
    expr: source.customer_tier
measures:
  - name: customers
    expr: COUNT(1)
  - name: total_credit_limit
    expr: SUM(source.credit_limit)
  - name: net_revenue
    expr: SUM(sales.net_amount)
  - name: buying_customers
    expr: COUNT(DISTINCT sales.customer_key)
  - name: revenue_per_customer
    expr: MEASURE(net_revenue) / MEASURE(customers)
"""
create_metric_view("customer_metrics", CUSTOMER_METRICS_YAML)
'''),
("sql", """
SELECT channel, MEASURE(customers) AS customers, MEASURE(total_credit_limit) AS credit_limit,
       MEASURE(net_revenue) AS net_revenue, MEASURE(buying_customers) AS buying_customers
FROM IDENTIFIER(customer_mv)
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("sql", """
-- Without one_to_many, the credit limit is repeated on every sales line
SELECT 'naive join (wrong)' AS method, ROUND(SUM(c.credit_limit) / 1e9, 2) AS credit_limit_brl_bn
FROM customers c JOIN sales s ON s.customer_key = c.customer_key
UNION ALL
SELECT 'customer grain (right)', ROUND(SUM(credit_limit) / 1e9, 2) FROM customers
"""),
("md", """
### Test the keys you join on
A `many_to_one` join is only safe when the key is unique on the joined side. Run these checks in CI:
"""),
("sql", """
SELECT 'duplicate customer keys' AS check, COUNT(*) AS violations
FROM (SELECT customer_key FROM customers GROUP BY 1 HAVING COUNT(*) > 1)
UNION ALL
SELECT 'duplicate product keys', COUNT(*) FROM (SELECT product_key FROM products GROUP BY 1 HAVING COUNT(*) > 1)
UNION ALL
SELECT 'sales without a customer', COUNT(*) FROM sales s LEFT ANTI JOIN customers c ON s.customer_key = c.customer_key
UNION ALL
SELECT 'sales without a product', COUNT(*) FROM sales s LEFT ANTI JOIN products p ON s.product_key = p.product_key
"""),
("md", """
* `many_to_one` joins only on unique keys, and set `rely: at_most_one_match` only after checking.
* Never join a coarser fact (targets) onto a finer one (sales lines). Use a SQL source at the shared grain.
* Columns from a `one_to_many` join can't be fields. Group by the source's own columns.
"""),
]
