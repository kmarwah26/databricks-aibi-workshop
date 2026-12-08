NAME = "P2"

CELLS = [
("md", r"""
# The wrong grain for customer questions
**The question:** *"By channel: how many customers do we have, what's their total credit limit, and how much did they buy?"*

**The trap:** `credit_limit` lives on the **customer**, but revenue lives on **sales lines**. Start from `sales` and join `customers`, and each customer's credit limit is repeated on every one of their sales lines.

{{img:03_one_to_many}}

**See it:** the naive join vs. the true total.
"""),
("run", "../00_Config"),
("sql", r"""
SELECT 'naive: sales joined to customers (wrong)' AS method, ROUND(SUM(c.credit_limit) / 1e9, 2) AS credit_limit_brl_bn
FROM customers c JOIN sales s ON s.customer_key = c.customer_key
UNION ALL
SELECT 'customer grain (right)', ROUND(SUM(credit_limit) / 1e9, 2) FROM customers
"""),
("md", r"""
**The fix:** make the **customer** the `source` (one row per customer) and join `sales` with **`cardinality: one_to_many`**. Measures on the source stay at customer grain; measures on `sales` add up that customer's lines.
"""),
("py", r'''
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
("sql", r"""
SELECT channel, MEASURE(customers) AS customers, MEASURE(total_credit_limit) AS credit_limit,
       MEASURE(net_revenue) AS net_revenue, MEASURE(buying_customers) AS buying_customers
FROM IDENTIFIER(customer_mv)
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("md", r"""
* Columns from a `one_to_many` join can't be **fields**: group by the source's own columns (channel, region, tier).
* For the usual `many_to_one` joins, test in CI that the key is **unique** on the joined side and that every source row finds a match.
"""),
]
