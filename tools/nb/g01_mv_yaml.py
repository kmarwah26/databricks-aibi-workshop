NAME = "guides/G01_MV_YAML_Reference_and_Authoring"

CELLS = [
("md", """
# G01 · YAML essentials
Every metric view has the same YAML shape:

{{img:01_mv_anatomy}}

The view below shows the display formats dashboards and Genie pick up (currency, percentage, number, date).
"""),
("run", "../00_Config"),
("py", r'''
FORMAT_GALLERY_YAML = f"""
version: 1.1
comment: "Format gallery (Deep Dive Part 1)."
source: {FQ_PLAIN}.sales
filter: status <> 'Cancelled'
fields:
  - name: order_month
    expr: DATE_TRUNC('MONTH', order_date)
    display_name: Order month
    format:
      type: date
      date_format: locale_long_month
measures:
  - name: net_revenue_brl
    expr: SUM(net_amount)
    display_name: Net revenue (BRL, compact)
    format:
      type: currency
      currency_code: BRL
      abbreviation: compact
  - name: cases_sold
    expr: SUM(quantity_cases)
    display_name: Cases (number)
    format:
      type: number
      decimal_places:
        type: exact
        places: 0
  - name: discount_rate
    expr: 1 - SUM(net_amount) / SUM(gross_amount)
    display_name: Discount rate (percentage)
    format:
      type: percentage
      decimal_places:
        type: exact
        places: 1
"""
create_metric_view("g01_format_gallery", FORMAT_GALLERY_YAML)
'''),
("sql", """
SELECT order_month, MEASURE(net_revenue_brl), MEASURE(cases_sold), MEASURE(discount_rate)
FROM IDENTIFIER(g01_format_gallery_mv)
WHERE order_month >= DATE'2026-07-01'
GROUP BY ALL ORDER BY order_month
"""),
("md", """
Formats change how dashboards, Genie and Catalog Explorer **display** values. SQL in a notebook still returns raw numbers.

### The most common YAML mistake: an unquoted colon
`comment: Grain: one row per line` breaks the parser. Quote any value that contains `: `.
"""),
("py", r'''
BAD = f"""
version: 1.1
comment: Grain: one order line
source: {FQ_PLAIN}.sales
measures:
  - name: net_revenue
    expr: SUM(net_amount)
"""
try:
    create_metric_view("g01_bad", BAD)
except Exception as e:
    print("❌ expected error:", str(e).splitlines()[0][:200])
create_metric_view("g01_bad", BAD.replace("comment: Grain: one order line", 'comment: "Grain: one order line"'))
spark.sql(f"DROP VIEW IF EXISTS {mvq('g01_bad')}")
'''),
("md", """
* Quote values containing `: `. Use `source: >-` for multi-line SQL. Spaces only, no tabs.
* Use `snake_case` names and put the friendly label in `display_name`.

Inspect any metric view's definition with `SHOW CREATE TABLE`:
"""),
("sql", "SHOW CREATE TABLE IDENTIFIER(sales_mv)"),
]
