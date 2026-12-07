NAME = "guides/G12_MV_Power_BI_Publishing"

CELLS = [
("md", """
# G12 · Power BI-ready metric views (Beta)
{{img:01_powerbi}}

* Publish from Catalog Explorer: *Publish → Publish to Power BI*. Automate it with a Power BI task in a Lakeflow Job. A workspace admin enables the preview first.
* **Every column a measure reads must also be a field.** Power BI translates measures into DAX over the model's columns.
* Dropped measures: two windows (YTD), `MEASURE()` over another metric view, parameters, and nested join paths. Use DirectQuery so Unity Catalog permissions apply.
"""),
("run", "../00_Config"),
("md", "`pbi_check` lints a view against these rules. `sales_metrics` reads `net_amount`, `cost_amount` and so on without exposing them as fields:"),
("py", r'''
pbi_check("sales_metrics");
'''),
("md", "### A Power BI-ready companion: measure inputs exposed as fields"),
("py", r'''
SALES_PBI_YAML = f"""
version: 1.1
comment: "Power BI-ready companion of sales_metrics: same definitions, measure inputs exposed as fields."
source: {FQ_PLAIN}.sales
filter: status <> 'Cancelled'
joins:
  - name: customer
    source: {FQ_PLAIN}.customers
    on: source.customer_key = customer.customer_key
  - name: product
    source: {FQ_PLAIN}.products
    on: source.product_key = product.product_key
fields:
  - name: order_month
    expr: DATE_TRUNC('MONTH', source.order_date)
  - name: order_year
    expr: YEAR(source.order_date)
  - name: supplier
    expr: product.supplier
  - name: brand
    expr: product.brand
  - name: category
    expr: product.category
  - name: channel
    expr: customer.channel
  - name: region
    expr: customer.region
  # measure inputs (required for Power BI)
  - name: net_amount
    expr: source.net_amount
  - name: gross_amount
    expr: source.gross_amount
  - name: cost_amount
    expr: source.cost_amount
  - name: quantity_cases
    expr: source.quantity_cases
  - name: order_key
    expr: source.order_key
  - name: customer_key
    expr: source.customer_key
measures:
  - name: net_revenue
    expr: SUM(net_amount)
    format:
      type: currency
      currency_code: BRL
  - name: cogs
    expr: SUM(cost_amount)
  - name: gross_sales
    expr: SUM(gross_amount)
  - name: cases_sold
    expr: SUM(quantity_cases)
  - name: order_count
    expr: COUNT(DISTINCT order_key)
  - name: active_customers
    expr: COUNT(DISTINCT customer_key)
  - name: gross_margin_pct
    expr: (MEASURE(net_revenue) - MEASURE(cogs)) / MEASURE(net_revenue)
    format:
      type: percentage
  - name: discount_rate
    expr: 1 - MEASURE(net_revenue) / MEASURE(gross_sales)
  - name: revenue_prior_month
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: trailing 1 month
  - name: revenue_same_month_ly
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: current
        offset: -12 month
"""
create_metric_view("sales_metrics_pbi", SALES_PBI_YAML)
pbi_check("sales_metrics_pbi");
'''),
("md", "Reconcile it with the certified view before publishing:"),
("sql", """
SELECT a.supplier, a.net_revenue AS certified, b.net_revenue AS power_bi_ready, a.net_revenue = b.net_revenue AS matches
FROM (SELECT supplier, MEASURE(net_revenue) AS net_revenue FROM IDENTIFIER(sales_mv) WHERE order_year = 2025 GROUP BY ALL) a
JOIN (SELECT supplier, MEASURE(net_revenue) AS net_revenue FROM IDENTIFIER(sales_pbi_mv) WHERE order_year = 2025 GROUP BY ALL) b
  USING (supplier)
ORDER BY a.supplier
"""),
]
