NAME = "P4"

CELLS = [
("md", r"""
# Balances: take the last value, not the sum
**When:** anything measured "as of a date", such as *"How much did customers owe us at the end of 2025?"* Also stock on hand, open orders, headcount and account balances.

**Why:** `receivables_snapshots` is a photo of what each customer owes at every month-end. The same unpaid invoice appears in every photo until it's paid. You can add photos **across customers**, but adding them **across months** counts the same money again and again. A measure like this is **semi-additive**.

{{img:03_semiadditive}}

**How:** three lines on the measure tell the metric view it's a balance:

| YAML | Meaning |
|---|---|
| `order: snapshot_date` | This is the column that represents time |
| `range: current` | Each date's value is just that date's photo |
| `semiadditive: last` | When a group covers several dates (a quarter, a year), return the **last** date's value |
"""),
("run", "./_resources/config"),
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
"""
create_metric_view("receivables_metrics", RECEIVABLES_YAML)
'''),
("sql", r"""
-- Closing balance per year: the 31 Dec photo (30 Nov for 2026, the last month in the data)
SELECT snapshot_year,
       format_number(MEASURE(closing_receivables), 0) AS closing_receivables_brl,
       ROUND(MEASURE(overdue_share) * 100, 1)         AS overdue_pct
FROM IDENTIFIER(receivables_mv)
GROUP BY ALL ORDER BY snapshot_year
"""),
("md", r"""
**Remember:** dashboards and Genie now get the closing balance for any period without knowing the rule. It still adds up normally across customers, regions and channels.
"""),
]
