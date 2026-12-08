NAME = "P3"

CELLS = [
("md", r"""
# Time comparisons that survive a filter
**The question:** *"For each month of 2026: revenue, the same month last year, and year-to-date."*

**The trap:** in plain SQL you'd filter to 2026 and then use `LAG()` or a self-join for last year. But the `WHERE` has already removed 2025, so there is nothing to compare with, and YTD needs a reset every January.

**The fix:** a `window` block on the measure. Windows are evaluated **before** the `WHERE`, so the comparison period is always available, whatever the user filters.

{{img:01_window_ranges}}
"""),
("run", "../00_Config"),
("py", r'''
COOKBOOK_YAML = f"""
version: 1.1
comment: "Window-measure cookbook (Deep Dive, pitfall 3)."
source: {FQ_PLAIN}.sales
filter: status <> 'Cancelled'
fields:
  - name: order_month
    expr: DATE_TRUNC('MONTH', order_date)
  - name: order_year
    expr: DATE_TRUNC('YEAR', order_month)
measures:
  - name: rev
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: current
  - name: rev_prev_month
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: trailing 1 month
  - name: mom_pct
    expr: (MEASURE(rev) - MEASURE(rev_prev_month)) / MEASURE(rev_prev_month) * 100
  - name: rev_last_year
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: current
        offset: -12 month
  - name: yoy_pct
    expr: (MEASURE(rev) - MEASURE(rev_last_year)) / MEASURE(rev_last_year) * 100
  - name: rev_rolling_3m
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: trailing 3 month inclusive
  - name: rev_ytd
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: cumulative
      - order: order_year
        range: current
"""
create_metric_view("g03_time_cookbook", COOKBOOK_YAML)
'''),
("sql", r"""
-- See it: a hand-written LAG after the filter has nothing to look back at; the window measure does
WITH m AS (
  SELECT order_month, MEASURE(rev) AS rev, MEASURE(rev_last_year) AS rev_ly_window
  FROM IDENTIFIER(g03_time_cookbook_mv)
  WHERE order_month BETWEEN DATE'2026-01-01' AND DATE'2026-06-01'
  GROUP BY ALL)
SELECT order_month, rev, LAG(rev, 12) OVER (ORDER BY order_month) AS rev_ly_hand_written, rev_ly_window
FROM m ORDER BY order_month
"""),
("md", r"""
The full cookbook: month-over-month, year-over-year, rolling 3 months and YTD, all from one view.
"""),
("sql", r"""
SELECT order_month, MEASURE(rev) AS net_revenue, ROUND(MEASURE(mom_pct), 1) AS mom_pct, ROUND(MEASURE(yoy_pct), 1) AS yoy_pct,
       MEASURE(rev_rolling_3m) AS rolling_3m, MEASURE(rev_ytd) AS ytd
FROM IDENTIFIER(g03_time_cookbook_mv)
WHERE order_month BETWEEN DATE'2026-01-01' AND DATE'2026-07-01'
GROUP BY ALL ORDER BY order_month
"""),
("md", r"""
* `trailing N` excludes the current period; add `inclusive` for "last N including this one".
* Derive year (and quarter) **from the order field** (`DATE_TRUNC('YEAR', order_month)`), so YTD resets correctly.
"""),
]
