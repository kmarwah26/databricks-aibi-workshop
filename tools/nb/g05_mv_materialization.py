NAME = "guides/G05_MV_Materialization_and_Performance"

CELLS = [
("md", r"""
# G05 · Materialization and performance
Add a `materialization` block and Databricks keeps pre-aggregated copies fresh with a managed pipeline. Matching queries are rewritten to use them automatically.
* Use it for heavy sources or dashboards that repeat the same groupings. Try clustering the source table first.
* Not allowed with row filters, column masks, `current_user()` or parameters. Queries serve the last refresh (`mode: relaxed`).
* Tested on DBSQL 2026.46: **atomic** measures (`net_revenue`, `cogs`) were served from the aggregated copy. **Composed** measures (`gross_margin_pct`) were not, even when listed.

```yaml
materialization:
  schedule: every 6 hours
  mode: relaxed
  materialized_views:
    - name: monthly_supplier_region
      type: aggregated
      dimensions: [order_month, supplier, region]
      measures: [net_revenue, cogs, cases_sold]
```
Add this block to the YAML of `sales_metrics` and re-run `create_metric_view`. Refresh manually with `REFRESH MATERIALIZED VIEW <metric_view>`.

* **Check it's used:** run `EXPLAIN EXTENDED` on the query; `__materialization` in the plan means it was served from the pre-aggregated copy.
* **Cheaper first step:** Liquid Clustering on the columns you filter by most (`ALTER TABLE sales CLUSTER BY (order_date)`) lets every metric-view query skip files.
"""),
]
