NAME = "P6"

CELLS = [
("md", r"""
# Performance: cluster the source table first
**When:** dashboards or Genie answers get slow as the data grows.

**Why:** a metric view stores no data. Every tile, Genie answer and app request becomes a query on the **source table**, so the view is exactly as fast as that table. A Delta table is stored as many files, and a query is fast when it can **skip** the files that can't hold the rows it needs. That only works if similar rows are stored together, like a filing cabinet sorted by date.

**How:**
1. **Cluster the source table** on the columns people filter by most, usually the date plus one or two others such as `region` (up to four). It's free and speeds up every metric view on that table.
2. **Materialize** only the heavy, repeated groupings that are still slow. You did this for `sales_metrics` in §6 of `02_Metric_Views`.

`CLUSTER BY` tells Delta which columns to keep together (liquid clustering). `OPTIMIZE` rewrites the existing files in that order; new data is clustered as it arrives.
"""),
("run", "../00_Config"),
("sql", r"""
ALTER TABLE sales CLUSTER BY (order_date);
OPTIMIZE sales;
DESCRIBE DETAIL sales;
"""),
("md", r"""
**Check it:** `clusteringColumns` shows `order_date`. Nothing in the metric view or the dashboard had to change.

The workshop table is small (tens of MB, very few files), so the difference won't show here. On a production table of hundreds of GB in thousands of files, a date filter now reads only the matching files.
"""),
]
