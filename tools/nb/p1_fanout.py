NAME = "P1"

CELLS = [
("md", r"""
# Fan-out: two facts at different grains
**The question:** *"What was the Northeast's target for March 2026, and how much did we sell against it?"*

**The trap:** targets are stored per **region × month**; sales per **order line**. The natural move is to add `sales_targets` as a join in the metric view. Each order line then picks up the full monthly target, so `SUM(target)` is multiplied by the number of lines. The query runs fine and the number is absurd, or worse, merely *plausible*.

{{img:03_fanout}}

**See it:** the view below makes exactly that mistake.
"""),
("run", "../00_Config"),
("py", r'''
FANOUT_YAML = f"""
version: 1.1
comment: "ANTI-PATTERN: targets joined onto sales lines. Do not use."
source: >-
  SELECT s.*, c.region, CAST(date_trunc('MONTH', s.order_date) AS DATE) AS month
  FROM {FQ_PLAIN}.sales s JOIN {FQ_PLAIN}.customers c ON s.customer_key = c.customer_key
  WHERE s.status <> 'Cancelled'
joins:
  - name: target
    source: {FQ_PLAIN}.sales_targets
    on: source.region = target.region AND source.month = target.target_month
fields:
  - name: region
    expr: source.region
  - name: month
    expr: source.month
measures:
  - name: target_wrong
    expr: SUM(target.target_net_revenue)
"""
create_metric_view("g02_fanout_wrong", FANOUT_YAML)
'''),
("sql", r"""
-- target_wrong vs. the real target from plan_vs_actual_metrics
SELECT w.region, MEASURE(w.target_wrong) AS target_wrong, p.target_right,
       ROUND(MEASURE(w.target_wrong) / p.target_right) AS inflation_factor
FROM IDENTIFIER(g02_fanout_wrong_mv) w
JOIN (SELECT region, MEASURE(target_revenue) AS target_right FROM IDENTIFIER(plan_vs_actual_mv)
      WHERE month = DATE'2026-03-01' GROUP BY ALL) p ON p.region = w.region
WHERE w.month = DATE'2026-03-01'
GROUP BY w.region, p.target_right
ORDER BY w.region
"""),
("md", r"""
The inflation factor equals the number of order lines in each region-month.

**The fix:** never join a coarser fact onto a finer one. Bring both facts to the **shared grain inside a SQL `source`** (sum sales to region × month, then join the targets). That's how `plan_vs_actual_metrics` is built in `02_Metric_Views`, and it returns the right target.

**Rule of thumb:** only add tables to `joins` when they have **one row per join key** (dimensions such as customers or products). Anything else is a second fact.
"""),
("py", r'''
spark.sql(f"DROP VIEW IF EXISTS {mvq('g02_fanout_wrong')}")   # remove the anti-pattern
'''),
]
