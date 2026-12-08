NAME = "P4"

CELLS = [
("md", r"""
# Balances can't be added up over time
**The question:** *"How much did customers owe us at the end of 2025?"*

**The trap:** `receivables_snapshots` holds the **open balance at each month-end**. A balance is a stock, not a flow: you can add it across customers, but adding it across months counts the same money twelve times.

{{img:03_semiadditive}}

**The fix:** `semiadditive: last` on the window: grouped by year (or quarter), the measure returns the **last** snapshot instead of the sum.
"""),
("run", "../00_Config"),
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
`naive_sum_wrong` is the trap; `closing_receivables` is the answer Finance expects. Use `semiadditive: last` for anything measured as "as of a date": stock on hand, open orders, headcount, account balances.
"""),
]
