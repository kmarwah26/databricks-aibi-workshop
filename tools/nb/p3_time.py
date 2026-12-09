NAME = "P3"

CELLS = [
("md", r"""
# Time comparisons: use window measures
**When:** questions like *"How is 2026 going, month by month, compared with last year? And where are we year to date?"*

**Why:** when a user filters to 2026, a comparison written in plain SQL (`LAG()`, a self-join) has nothing to look back at: the filter has already removed 2025. A **`window`** on the measure is evaluated **before** the filter, so last year, last month and year to date are always available.

{{img:01_window_ranges}}

**How:** one view with every comparison you'll need:

| Measure | `window` | Gives |
|---|---|---|
| `rev` | `range: current` | This month |
| `rev_prev_month` | `range: trailing 1 month` | Last month |
| `rev_last_year` | `range: current` + `offset: -12 month` | Same month last year |
| `rev_rolling_3m` | `range: trailing 3 month inclusive` | Last 3 months, including this one |
| `rev_ytd` | `cumulative` by month, `current` by year | Year to date, reset every January |
"""),
("run", "./_resources/config"),
("py", r'''
COOKBOOK_YAML = f"""
version: 1.1
comment: "Window-measure cookbook (best practices: time comparisons)."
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
-- Filtered to 2026, yet last year and year to date are still there
SELECT order_month, MEASURE(rev) AS net_revenue, MEASURE(rev_last_year) AS same_month_last_year,
       ROUND(MEASURE(yoy_pct), 1) AS yoy_pct, ROUND(MEASURE(mom_pct), 1) AS mom_pct,
       MEASURE(rev_rolling_3m) AS rolling_3m, MEASURE(rev_ytd) AS ytd
FROM IDENTIFIER(g03_time_cookbook_mv)
WHERE order_month BETWEEN DATE'2026-01-01' AND DATE'2026-07-01'
GROUP BY ALL ORDER BY order_month
"""),
("md", r"""
**Remember**
* `trailing N` excludes the current period; add `inclusive` for "last N including this one".
* Derive the year **from the window's order field** (`DATE_TRUNC('YEAR', order_month)`), so year to date resets correctly.
"""),
]
