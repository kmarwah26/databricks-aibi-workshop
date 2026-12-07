NAME = "guides/G01_MV_YAML_Reference_and_Authoring"

CELLS = [
("md", r"""
# G01 · YAML essentials
Every metric view has the same YAML shape:

{{img:01_mv_anatomy}}

Display formats (`format:` with `currency`, `percentage`, `number`, `date`) change how dashboards, Genie and Catalog Explorer **show** values; SQL still returns raw numbers. See `sales_metrics` in `02_Metric_Views` for examples.

### The most common YAML mistake: an unquoted colon
`comment: Grain: one row per line` breaks the parser. Quote any value that contains `: `.
"""),
("run", "../00_Config"),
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
("md", r"""
* Quote values containing `: `. Use `source: >-` for multi-line SQL. Spaces only, no tabs.
* Use `snake_case` names and put the friendly label in `display_name`.

Inspect any metric view's definition with `SHOW CREATE TABLE`:
"""),
("sql", r"""
SHOW CREATE TABLE IDENTIFIER(sales_mv)
"""),
]
