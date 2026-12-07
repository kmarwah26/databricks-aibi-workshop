NAME = "guides/G12_MV_Power_BI_Publishing"

CELLS = [
("md", r"""
# G12 · Power BI-ready metric views (Beta)
{{img:01_powerbi}}

* Publish from Catalog Explorer: *Publish → Publish to Power BI*. Automate it with a Power BI task in a Lakeflow Job. A workspace admin enables the preview first.
* **Every column a measure reads must also be a field.** Power BI translates measures into DAX over the model's columns.
* Dropped measures: two windows (YTD), `MEASURE()` over another metric view, parameters, and nested join paths. Use DirectQuery so Unity Catalog permissions apply.
"""),
("run", "../00_Config"),
("md", r"""
`pbi_check` lints a view against these rules. `sales_metrics` reads `net_amount`, `cost_amount` and so on without exposing them as fields, so its measures would be dropped:
"""),
("py", r'''
pbi_check("sales_metrics");
'''),
("md", r"""
**The fix:** publish a Power BI-ready companion with the same `source`, `filter` and joins, add every measure input as a field (`net_amount`, `cost_amount`, `quantity_cases`, `order_key`, `customer_key`), keep only single-window measures, and reconcile it against the certified view before publishing.
"""),
]
