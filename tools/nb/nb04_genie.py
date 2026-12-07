NAME = "04_Genie_Self_Service"

CELLS = [
("md", """
# Module 3 · Self-service with Genie
Build two **Genie Agents** on the certified metric views from module 1, then measure how accurate they are.

| Genie Agent | For | Data |
|---|---|---|
| **Commercial Performance** | Sales & category managers | `sales_metrics`, `sales_trends`, `plan_vs_actual_metrics`, `top_customers()` |
| **Supply Chain Ops** | DC & logistics managers | `fulfillment_metrics` |
"""),
("run", "./00_Config"),
("md", """
---
## 1. Where Genie fits
{{img:03_genie_fit}}

* Good fit: one domain, one audience, recurring but varied questions on **curated** data.
* Hand off to an analyst for new data, causal "why" questions, forecasts and audited numbers.
"""),
("md", """
---
## 2. Give Genie the right context
{{img:03_genie_context}}

* **Metric views** carry the joins, filters, formulas and synonyms, so Genie doesn't have to guess them.
* **Descriptions and keys** in Unity Catalog help Genie and everyone else.
* **Instructions, example SQL and trusted functions** cover business rules and exact recipes.

The next cell adds column descriptions and primary/foreign keys.
"""),
("py", r'''
COLUMN_COMMENTS = {
    "sales": {"net_amount": "Line value after discounts in BRL. Net revenue = SUM(net_amount) excluding cancelled lines.",
              "status": "Delivered, Shipped, Open or Cancelled. Cancelled lines are not sales.",
              "promised_date": "Delivery date promised to the customer."},
    "customers": {"channel": "Supermarket, Convenience Store, Bar & Restaurant, Cash & Carry or Pharmacy.",
                  "region": "Sudeste, Sul, Nordeste, Centro-Oeste or Norte."},
    "products": {"supplier": "AB InBev, PepsiCo or Mondelez."},
}
for table, cols in COLUMN_COMMENTS.items():
    for col, comment in cols.items():
        spark.sql(f"ALTER TABLE {FQ}.{table} ALTER COLUMN {col} COMMENT '{comment}'")

for table, key in [("customers", "customer_key"), ("products", "product_key")]:
    spark.sql(f"ALTER TABLE {FQ}.{table} ALTER COLUMN {key} SET NOT NULL")
    spark.sql(f"ALTER TABLE {FQ}.{table} DROP CONSTRAINT IF EXISTS {table}_pk")
    spark.sql(f"ALTER TABLE {FQ}.{table} ADD CONSTRAINT {table}_pk PRIMARY KEY ({key})")
for col, ref in [("customer_key", "customers"), ("product_key", "products")]:
    spark.sql(f"ALTER TABLE {FQ}.sales DROP CONSTRAINT IF EXISTS sales_{ref}_fk")
    spark.sql(f"ALTER TABLE {FQ}.sales ADD CONSTRAINT sales_{ref}_fk FOREIGN KEY ({col}) REFERENCES {FQ}.{ref} ({col})")
print("✅ descriptions and keys added")
'''),
("md", """
### A trends view for time questions
Sales managers ask "how are we doing vs. last year?" all the time. Rather than leaving Genie to write window SQL, give it a metric view with the comparisons pre-defined. A `window` block on a measure gives *previous month*, *same month last year* or *year to date* without writing window SQL.

{{img:01_window_ranges}}
"""),
("py", r'''
TRENDS_YAML = f"""
version: 1.1
comment: "Monthly net revenue trends."
source: {FQ_PLAIN}.sales
filter: status <> 'Cancelled'
fields:
  - name: order_month
    expr: DATE_TRUNC('MONTH', order_date)
  - name: order_year
    expr: DATE_TRUNC('YEAR', order_month)
measures:
  - name: net_revenue
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: current
  - name: revenue_prior_month
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: trailing 1 month
  - name: revenue_same_month_ly
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: current
        offset: -12 month
  - name: revenue_ytd
    expr: SUM(net_amount)
    window:
      - order: order_month
        range: cumulative
      - order: order_year
        range: current
  - name: yoy_growth_pct
    expr: (MEASURE(net_revenue) - MEASURE(revenue_same_month_ly)) / MEASURE(revenue_same_month_ly) * 100
"""
create_metric_view("sales_trends", TRENDS_YAML)
'''),
("sql", """
-- The World Cup (Jun-Jul 2026) shows up in year-over-year growth
SELECT order_month, MEASURE(net_revenue) AS net_revenue, MEASURE(revenue_prior_month) AS prior_month,
       MEASURE(revenue_same_month_ly) AS same_month_ly, ROUND(MEASURE(yoy_growth_pct), 1) AS yoy_pct, MEASURE(revenue_ytd) AS ytd
FROM IDENTIFIER(sales_trends_mv)
WHERE order_month BETWEEN DATE'2026-04-01' AND DATE'2026-09-01'
GROUP BY ALL ORDER BY order_month
"""),
("md", """
### A trusted function for an exact recipe
"Top customers" means **ranked by gross margin**, with at least 3 orders. When Genie answers with this function, the answer is marked as coming from a trusted asset.
"""),
("py", r'''
spark.sql(f"""
CREATE OR REPLACE FUNCTION {FQ}.top_customers(p_region STRING, p_year INT, p_limit INT)
RETURNS TABLE (customer_name STRING, channel STRING, city STRING, net_revenue DOUBLE, gross_margin DOUBLE)
COMMENT 'Top customers by gross margin (BRL) for a region and year, at least 3 orders, cancelled orders excluded. Use for top / best / most profitable customer questions. p_region: Sudeste, Sul, Nordeste, Centro-Oeste, Norte.'
RETURN
  SELECT customer_name, channel, city, net_revenue, gross_margin FROM (
    SELECT c.customer_name, c.channel, c.city,
           CAST(SUM(s.net_amount) AS DOUBLE) AS net_revenue,
           CAST(SUM(s.net_amount - s.cost_amount) AS DOUBLE) AS gross_margin,
           ROW_NUMBER() OVER (ORDER BY SUM(s.net_amount - s.cost_amount) DESC) AS rn
    FROM {FQ}.sales s JOIN {FQ}.customers c ON s.customer_key = c.customer_key
    WHERE lower(c.region) = lower(p_region) AND year(s.order_date) = p_year AND s.status <> 'Cancelled'
    GROUP BY c.customer_name, c.channel, c.city
    HAVING COUNT(DISTINCT s.order_key) >= 3)
  WHERE rn <= p_limit
""")
display(spark.sql(f"SELECT * FROM {FQ}.top_customers('Nordeste', 2025, 5)"))
'''),
("md", """
### Create the two Genie Agents
Everything you can set in the Genie UI can also be sent to the API as JSON: data, instructions, example SQL, functions, filters, sample questions and benchmarks. The next cell creates both agents, or updates them if they already exist.
"""),
("py", r'''
import json


def ids(items, key="id"):
    return sorted(items, key=lambda x: x[key])


SALES_AGENT = {
    "title": f"Commercial Performance ({USER.split('@')[0]})",
    "description": ("Net revenue, gross margin, cases, active customers, AOV and plan vs. actual for Distribuidora Brasil "
                    "by supplier, brand, category, channel, region and month (Jan 2023 - Nov 2026, BRL)."),
    "metric_views": [(f"{mv('sales_metrics')}", "Certified sales KPIs: net revenue, gross margin %, cases, orders, active customers, AOV, discount."),
                     (f"{mv('sales_trends')}", "Monthly net revenue with prior month, same month last year, YoY % and YTD."),
                     (f"{mv('plan_vs_actual_metrics')}", "Plan vs. actual net revenue by region and month: target, attainment, gap.")],
    "functions": [f"{FQ_PLAIN}.top_customers"],
    "sample_questions": ["Net revenue by supplier this year", "Which region is furthest behind target in 2026?",
                         "Top 5 customers by margin in the Nordeste in 2025"],
    "instructions": f"""- "Revenue", "sales", "vendas", "faturamento" or "receita" = MEASURE(net_revenue) in {mv_name('sales_metrics')}.
- "Margin" / "margem" = MEASURE(gross_margin_pct). "Positivacao" / "active customers" = MEASURE(active_customers). "Ticket medio" = MEASURE(avg_order_value).
- Suppliers are exactly 'AB InBev', 'PepsiCo', 'Mondelez'. Regions are exactly 'Sudeste', 'Sul', 'Nordeste', 'Centro-Oeste', 'Norte'. Filter with =.
- Month-over-month, year-over-year and YTD questions: use {mv_name('sales_trends')}.
- Targets, plan, meta or attainment: use {mv_name('plan_vs_actual_metrics')}. Targets exist only per region and month.
- Top / best / most profitable customers: call the top_customers function.
- Data ends in November 2026. Show money in BRL without decimals and percentages with one decimal.""",
    "examples": [
        ("Net revenue by supplier for a year",
         f"SELECT supplier, MEASURE(net_revenue) AS net_revenue FROM {mv('sales_metrics')} WHERE order_year = :year GROUP BY ALL ORDER BY net_revenue DESC"),
        ("Target attainment by region for a year",
         f"SELECT region, MEASURE(attainment) AS attainment FROM {mv('plan_vs_actual_metrics')} WHERE year = :year GROUP BY ALL ORDER BY attainment"),
    ],
    "benchmarks": [
        ("What was net revenue in 2025?",
         f"SELECT MEASURE(net_revenue) FROM {mv('sales_metrics')} WHERE order_year = 2025"),
        ("Qual foi o faturamento em 2025?",
         f"SELECT MEASURE(net_revenue) FROM {mv('sales_metrics')} WHERE order_year = 2025"),
        ("Which supplier had the highest gross margin % in 2025?",
         f"SELECT supplier, MEASURE(gross_margin_pct) AS gm FROM {mv('sales_metrics')} WHERE order_year = 2025 GROUP BY ALL ORDER BY gm DESC LIMIT 1"),
        ("Net revenue by channel for AB InBev in 2026",
         f"SELECT channel, MEASURE(net_revenue) FROM {mv('sales_metrics')} WHERE supplier = 'AB InBev' AND order_year = 2026 GROUP BY ALL"),
        ("What was target attainment for the Nordeste in Q1 2026?",
         f"SELECT MEASURE(attainment) FROM {mv('plan_vs_actual_metrics')} WHERE region = 'Nordeste' AND quarter = '2026-Q1'"),
        ("Year-over-year net revenue growth in June 2026",
         f"SELECT MEASURE(yoy_growth_pct) FROM {mv('sales_trends')} WHERE order_month = DATE'2026-06-01'"),
    ],
}

SUPPLY_AGENT = {
    "title": f"Supply Chain Ops ({USER.split('@')[0]})",
    "description": "OTIF, fill rate, late deliveries, lead time and returns by distribution center, carrier, supplier, region and month.",
    "metric_views": [(f"{mv('fulfillment_metrics')}", "Certified fulfilment KPIs on delivered order lines.")],
    "functions": [],
    "sample_questions": ["Which distribution center has the worst OTIF this year?", "Late delivery rate by carrier in 2026"],
    "instructions": f"""- "OTIF" = MEASURE(otif_rate). "Late" / "atraso" = MEASURE(late_rate). "Fill rate" = MEASURE(fill_rate). "Returns" = MEASURE(return_rate).
- Distribution centers are exactly: CD Jundiai, CD Contagem, CD Duque de Caxias, CD Curitiba, CD Recife, CD Goiania, CD Manaus.
- Carriers are exactly: Frota Propria, Braspress, JSL Logistica, Jadlog. Filter with =, never LIKE.
- Use delivery_month / delivery_year for time. Show rates as percentages with one decimal.""",
    "examples": [
        ("OTIF by distribution center for a year",
         f"SELECT distribution_center, MEASURE(otif_rate) AS otif FROM {mv('fulfillment_metrics')} WHERE delivery_year = :year GROUP BY ALL ORDER BY otif"),
    ],
    "benchmarks": [
        ("What was OTIF in 2025?",
         f"SELECT MEASURE(otif_rate) FROM {mv('fulfillment_metrics')} WHERE delivery_year = 2025"),
        ("Which distribution center had the highest late delivery rate in 2026?",
         f"SELECT distribution_center, MEASURE(late_rate) AS late FROM {mv('fulfillment_metrics')} WHERE delivery_year = 2026 GROUP BY ALL ORDER BY late DESC LIMIT 1"),
        ("Late delivery rate for Jadlog in 2025",
         f"SELECT MEASURE(late_rate) FROM {mv('fulfillment_metrics')} WHERE carrier = 'Jadlog' AND delivery_year = 2025"),
    ],
}


def serialize(a):
    return {
        "version": 2,
        "config": {"sample_questions": ids([{"id": hex_id(), "question": [q]} for q in a["sample_questions"]])},
        "data_sources": {"metric_views": ids([{"identifier": i, "description": [d]} for i, d in a["metric_views"]], "identifier")},
        "instructions": {
            "text_instructions": [{"id": hex_id(), "content": [a["instructions"]]}],
            "example_question_sqls": ids([{"id": hex_id(), "question": [q], "sql": [s]} for q, s in a["examples"]]),
            "sql_functions": ids([{"id": hex_id(), "identifier": f} for f in a["functions"]]),
        },
        "benchmarks": {"questions": ids([{"id": hex_id(), "question": [q], "answer": [{"format": "SQL", "content": [s]}]}
                                         for q, s in a["benchmarks"]])},
    }


def upsert_agent(cfg_key, a):
    body = {"title": a["title"], "description": a["description"], "warehouse_id": WAREHOUSE_ID,
            "serialized_space": json.dumps(serialize(a))}
    space_id = CFG.get(cfg_key)
    try:
        api("PATCH", f"/api/2.0/genie/spaces/{space_id}", body=body)
    except Exception:
        space_id = api("POST", "/api/2.0/genie/spaces", body={**body, "parent_path": f"/Workspace/Users/{USER}"})["space_id"]
        save_config(**{cfg_key: space_id})
    print(f"✅ {a['title']}  →  {w.config.host}/genie/rooms/{space_id}")
    return space_id


SALES_ID = upsert_agent("genie_sales_agent_id", SALES_AGENT)
SUPPLY_ID = upsert_agent("genie_supply_agent_id", SUPPLY_AGENT)
'''),
("md", """
👉 **Open both agents** (links above). Look at the *Data*, *Instructions* and *Benchmarks* tabs, then ask a few questions in English and Portuguese.
"""),
("md", """
---
## 3. Measure accuracy
{{img:03_genie_loop}}

* **Benchmarks** are test questions with a known-correct SQL answer. Genie doesn't learn from them.
* When an answer is wrong, **fix the context** (instructions, synonyms, examples), not the question. Then re-run.

The next cell asks every benchmark question through the Genie API and compares Genie's result with the expected one.
"""),
("py", r'''
import time


def ask(space_id, question):
    m = api("POST", f"/api/2.0/genie/spaces/{space_id}/start-conversation", body={"content": question})
    for _ in range(60):
        g = api("GET", f"/api/2.0/genie/spaces/{space_id}/conversations/{m['conversation_id']}/messages/{m['message_id']}")
        if g.get("status") in ("COMPLETED", "FAILED", "CANCELLED"):
            return g
        time.sleep(3)
    return {}


def numbers(df):
    out = []
    for r in df.collect():
        row = []
        for v in r:
            try:
                row.append(float(v))
            except (TypeError, ValueError):
                pass
        out.append(row)
    return out


def same(genie_sql, gold_sql):
    close = lambda a, b: any(abs(x - y) <= 0.005 * max(abs(x), abs(y), 1e-9) for x, y in [(a, b), (a * 100, b), (a, b * 100)])
    g, e = numbers(spark.sql(genie_sql)), numbers(spark.sql(gold_sql))
    return len(g) == len(e) and all(any(all(any(close(x, y) for y in gr) for x in er) for gr in g) for er in e)


results = []
for name, sid, agent in [("Commercial Performance", SALES_ID, SALES_AGENT), ("Supply Chain Ops", SUPPLY_ID, SUPPLY_AGENT)]:
    for question, gold in agent["benchmarks"]:
        g = ask(sid, question)
        genie_sql = next((a["query"]["query"] for a in g.get("attachments", []) if "query" in a), None)
        ok = bool(genie_sql) and same(genie_sql, gold)
        results.append((name, question, "✅" if ok else "🔍 review", genie_sql))
display(spark.createDataFrame(results, "agent STRING, question STRING, result STRING, genie_sql STRING"))
print(f"Accuracy: {sum(r[2] == '✅' for r in results)}/{len(results)}")
'''),
("md", """
---
## 4. Run it in production
* **Permissions:** users need `CAN RUN` on the agent and `SELECT` on the metric views. Row filters and masks apply per user.
* **Feedback:** users rate answers. Review the 👎 answers weekly in the agent's *Monitoring* tab, fix the context and add a benchmark.
* **Ownership:** one domain analyst owns each agent's instructions and benchmarks.

📚 [Genie Agents](https://docs.databricks.com/aws/en/genie-agents/concepts) · [Benchmarks](https://docs.databricks.com/aws/en/genie-agents/monitor) · [Genie API](https://docs.databricks.com/aws/en/genie/conversation-api)

➡️ Next: **`05_Databricks_Apps`**
"""),
]
