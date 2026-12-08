NAME = "P6"

CELLS = [
("md", r"""
# Slow dashboards on large sources
**The question:** *"The Commercial Overview dashboard scans 2 million+ order lines on every filter click. Can it be faster?"*

**The trap:** reaching for pre-aggregated copies first. They add a refresh pipeline and come with restrictions; often the source just needs to be laid out better.

**The fix, in order:**
1. **Cluster the source** on the columns you filter by most: `ALTER TABLE sales CLUSTER BY (order_date)`. Every metric-view query then skips files.
2. **Materialize** only heavy, repeated groupings. Add a `materialization` block and Databricks keeps pre-aggregated copies fresh; matching queries are rewritten to use them automatically.

**Materialization limits:**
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
"""),
]
