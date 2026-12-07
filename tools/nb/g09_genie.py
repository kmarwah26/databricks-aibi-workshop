NAME = "guides/G09_Genie_Curation_Guide"

CELLS = [
("md", """
# Guide G09 · Genie Agents — curation playbook
A field guide for building, evaluating and operating Genie Agents (formerly *Genie Spaces*). Companion to module `04_Genie_Self_Service`.

| Section | What you get |
|---|---|
| 1. Scoping template | Audience, domain, questions, out-of-scope |
| 2. Context building blocks | What to put where (UC metadata, knowledge store, instructions, examples, functions) |
| 3. Writing instructions | Rules with good / bad examples |
| 4. Agent-as-code | The `serialized_space` JSON format, export & patch |
| 5. Conversation API | Ask questions programmatically |
| 6. Benchmarks | Design rules + triage matrix |
| 7. Operations | Monitoring, permissions, rollout & ownership |
"""),
("run", "../00_Config"),
("md", """
---
## 1. Scoping template (fill in before building)

{{img:03_genie_fit}}

| Item | Example (workshop Sales agent) |
|---|---|
| **Audience** | Regional sales managers, sales ops |
| **Domain** | Orders, revenue, AOV, fulfilment, targets — 2020-2026 |
| **Data** | `sales_metrics`, `sales_trends`, `plan_vs_actual_metrics` (+ `customers` for look-ups) |
| **Top 20 questions** | Collected from real tickets / Slack — they become sample questions & benchmarks |
| **Out of scope** | Forecasts, margins, pipeline, HR → redirect to #sales-analytics |
| **Accuracy bar to widen rollout** | ≥ 90 % benchmark accuracy and < 10 % 👎 for two weeks |
| **Owner / backup** | Named domain analyst + platform contact |

**Keep agents focused:** one domain and a small set of well-described tables/metric views. A separate *Supply Chain* agent beats one giant agent.
"""),
("md", """
---
## 2. Context building blocks — what goes where

{{img:03_genie_context}}

| Block | Put here | Example |
|---|---|---|
| **UC table/column comments** | Facts true for every consumer | "`order_date`: date the order was placed" |
| **PK/FK constraints** | Join paths | `orders.customer_key → customers.customer_key` |
| **Metric views** | Certified measures & fields | `MEASURE(avg_order_value)` instead of letting Genie divide |
| **Knowledge store — descriptions/synonyms** | Agent-specific vocabulary | `channel` ⇄ "trade channel", "canal" |
| **Knowledge store — join relationships** | Joins UC doesn't express | composite keys, many-to-many bridges |
| **Knowledge store — SQL expressions** | Reusable *filters*, *measures*, *fields* | filter "large orders" = `net_amount > 20000` |
| **Prompt matching (value sampling)** | Map user spellings to stored values | "nordeste" → `Nordeste`, "Manaus" → `CD Manaus` |
| **General instructions** | Business rules, defaults, tone, out-of-scope | "Fiscal year = calendar year" |
| **Example SQL** | Patterns for tricky questions | YoY with `sales_trends` |
| **Trusted assets** (parameterised example SQL, UC functions) | Logic that must be exact | `revenue_vs_target(region, year)` |
| **Benchmarks** | *Tests only* — not context | question + gold SQL |

Order of preference when fixing a wrong answer: **metadata → metric view → knowledge store → instruction → example SQL → trusted function.** Fix at the lowest layer that solves it — it then helps every tool, not just this agent.
"""),
("md", """
---
## 3. Writing instructions — rules & examples
| Rule | ❌ Bad | ✅ Good |
|---|---|---|
| Be specific & testable | "Be accurate about revenue." | "'Revenue', 'sales' or 'faturamento' = `MEASURE(net_revenue)` from `sales_metrics`." |
| Define defaults | "Use recent data." | "If no period is given, use the current calendar year to date." |
| Name the object | "Use the targets table for plans." | "For target attainment use `plan_vs_actual_metrics.attainment`." |
| Short bullets, one rule each | A 2-page essay | 10–20 bullets, grouped by topic |
| Say what *not* to do | (nothing) | "Never sum `account_balance` across months." |
| Handle out-of-scope | (nothing) | "For forecasts or margins, say the data isn't available and suggest #sales-analytics." |
| Don't restate metadata | Re-describing every column | Put column meaning in UC comments |
| Formatting | (nothing) | "Show money in USD without decimals; percentages with one decimal." |

### Template
```
Scope: <domain>, data from <start> to <end>. Out of scope: <list> → suggest <channel>.
Definitions:
- "<term>" means <measure/field> from <metric view>.
Defaults:
- No period given → <default>. "Last quarter" = last complete calendar quarter.
Rules:
- <business rule>  (one per line)
Formatting:
- <units, decimals, sorting, top-N default>
```
"""),
("md", """
---
## 4. Agent-as-code — `serialized_space`
Agents can be created with `POST /api/2.0/genie/spaces`, exported with `GET /api/2.0/genie/spaces/{id}?include_serialized_space=true`, and updated with `PATCH /api/2.0/genie/spaces/{id}` (send a new `serialized_space`). Store the JSON in Git and promote it like code.

```json
{
  "version": 2,
  "config": {"sample_questions": [{"id": "<32-hex>", "question": ["What was revenue by region this year?"]}]},
  "data_sources": {
    "metric_views": [{"identifier": "cat.sch.sales_metrics", "description": ["Certified sales KPIs"]}],
    "tables": [{"identifier": "cat.sch.customers",
                "column_configs": [{"column_name": "channel", "synonyms": ["canal"], "enable_entity_matching": true}]}]
  },
  "instructions": {
    "text_instructions": [{"id": "<32-hex>", "content": ["- Revenue = MEASURE(total_revenue)\\n", "- ..."]}],
    "example_question_sqls": [{"id": "<32-hex>", "question": ["YoY growth by month"], "sql": ["SELECT ..."]}],
    "sql_functions": [{"id": "<32-hex>", "identifier": "cat.sch.revenue_vs_target"}],
    "join_specs": [],
    "sql_snippets": {
      "filters":  [{"id": "<32-hex>", "sql": ["net_amount > 20000"], "display_name": "large order lines", "synonyms": ["big orders"]}],
      "measures": [{"id": "<32-hex>", "sql": ["COUNT_IF(net_amount > 20000)"], "display_name": "large line count"}],
      "expressions": []
    }
  },
  "benchmarks": {"questions": [{"id": "<32-hex>", "question": ["Total revenue in 2025?"],
                                "answer": [{"format": "SQL", "content": ["SELECT MEASURE(total_revenue) FROM ..."]}]}]}
}
```
**Validation rules:** IDs are 32-character lowercase hex (`uuid.uuid4().hex`); collections sorted by `id` / `identifier`; identifiers are three-part names; only **one** `text_instructions` entry; each benchmark has exactly one SQL answer. Metric views may be listed under `metric_views` (the service may store them with tables).
"""),
("py", r'''
import json

def summarize_agent(space_id):
    r = api("GET", f"/api/2.0/genie/spaces/{space_id}", query={"include_serialized_space": "true"})
    s = json.loads(r.get("serialized_space") or "{}")
    ds = s.get("data_sources", {})
    ins = s.get("instructions", {})
    snips = ins.get("sql_snippets", {})
    print(f"🧞 {r.get('title')}  ({space_id})  warehouse={r.get('warehouse_id')}")
    print("  data sources :", [t["identifier"].split(".")[-1] for t in ds.get("tables", []) + ds.get("metric_views", [])])
    print("  sample Qs    :", len(s.get("config", {}).get("sample_questions", [])))
    print("  instructions :", len(ins.get("text_instructions", [])), "| example SQL:", len(ins.get("example_question_sqls", [])),
          "| functions:", len(ins.get("sql_functions", [])), "| joins:", len(ins.get("join_specs", [])))
    print("  snippets     :", {k: len(v) for k, v in snips.items()})
    print("  benchmarks   :", len(s.get("benchmarks", {}).get("questions", [])))
    return s

agent_ids = [CFG.get(k) for k in ("genie_sales_agent_id", "genie_supply_agent_id") if CFG.get(k)]
if not agent_ids:
    print("No Genie Agent IDs saved yet - run 04_Genie_Self_Service to create them.")
for sid in agent_ids:
    try:
        summarize_agent(sid)
    except Exception as e:
        print(f"ℹ️ Could not read agent {sid}: {str(e)[:200]}")
'''),
("md", """
### Patch an agent (e.g. add a synonym or instruction) — pattern
```python
s = summarize_agent(space_id)                      # export
s["instructions"]["text_instructions"][0]["content"].append("- 'LATAM' means region = 'America'.\\n")
api("PATCH", f"/api/2.0/genie/spaces/{space_id}", body={"serialized_space": json.dumps(s)})
```
Keep exported JSON in Git; review diffs in PRs; re-run benchmarks after every patch.
"""),
("md", """
---
## 5. Conversation API
| Step | Call |
|---|---|
| Start | `POST /api/2.0/genie/spaces/{id}/start-conversation` with `{"content": "<question>"}` → `conversation_id`, `message_id` |
| Follow-up | `POST /api/2.0/genie/spaces/{id}/conversations/{cid}/messages` with `{"content": ...}` |
| Poll | `GET /api/2.0/genie/spaces/{id}/conversations/{cid}/messages/{mid}` until `status` = `COMPLETED` (or `FAILED`) |
| Read | `attachments[].query.query` (SQL) · `attachments[].text.content` (answer text) |
| Results | Run the SQL yourself, or fetch the attachment's query result |

The cell asks one question if a Sales agent exists (read-only, uses the warehouse).
"""),
("py", r'''
import time

def ask(space_id, question, timeout_s=120):
    m = api("POST", f"/api/2.0/genie/spaces/{space_id}/start-conversation", body={"content": question})
    cid, mid = m["conversation_id"], m["message_id"]
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        g = api("GET", f"/api/2.0/genie/spaces/{space_id}/conversations/{cid}/messages/{mid}")
        if g.get("status") in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(3)
    sql_text = next((a["query"]["query"] for a in g.get("attachments", []) if a.get("query")), None)
    answer = next((a["text"]["content"] for a in g.get("attachments", []) if a.get("text")), None)
    return g.get("status"), sql_text, answer

sid = CFG.get("genie_sales_agent_id")
if sid:
    try:
        status, q, a = ask(sid, "What was total revenue by region in 2025?")
        print(status, "\n--- SQL ---\n", q, "\n--- answer ---\n", a)
    except Exception as e:
        print("ℹ️ Conversation API call failed:", str(e)[:300])
else:
    print("No Sales agent saved in config yet (run 04_Genie_Self_Service).")
'''),
("md", """
---
## 6. Benchmarks

{{img:03_genie_loop}}

### Design rules
* **Start from real questions** (tickets, Slack, interviews), not from the schema.
* **20–50 questions** per agent at launch; grow with every 👎.
* Cover: simple look-ups, breakdowns, time comparisons, filters with tricky values, synonyms, **paraphrases**, multi-step questions, and **out-of-scope** questions (expected: polite decline).
* Gold SQL must be **reviewed** and deterministic (fixed dates, explicit ORDER BY / LIMIT where ranking matters).
* Avoid relative dates ("last month") in gold SQL unless you accept the answer changes over time.
* Track accuracy % per run; never tune context to a single benchmark at the expense of others.

### Failure triage matrix
| Symptom | Root cause | Fix |
|---|---|---|
| Uses wrong table/column | Ambiguous names, missing synonyms | Column comments, synonyms, hide irrelevant columns |
| Wrong value filter ("Brasil") | Value not matched | Enable prompt matching on the column |
| Inflated totals | Join fan-out | Metric view / correct join spec cardinality |
| Average of averages | Ratio computed wrongly | Use metric view ratio measures |
| Wrong period | Undefined default | Instruction with explicit defaults |
| Inconsistent answers to paraphrases | Thin context | Example SQL for the pattern |
| Must-be-exact logic wrong | Too much freedom | Trusted function / parameterised example |
| Answers out-of-scope question | No guardrail | Out-of-scope instruction |
| Empty result for some users | UC permissions / row filters | Expected behaviour — check grants |
"""),
("md", """
---
## 7. Operations
### Permissions & data access
| Layer | Behaviour |
|---|---|
| Agent permissions | `CAN VIEW`/`CAN RUN` to use, `CAN EDIT` to curate, `CAN MANAGE` to own |
| Compute | Runs on the agent's SQL warehouse (author's embedded compute credentials) |
| Data | End user's identity — they need `SELECT`; row filters & column masks apply; SQL is read-only |

### Monitoring
"""),
("py", r'''
try_sql("""
SELECT query_source.genie_space_id AS genie_agent_id, date(start_time) AS day,
       COUNT(*) AS queries, COUNT(DISTINCT executed_by) AS users,
       ROUND(PERCENTILE(total_duration_ms, 0.95) / 1000, 1) AS p95_sec,
       SUM(CASE WHEN execution_status = 'FAILED' THEN 1 ELSE 0 END) AS failed
FROM system.query.history
WHERE start_time >= current_date() - INTERVAL 30 DAYS AND query_source.genie_space_id IS NOT NULL
GROUP BY ALL ORDER BY day DESC, queries DESC LIMIT 50
""", "needs SELECT on system.query.history")

try_sql("""
SELECT action_name, COUNT(*) AS events, COUNT(DISTINCT user_identity.email) AS users
FROM system.access.audit
WHERE service_name = 'aibiGenie' AND event_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY events DESC
""", "needs SELECT on system.access.audit")
'''),
("md", """
### Rollout plan
| Phase | Audience | Exit criteria |
|---|---|---|
| **Build** (week 1) | Author + 1 domain expert | Benchmarks written, ≥ 80 % accuracy |
| **Pilot** (weeks 2–3) | 5–10 friendly users | ≥ 90 % accuracy, weekly feedback review done |
| **Expand** (week 4+) | Department | Owner on rota, monitoring in place, usage growing |
| **Operate** | Ongoing | Monthly benchmark run, review 👎, retire unused examples |

### Ownership (RACI-lite)
| Role | Responsible for |
|---|---|
| Agent owner | Instructions, examples, benchmarks, feedback review |
| Metric owner | Metric views, certification, breaking-change communication |
| Platform | Warehouse sizing & cost, permissions, monitoring |
| Business champion | Real questions, adoption, sign-off |

## 📚 References
* [Genie Agents concepts](https://docs.databricks.com/aws/en/genie-agents/concepts) · [Tune quality](https://docs.databricks.com/aws/en/genie-agents/tune-quality) · [Monitor & benchmarks](https://docs.databricks.com/aws/en/genie-agents/monitor) · [Conversation API](https://docs.databricks.com/aws/en/genie/conversation-api)
"""),
]
