NAME = "guides/G04_MV_Composability_Parameters_Wildcards"

CELLS = [
("md", """
# G04 · Composability, wildcards and parameters
* **Compose:** use a certified metric view as the `source` of another and reuse its measures with `MEASURE()`. Nothing is copied.
* **Wildcards:** import every field and measure of a source metric view with `source.*`.
* **Parameters:** typed inputs supplied at query time, for what-if scenarios.

{{img:01_semantic_layer}}
"""),
("run", "../00_Config"),
("md", """
### Reuse a metric view: an AB InBev supplier scorecard
A metric view can use **another metric view as its source**. Nothing is redefined.
"""),
("py", r'''
ABINBEV_YAML = f"""
version: 1.1
comment: "AB InBev scorecard, built on the certified sales_metrics."
source: {mv('sales_metrics')}
filter: supplier = 'AB InBev'
fields:
  - name: order_year
    expr: order_year
  - name: brand
    expr: brand
  - name: channel
    expr: channel
measures:
  - name: net_revenue
    expr: MEASURE(net_revenue)
  - name: gross_margin_pct
    expr: MEASURE(gross_margin_pct)
  - name: cases_sold
    expr: MEASURE(cases_sold)
"""
create_metric_view("abinbev_sales_metrics", ABINBEV_YAML)
'''),
("sql", """
SELECT brand, MEASURE(net_revenue) AS net_revenue, ROUND(MEASURE(gross_margin_pct) * 100, 1) AS gm_pct
FROM IDENTIFIER(abinbev_sales_mv)
WHERE order_year = 2026
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("py", r'''
EXEC_YAML = f"""
version: 1.1
comment: "Executive layer on the certified sales_metrics: on-trade vs. off-trade, 2025 onwards."
source: {mv('sales_metrics')}
filter: order_year >= 2025
fields:
  - name: order_year
    expr: order_year
  - name: trade
    expr: CASE WHEN channel = 'Bar & Restaurant' THEN 'On-trade' ELSE 'Off-trade' END
measures:
  - name: net_revenue
    expr: MEASURE(net_revenue)
  - name: gross_margin_pct
    expr: MEASURE(gross_margin_pct)
  - name: discount_investment
    expr: MEASURE(gross_sales) - MEASURE(net_revenue)
    display_name: Discount investment (BRL)
"""
create_metric_view("g04_exec_kpis", EXEC_YAML)
'''),
("sql", """
SELECT order_year, trade, MEASURE(net_revenue) AS net_revenue, ROUND(MEASURE(gross_margin_pct) * 100, 1) AS gm_pct,
       MEASURE(discount_investment) AS discount_investment
FROM IDENTIFIER(g04_exec_kpis_mv)
GROUP BY ALL ORDER BY order_year, trade
"""),
("md", """
### Wildcards: everything from `sales_metrics`, scoped to PepsiCo
"""),
("py", r'''
PEPSICO_YAML = f"""
version: 1.1
comment: "PepsiCo view: all certified fields and measures of sales_metrics, filtered to PepsiCo."
source: {mv('sales_metrics')}
filter: supplier = 'PepsiCo'
fields:
  - expr: source.*
measures:
  - expr: source.*
"""
create_metric_view("g04_pepsico_sales", PEPSICO_YAML)
'''),
("sql", """
SELECT category, MEASURE(net_revenue) AS net_revenue, ROUND(MEASURE(gross_margin_pct) * 100, 1) AS gm_pct
FROM IDENTIFIER(g04_pepsico_sales_mv)
WHERE order_year = 2026
GROUP BY ALL ORDER BY net_revenue DESC
"""),
("md", """
### Parameters: a price-increase scenario
Pass values as named arguments, using the metric view like a table function. Metric views with parameters can't be materialized.
"""),
("py", r'''
SCENARIO_YAML = f"""
version: 1.1
comment: "What-if scenarios: price increase and USD view."
source: {FQ_PLAIN}.sales
filter: status <> 'Cancelled'
parameters:
  - name: price_increase_pct
    data_type: double
    default: 0.0
  - name: usd_brl_rate
    data_type: double
    default: 5.4
fields:
  - name: order_year
    expr: YEAR(order_date)
measures:
  - name: net_revenue_scenario
    expr: SUM(net_amount) * (1 + price_increase_pct / 100)
  - name: margin_pct_scenario
    expr: (SUM(net_amount) * (1 + price_increase_pct / 100) - SUM(cost_amount)) / (SUM(net_amount) * (1 + price_increase_pct / 100))
  - name: net_revenue_usd
    expr: SUM(net_amount) / usd_brl_rate
"""
create_metric_view("g04_scenarios", SCENARIO_YAML)
'''),
("sql", """
SELECT 'today' AS scenario, MEASURE(net_revenue_scenario) AS net_revenue, ROUND(MEASURE(margin_pct_scenario) * 100, 1) AS gm_pct
FROM IDENTIFIER(g04_scenarios_mv) WHERE order_year = 2026
UNION ALL
SELECT '+4% price', MEASURE(net_revenue_scenario), ROUND(MEASURE(margin_pct_scenario) * 100, 1)
FROM IDENTIFIER(g04_scenarios_mv)(price_increase_pct => 4) WHERE order_year = 2026
"""),
]
