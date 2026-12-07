NAME = "guides/G03_MV_Window_Measures_Cookbook"

CELLS = [
("md", r"""
# G03 · Window measures and balances
A `window` block on a measure sets the **order** field, the **range** of periods to include, and optionally an **offset**. It covers month-over-month, year-over-year, rolling and year-to-date without window SQL.

{{img:01_window_ranges}}
"""),
("run", "../00_Config"),
("py", r'''
COOKBOOK_YAML = f"""
version: 1.1
comment: "Window-measure cookbook (Deep Dive Part 3)."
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
SELECT order_month, MEASURE(rev) AS net_revenue, ROUND(MEASURE(mom_pct), 1) AS mom_pct, ROUND(MEASURE(yoy_pct), 1) AS yoy_pct,
       MEASURE(rev_rolling_3m) AS rolling_3m, MEASURE(rev_ytd) AS ytd
FROM IDENTIFIER(g03_time_cookbook_mv)
WHERE order_month BETWEEN DATE'2026-01-01' AND DATE'2026-07-01'
GROUP BY ALL ORDER BY order_month
"""),
("md", r"""
* YTD resets every January. Windows are computed **before** the `WHERE`, so January still knows December.
* Other ranges work the same way: `cumulative` + quarter for QTD, `trailing 7 day inclusive` on a day field for rolling distinct counts.
"""),
("md", r"""
### Semi-additive measures: receivables balances
A balance can be summed across customers but **not across months**. `semiadditive: last` returns the last month in the period instead of a sum. Here it's applied to the Finance view `receivables_metrics`. `02b_Domains_and_Pages` tags it into your Finance domain if you build it first.
"""),
("py", r'''
RECEIVABLES_YAML = f"""
version: 1.1
comment: "Accounts receivable from month-end snapshots. Semi-additive over time. Owner: Finance."
source: {FQ_PLAIN}.receivables_snapshots
fields:
  - name: snapshot_date
    expr: snapshot_date
  - name: snapshot_year
    expr: YEAR(snapshot_date)
measures:
  - name: closing_receivables
    expr: SUM(open_receivables)
    window:
      - order: snapshot_date
        range: current
        semiadditive: last
  - name: closing_overdue
    expr: SUM(overdue_receivables)
    window:
      - order: snapshot_date
        range: current
        semiadditive: last
  - name: overdue_share
    expr: MEASURE(closing_overdue) / MEASURE(closing_receivables)
  - name: naive_sum_wrong
    expr: SUM(open_receivables)
"""
create_metric_view("receivables_metrics", RECEIVABLES_YAML)
'''),
("sql", r"""
-- Grouped by year: closing = the December (or last) snapshot; the naive sum adds up 12 balances
SELECT snapshot_year, MEASURE(closing_receivables) AS closing_receivables,
       ROUND(MEASURE(overdue_share) * 100, 1) AS overdue_pct, MEASURE(naive_sum_wrong) AS naive_sum_wrong
FROM IDENTIFIER(receivables_mv)
GROUP BY ALL ORDER BY snapshot_year
"""),
("md", r"""
* Derive month/quarter/year levels **from the order field** (`DATE_TRUNC('YEAR', order_month)`) so YTD and QTD stay linked.
* `trailing N` excludes the current period. Add `inclusive` for "last N including this one".
"""),
]
