NAME = "guides/G07_MV_Troubleshooting_and_Antipatterns"

CELLS = [
("md", r"""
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
("md", r"""
### Wrong number: summing distinct counts
A customer who buys every month is counted 12 times when you add up monthly active customers.
"""),
("sql", r"""
WITH m AS (SELECT order_month, MEASURE(active_customers) AS c FROM IDENTIFIER(sales_mv) WHERE order_year = 2025 GROUP BY ALL)
SELECT 'sum of monthly active customers (wrong)' AS method, SUM(c) AS customers FROM m
UNION ALL
SELECT 'active customers in 2025 (right)', MEASURE(active_customers) FROM IDENTIFIER(sales_mv) WHERE order_year = 2025
"""),
]
