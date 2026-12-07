NAME = "guides/G10_Apps_Patterns_Guide"

CELLS = [
("md", """
# Guide G10 · Databricks Apps — patterns & recipes
Copy-paste patterns for building governed data apps. Companion to module `05_Databricks_Apps`; the full sample app lives in `apps/sales_pulse/` in the workshop repo.

| Section | What you get |
|---|---|
| 1. Framework chooser & project layout | Pick a stack, structure the repo |
| 2. `app.yaml` & resources | Config reference, `valueFrom` |
| 3. Auth recipes | App service principal vs. on-behalf-of-user, scopes |
| 4. Data access recipes | Streamlit, Dash, FastAPI on metric views; per-user caching |
| 5. Write-back & services | Delta / Lakebase write-back, Genie API, Model Serving |
| 6. Delivery | Bundles dev/prod, GitHub Actions CI |
| 7. Operations | Logs, monitoring, cost controls, security checklist |
"""),
("run", "../00_Config"),
("md", """
---
## 1. Framework chooser & project layout

{{img:04_apps_positioning}}

| Framework | Choose when | Notes |
|---|---|---|
| **Streamlit** | Data apps, forms, fastest to build | Re-runs script per interaction; use caching |
| **Dash** | Rich interactive charts, callbacks | More control over layout/state |
| **Gradio** | ML / GenAI demos, chat UIs | Minimal code for model I/O |
| **Flask / FastAPI** | REST APIs, back-ends for other front-ends | FastAPI for async & typed APIs |
| **React / Node.js (Express)** | Production-grade custom UX, design systems | Separate front-end + API layer |

```
my_app/
├── databricks.yml            # bundle: app + resources + permissions + targets
├── app/
│   ├── app.py                # entry point
│   ├── app.yaml              # command + env
│   ├── requirements.txt      # pinned deps
│   └── lib/                  # data access, auth helpers (unit-testable)
└── tests/                    # unit tests run in CI
```
"""),
("md", """
---
## 2. `app.yaml` & resources

{{img:04_apps_architecture}}

```yaml
command: ["streamlit", "run", "app.py"]        # or ["python", "app.py"], ["uvicorn", "main:app", ...]
env:
  - name: DATABRICKS_WAREHOUSE_ID
    valueFrom: sql-warehouse                   # key of a resource attached to the app
  - name: GENIE_SPACE_ID
    valueFrom: genie-space
  - name: SERVING_ENDPOINT
    valueFrom: serving-endpoint
  - name: METRIC_VIEW
    value: "main.sales.sales_metrics"          # plain value
```

| Resource type | Grant to the app | Typical use |
|---|---|---|
| SQL warehouse | `CAN USE` | Query tables & metric views |
| Lakebase database | `CAN CONNECT` (+ Postgres roles) | Low-latency state, write-back |
| Model Serving endpoint | `CAN QUERY` | LLMs, agents, custom models |
| Genie Agent | `CAN RUN` | Conversational analytics |
| Job | `CAN MANAGE RUN` | Trigger workflows |
| Secret | `READ` | API keys for external services |
| UC Volume | `READ VOLUME` / `WRITE VOLUME` | Files |

**Rule:** no IDs, hosts or secrets in code — inject via resources/env so the same code runs in dev and prod.
"""),
("md", """
---
## 3. Auth recipes

{{img:04_apps_auth}}

| Question | App authorization (service principal) | User authorization (on behalf of user) |
|---|---|---|
| Whose permissions? | The app's SP — same for all users | The signed-in user's |
| How in code | `Config()` picks up `DATABRICKS_CLIENT_ID/SECRET` | Read `x-forwarded-access-token` header |
| Row filters / masks | Evaluated for the SP | Evaluated per user ✅ |
| Audit | Attributed to the SP | Attributed to the user ✅ |
| Setup | Grant the SP on resources/tables | Add **scopes** (e.g. `sql`, `genie`, `files`) — minimal set |

```python
from databricks.sdk.core import Config
from databricks import sql
import streamlit as st

cfg = Config()
HTTP_PATH = f"/sql/1.0/warehouses/{os.environ['DATABRICKS_WAREHOUSE_ID']}"

def conn_as_app():
    return sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH,
                       credentials_provider=lambda: cfg.authenticate)

def conn_as_user():
    token = st.context.headers.get("x-forwarded-access-token")   # Streamlit
    return sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH, access_token=token)
```
Header access by framework: Streamlit `st.context.headers`, Flask `request.headers`, FastAPI `request.headers`, Dash `flask.request.headers`, Express `req.header(...)`. Also available: `x-forwarded-email`, `x-forwarded-preferred-username`.
"""),
("md", """
---
## 4. Data access recipes

### Streamlit — KPIs from a metric view, cached **per user**
```python
@st.cache_data(ttl=600)
def kpis(region: str, year: int, cache_user: str):          # cache_user makes the cache per-user
    with conn_as_user() as c, c.cursor() as cur:
        cur.execute(f'''SELECT MEASURE(net_revenue) AS net_revenue, MEASURE(avg_order_value) AS aov
                        FROM {METRIC_VIEW} WHERE region = :region AND order_year = :year''',
                    {"region": region, "year": year})
        return cur.fetchall_arrow().to_pandas()

df = kpis(region, year, st.context.headers.get("x-forwarded-email"))
```
⚠️ **Never share a user-scoped cache across users** — with OBO auth, results differ per user. Include the user in the cache key (or cache only app-identity data).

### Dash — callback querying a metric view
```python
@app.callback(Output("trend", "figure"), Input("region", "value"))
def trend(region):
    token = flask.request.headers.get("x-forwarded-access-token")
    with sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH, access_token=token) as c, c.cursor() as cur:
        cur.execute(f"SELECT order_month, MEASURE(net_revenue) AS net_revenue FROM {METRIC_VIEW} "
                    "WHERE region = :r GROUP BY ALL ORDER BY 1", {"r": region})
        df = cur.fetchall_arrow().to_pandas()
    return px.line(df, x="order_month", y="revenue")
```

### FastAPI — a small metrics API
```python
@app.get("/api/revenue")
def revenue(region: str, request: Request):
    token = request.headers.get("x-forwarded-access-token")
    with sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH, access_token=token) as c, c.cursor() as cur:
        cur.execute(f"SELECT order_month, MEASURE(net_revenue) AS net_revenue FROM {METRIC_VIEW} "
                    "WHERE region = :r GROUP BY ALL ORDER BY 1", {"r": region})
        return [dict(zip([d[0] for d in cur.description], row)) for row in cur.fetchall()]
```
Always use **named parameters** (`:r`) — never format user input into SQL.

The cell below runs the same metric-view query the apps use, so you can check the SQL before putting it in code:
"""),
("py", r'''
display(spark.sql(f"""
SELECT order_month, MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gm_pct, MEASURE(avg_order_value) AS aov
FROM {FQ_PLAIN}.sales_metrics
WHERE region = :r AND order_year = :y
GROUP BY ALL ORDER BY order_month""", args={"r": "Nordeste", "y": 2026}))
'''),
("md", """
---
## 5. Write-back & services
### Write-back to Delta (app identity → app-owned table)
```python
with conn_as_app() as c, c.cursor() as cur:
    cur.execute(f"INSERT INTO {REQUESTS_TABLE} (requested_at, requested_by, customer_name, request_type, note) "
                "VALUES (current_timestamp(), :by, :customer, :type, :note)",
                {"by": user_email, "customer": customer, "type": "Trade promotion", "note": note})
```
Grant the SP `USE CATALOG`, `USE SCHEMA`, `SELECT, MODIFY` on that table only.

### Write-back to Lakebase (Postgres) — low-latency transactional state
```python
import psycopg
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
# Lakebase resource injects PGHOST / PGDATABASE / PGUSER etc.; get a short-lived OAuth token as the password
token = w.config.oauth_token().access_token
with psycopg.connect(host=os.environ["PGHOST"], dbname=os.environ["PGDATABASE"], user=os.environ["PGUSER"],
                     password=token, sslmode="require") as pg:
    pg.execute("INSERT INTO approvals (request_id, decision, decided_by) VALUES (%s, %s, %s)", (rid, decision, user))
```
Pattern: **Lakebase for the app's OLTP state**, sync to Delta (synced tables / pipelines) for analytics & dashboards.

### Call the Genie Conversation API from an app (on behalf of the user, `genie` scope)
```python
from databricks.sdk import WorkspaceClient
uw = WorkspaceClient(host=cfg.host, token=user_token, auth_type="pat")
msg = uw.genie.start_conversation_and_wait(os.environ["GENIE_SPACE_ID"], question)
sql_text = next((a.query.query for a in msg.attachments or [] if a.query), None)
answer = next((a.text.content for a in msg.attachments or [] if a.text), None)
```

### Call a Model Serving endpoint (OpenAI-compatible)
```python
client = w.serving_endpoints.get_open_ai_client()
resp = client.chat.completions.create(model=os.environ["SERVING_ENDPOINT"],
                                      messages=[{"role": "user", "content": prompt}], max_tokens=300)
```
"""),
("md", """
---
## 6. Delivery — bundles & CI

{{img:04_apps_cicd}}

```yaml
# databricks.yml (see apps/sales_pulse/databricks.yml for the full sample)
bundle: {name: sales_pulse}
variables:
  warehouse_id: {description: SQL warehouse}
resources:
  apps:
    sales_pulse:
      name: sales-pulse-${bundle.target}
      source_code_path: ./app
      resources:
        - name: sql-warehouse
          sql_warehouse: {id: "${var.warehouse_id}", permission: CAN_USE}
      user_api_scopes: [sql]
targets:
  dev:  {mode: development, default: true}
  prod: {mode: production}
```

```yaml
# .github/workflows/deploy-app.yml
name: deploy-app
on:
  push: {branches: [main]}
  pull_request:
jobs:
  deploy:
    runs-on: ubuntu-latest
    env:
      DATABRICKS_HOST: ${{ secrets.DATABRICKS_HOST }}
      DATABRICKS_CLIENT_ID: ${{ secrets.SP_CLIENT_ID }}          # CI service principal (OAuth M2M)
      DATABRICKS_CLIENT_SECRET: ${{ secrets.SP_CLIENT_SECRET }}
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main
      - run: pip install -r app/requirements.txt pytest && pytest -q tests
      - run: databricks bundle validate -t prod
      - if: github.ref == 'refs/heads/main'
        run: |
          databricks bundle deploy -t prod --var warehouse_id=${{ vars.WAREHOUSE_ID }}
          databricks bundle run sales_pulse -t prod
```
"""),
("md", """
---
## 7. Operations
| Area | Practice |
|---|---|
| **Logs** | App *Logs* tab shows stdout/stderr; log structured JSON events (user, action, latency) — never tokens or PII |
| **Health** | Add a lightweight `/health` route (APIs); watch deployment status after each release |
| **Telemetry & audit** | App telemetry to UC tables where enabled; app lifecycle events in `system.access.audit` (`service_name = 'apps'`) |
| **Cost** | Apps bill for compute **while running** → stop dev/test apps, review `system.billing.usage` monthly |
| **Sizing** | Keep heavy work in the warehouse / serving endpoint; choose a larger app compute size only for in-memory work |
| **State** | Containers are ephemeral — state in Lakebase or Delta |
"""),
("py", r'''
# Apps you can see in this workspace (read-only)
try:
    apps = list(w.apps.list())
    rows = [(a.name, str(getattr(a.compute_status, "state", "")), str(getattr(a.app_status, "state", "")),
             a.creator, str(a.create_time)) for a in apps[:50]]
    if rows:
        display(spark.createDataFrame(rows, "name STRING, compute_state STRING, app_state STRING, creator STRING, created STRING"))
    else:
        print("No apps visible.")
except Exception as e:
    print("ℹ️ Could not list apps:", str(e)[:200])
'''),
("py", r'''
# App compute spend per app and day, last 30 days (list price)
try_sql("""
SELECT u.usage_date, u.usage_metadata.app_name AS app_name,
       ROUND(SUM(u.usage_quantity), 2) AS dbus,
       ROUND(SUM(u.usage_quantity * p.pricing.default), 2) AS list_cost_usd
FROM system.billing.usage u
LEFT JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.billing_origin_product = 'APPS' AND u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY u.usage_date DESC, list_cost_usd DESC LIMIT 100
""", "needs SELECT on system.billing")
'''),
("md", """
### Security checklist
- [ ] Least-privilege grants for the app SP; user scopes limited to what's needed
- [ ] User data read with **user authorization** where row-level security matters
- [ ] Named SQL parameters everywhere; validate form input
- [ ] Tokens never logged, stored, or sent to third parties
- [ ] Secrets via secret resources; no credentials in Git
- [ ] `CAN MANAGE` only for owners; `CAN USE` for an approved group
- [ ] Peer-reviewed PRs and CI deploy with a service principal
- [ ] Per-user caching (or none) for user-scoped data
- [ ] Owner & on-call defined; dev apps stopped when idle

## 📚 References
* [Databricks Apps](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/) · [Authorization](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/auth) · [Resources](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/resources) · [Apps Cookbook](https://apps-cookbook.dev/)
"""),
]
