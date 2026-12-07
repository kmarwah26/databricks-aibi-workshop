NAME = "guides/G07_MV_Troubleshooting_and_Antipatterns"

CELLS = [
("md", """
# G07 · Troubleshooting
* **Errors:** the query fails. The fix is usually a missing `MEASURE()`, a missing `GROUP BY`, or a measure in `WHERE`.
* **Wrong numbers:** the query runs but the answer is wrong. This is worse; watch for averages of averages and summed distinct counts.
"""),
("run", "../00_Config"),
("py", r'''
def expect_error(label, q):
    try:
        spark.sql(q).collect()
        print(f"⚠️ {label}: no error")
    except Exception as e:
        print(f"❌ {label}\n   → {str(e).splitlines()[0][:180]}")

expect_error("SELECT * on a metric view", f"SELECT * FROM {mvq('sales_metrics')}")
expect_error("measure without MEASURE()", f"SELECT region, net_revenue FROM {mvq('sales_metrics')} GROUP BY ALL")
expect_error("field without GROUP BY", f"SELECT region, MEASURE(net_revenue) FROM {mvq('sales_metrics')}")
expect_error("measure in WHERE (use HAVING)", f"SELECT region FROM {mvq('sales_metrics')} WHERE MEASURE(net_revenue) > 0 GROUP BY ALL")
expect_error("display name instead of name", f"SELECT MEASURE(`Net Revenue`) FROM {mvq('sales_metrics')}")
'''),
("md", """
### Wrong number 1: averaging rates
Averaging the late rate of each distribution centre ignores that Manaus ships far fewer lines than Jundiaí.
"""),
("sql", """
WITH by_dc AS (SELECT distribution_center, MEASURE(late_rate) AS late_rate FROM IDENTIFIER(fulfillment_mv)
               WHERE delivery_year = 2026 GROUP BY ALL)
SELECT 'average of DC late rates (wrong)' AS method, ROUND(AVG(late_rate) * 100, 2) AS late_pct FROM by_dc
UNION ALL
SELECT 'metric view (right)', ROUND(MEASURE(late_rate) * 100, 2) FROM IDENTIFIER(fulfillment_mv) WHERE delivery_year = 2026
"""),
("md", """
### Wrong number 2: summing distinct counts
A customer who buys every month is counted 12 times when you add up monthly active customers.
"""),
("sql", """
WITH m AS (SELECT order_month, MEASURE(active_customers) AS c FROM IDENTIFIER(sales_mv) WHERE order_year = 2025 GROUP BY ALL)
SELECT 'sum of monthly active customers (wrong)' AS method, SUM(c) AS customers FROM m
UNION ALL
SELECT 'active customers in 2025 (right)', MEASURE(active_customers) FROM IDENTIFIER(sales_mv) WHERE order_year = 2025
"""),
]
