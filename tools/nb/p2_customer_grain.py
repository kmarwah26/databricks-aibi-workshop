NAME = "P2"

CELLS = [
("md", r"""
# Customer questions: start from the customer
**When:** questions about customers themselves, such as *"For each channel, how much credit have we given our customers, and how much did they buy?"*

**Why:** `credit_limit` lives on the **customer**, revenue on **sales lines**. A view built on `sales` repeats each customer's credit limit on every one of their lines. So make the customer the grain and bring sales in underneath.

{{img:03_one_to_many}}

**How:** two changes to the YAML.
1. **Start the view from `customers`** (`source: customers`). Each row of the view is now one customer, so a customer's credit limit is counted once, however many orders they placed.
2. **Bring in sales as a one-to-many join** (`cardinality: one_to_many`). This tells the view that one customer can have many sales lines. Revenue and other sales measures add up all of a customer's lines, and the customer's own values (like credit limit) are never repeated.

| Measure | Reads from | Counted |
|---|---|---|
| `customers`, `total_credit_limit` | `customers` (the source) | once per customer |
| `net_revenue`, `buying_customers` | `sales` (the join) | over all of that customer's lines |
"""),
("run", "./_resources/config"),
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
    expr: SUM(sales.net_amount) FILTER (WHERE sales.status <> 'Cancelled')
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
**Remember**
* Pick the `source` from what the question is about: order lines for sales questions, customers for customer questions.
* Columns from a `one_to_many` join can't be **fields**: group by the source's own columns (channel, region, tier).
* For the usual many-to-one joins, test in CI that the key is **unique** on the joined side.
"""),
]
