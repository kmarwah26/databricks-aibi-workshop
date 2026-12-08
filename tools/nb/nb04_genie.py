NAME = "03_Genie_Self_Service"

CELLS = [
("md", """
# Module 2 · Self-service with Genie
Build **one Genie Agent** on the certified metric views from `02_Metric_Views`, apply the best practices, then measure how accurate it is.

| Genie Agent | For | Data |
|---|---|---|
| **Distribuidora Brasil Analyst (<you>)** | Regional sales & supply managers | `sales_metrics`, `plan_vs_actual_metrics`, `fulfillment_metrics` (your `_<you>` views) + the trusted function `top_customers()` |
"""),
("run", "./00_Config"),
("md", """
---
## 1. Where Genie fits
{{img:03_genie_fit}}

* Good fit: one audience, recurring but varied questions on **curated** data.
* Hand off to an analyst for new data, causal "why" questions, forecasts and audited numbers.
"""),
("md", """
---
## 2. Best practices, and where this agent applies them
{{img:03_genie_context}}

| Best practice | In this agent |
|---|---|
| **Focused scope and audience** | One audience (regional sales & supply managers), one company, a clear title and description |
| **Curated data only** | Three **certified metric views**, no raw tables. Joins, filters and KPI formulas are already in the views, so Genie doesn't guess them |
| **Rich metadata where the data lives** | `comment`, `display_name` and `synonyms` from the metric view YAML in `02_Metric_Views` (`faturamento`, `margem`, `positivacao`…) |
| **Short, specific instructions** | Which view answers what, exact filter values, Portuguese → English region names, time defaults and number formats. Bullets, one rule each |
| **Example SQL for tricky patterns** | Parameterized queries (`:year`, `:region`, `:quarter`). When Genie reuses one, the answer is marked **Trusted** |
| **Trusted functions for exact recipes** | `top_customers()`: "top" means ranked by gross margin, with at least 3 orders |
| **Sample questions** | Shown to users on the agent's start screen |
| **Benchmarks** | Test questions with known-correct SQL, in English and Portuguese, covering every view and the function |
"""),
("md", """
### A trusted function for an exact recipe
"Top customers" means **ranked by gross margin**, with at least 3 orders. When Genie answers with this function, the answer is marked as coming from a trusted asset.
"""),
("py", r'''
require("sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics")
spark.sql(f"""
CREATE OR REPLACE FUNCTION {FQ}.top_customers(p_region STRING, p_year INT, p_limit INT)
RETURNS TABLE (customer_name STRING, channel STRING, city STRING, net_revenue DOUBLE, gross_margin DOUBLE)
COMMENT 'Top customers by gross margin (BRL) for a region and year, at least 3 orders, cancelled orders excluded. Use for top / best / most profitable customer questions. p_region: Southeast, South, Northeast, Central-West or North.'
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
display(spark.sql(f"SELECT * FROM {FQ}.top_customers('Northeast', 2025, 5)"))
'''),
("md", """
### Create the Genie Agent
Everything you can set in the Genie UI can also be sent to the API as JSON: data, instructions, example SQL, functions, sample questions and benchmarks. Read the definition below: it *is* the best-practice checklist. The cell creates the agent, or updates it if it already exists.
"""),
("py", r'''
import json

SALES, PLAN, FULFIL = mv("sales_metrics"), mv("plan_vs_actual_metrics"), mv("fulfillment_metrics")

AGENT = {
    "title": f"Distribuidora Brasil Analyst ({ME})",
    "description": ("Sales, plan vs. target and delivery performance of Distribuidora Brasil for regional sales and supply managers: "
                    "net revenue, margin, cases, active customers, target attainment, OTIF and late deliveries "
                    "by supplier, brand, channel, region, distribution center and month (Jan 2023 - Nov 2026, BRL)."),
    "metric_views": [
        (SALES, "Certified sales KPIs: net revenue, gross margin %, cases, orders, active customers, AOV, discount rate."),
        (PLAN, "Certified plan vs. actual by region and month: actual revenue, target, attainment, gap to target."),
        (FULFIL, "Certified delivery KPIs on delivered order lines: OTIF and late delivery rate by distribution center, region and month."),
    ],
    "functions": [f"{FQ_PLAIN}.top_customers"],
    "sample_questions": [
        "Net revenue by supplier in 2026",
        "Which region is furthest behind target in 2026?",
        "Which distribution center has the worst OTIF this year?",
        "What happened to OTIF in the Northeast in 2026?",
        "Top 5 customers by margin in the Northeast in 2025",
    ],
    "instructions": f"""- Scope: Distribuidora Brasil sales, targets and deliveries, Jan 2023 to Nov 2026, amounts in BRL. For forecasts or "why" questions, say this agent can't answer them and suggest asking the Commercial Analytics team.
- Sales questions (revenue, margin, cases, customers, orders, discount): use {mv_name('sales_metrics')}.
- Target, plan, budget, meta, attainment or gap questions: use {mv_name('plan_vs_actual_metrics')}. Targets exist only per region and month.
- Delivery questions (OTIF, on time in full, late deliveries, atraso): use {mv_name('fulfillment_metrics')}, with delivery_month / delivery_year for time.
- Top / best / most profitable customers: call the top_customers function.
- Always use MEASURE() on the measures; never re-calculate a KPI from raw columns.
- Definitions: OTIF = on time in full, the share of delivered lines that arrived by the promised date with every case ordered. AOV = average order value (net revenue / orders). COGS = cost of goods sold. Active customers (positivacao) = customers with at least one order.
- Regions are exactly 'Southeast', 'South', 'Northeast', 'Central-West', 'North'. Portuguese names map to them: Sudeste = Southeast, Sul = South, Nordeste = Northeast, Centro-Oeste = Central-West, Norte = North.
- Suppliers are exactly 'AB InBev', 'PepsiCo', 'Mondelez'. Filter with =, never LIKE.
- "This year" = 2026 and "last year" = 2025. 2026 data ends in November, so compare it with Jan-Nov of 2025.
- Show money in BRL without decimals and percentages with one decimal. Answer in the language of the question.""",
    "examples": [
        ("Net revenue and gross margin by supplier for a year",
         f"SELECT supplier, MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gross_margin_pct FROM {SALES} WHERE order_year = :year GROUP BY ALL ORDER BY net_revenue DESC"),
        ("Target attainment by region for a year",
         f"SELECT region, MEASURE(actual_revenue) AS actual, MEASURE(target_revenue) AS target, MEASURE(attainment) AS attainment FROM {PLAN} WHERE year = :year GROUP BY ALL ORDER BY attainment"),
        ("OTIF and late delivery rate by distribution center for a year",
         f"SELECT distribution_center, MEASURE(otif_rate) AS otif, MEASURE(late_rate) AS late_rate FROM {FULFIL} WHERE delivery_year = :year GROUP BY ALL ORDER BY otif"),
        ("Is a region behind plan because of sales or deliveries? Target attainment and OTIF for a region and quarter",
         f"SELECT 'target attainment' AS kpi, MEASURE(attainment) AS value FROM {PLAN} WHERE region = :region AND quarter = :quarter "
         f"UNION ALL SELECT 'OTIF', MEASURE(otif_rate) FROM {FULFIL} WHERE region = :region AND CONCAT(delivery_year, '-Q', QUARTER(delivery_month)) = :quarter"),
    ],
    "benchmarks": [
        ("What was net revenue in 2025?",
         f"SELECT MEASURE(net_revenue) FROM {SALES} WHERE order_year = 2025"),
        ("Qual foi o faturamento em 2025?",
         f"SELECT MEASURE(net_revenue) FROM {SALES} WHERE order_year = 2025"),
        ("Which supplier had the highest gross margin % in 2025?",
         f"SELECT supplier, MEASURE(gross_margin_pct) AS gm FROM {SALES} WHERE order_year = 2025 GROUP BY ALL ORDER BY gm DESC LIMIT 1"),
        ("What was target attainment for the Northeast in Q1 2026?",
         f"SELECT MEASURE(attainment) FROM {PLAN} WHERE region = 'Northeast' AND quarter = '2026-Q1'"),
        ("Qual foi o atingimento da meta no Nordeste no primeiro trimestre de 2026?",
         f"SELECT MEASURE(attainment) FROM {PLAN} WHERE region = 'Northeast' AND quarter = '2026-Q1'"),
        ("What was OTIF in 2025?",
         f"SELECT MEASURE(otif_rate) FROM {FULFIL} WHERE delivery_year = 2025"),
        ("Which distribution center had the highest late delivery rate in 2026?",
         f"SELECT distribution_center, MEASURE(late_rate) AS late FROM {FULFIL} WHERE delivery_year = 2026 GROUP BY ALL ORDER BY late DESC LIMIT 1"),
        ("Top 5 customers by gross margin in the Northeast in 2025",
         f"SELECT * FROM {FQ_PLAIN}.top_customers('Northeast', 2025, 5)"),
    ],
}


def ids(items, key="id"):
    return sorted(items, key=lambda x: x[key])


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


body = {"title": AGENT["title"], "description": AGENT["description"], "warehouse_id": WAREHOUSE_ID,
        "serialized_space": json.dumps(serialize(AGENT))}
AGENT_ID = CFG.get("genie_agent_id")
try:
    api("PATCH", f"/api/2.0/genie/spaces/{AGENT_ID}", body=body)
except Exception:
    AGENT_ID = api("POST", "/api/2.0/genie/spaces", body={**body, "parent_path": f"/Workspace/Users/{USER}"})["space_id"]
    save_config(genie_agent_id=AGENT_ID)
print(f"✅ {AGENT['title']}  →  {w.config.host}/genie/rooms/{AGENT_ID}")
'''),
("md", """
👉 **Open the agent** (link above). Look at the *Data*, *Instructions* and *Benchmarks* tabs, then ask a few questions in English and Portuguese, for example *"O Nordeste está abaixo da meta por vendas ou por entregas?"*
"""),
("md", """
---
## 3. Measure accuracy
{{img:03_genie_loop}}

* **Benchmarks** are test questions with a known-correct SQL answer. Genie doesn't learn from them.
* When an answer is wrong, **fix the context** (metric view synonyms, instructions, example SQL), not the question. Then re-run.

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
for question, gold in AGENT["benchmarks"]:
    g = ask(AGENT_ID, question)
    genie_sql = next((a["query"]["query"] for a in g.get("attachments", []) if "query" in a), None)
    try:
        ok = bool(genie_sql) and same(genie_sql, gold)
    except Exception:
        ok = False
    results.append((question, "✅" if ok else "🔍 review", genie_sql))
display(spark.createDataFrame(results, "question STRING, result STRING, genie_sql STRING"))
print(f"Accuracy: {sum(r[1] == '✅' for r in results)}/{len(results)}")
'''),
("md", """
---
## 4. Run it in production
* **Permissions:** users need `CAN RUN` on the agent and `SELECT` on the metric views. Row filters and masks apply per user.
* **Feedback:** users rate answers. Review the 👎 answers weekly in the agent's *Monitoring* tab, fix the context and add a benchmark.
* **Ownership:** one domain analyst owns the agent's instructions and benchmarks.
* **Grow carefully:** add a metric view only when real questions need it, and add benchmarks for it first.

📚 [Genie Agents](https://docs.databricks.com/aws/en/genie-agents/concepts) · [Benchmarks](https://docs.databricks.com/aws/en/genie-agents/monitor) · [Genie API](https://docs.databricks.com/aws/en/genie/conversation-api)

➡️ Next: **`04_AIBI_Dashboards`**
"""),
]
