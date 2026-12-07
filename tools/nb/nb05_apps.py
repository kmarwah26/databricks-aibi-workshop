NAME = "05_Databricks_Apps"

CELLS = [
("md", """
# Module 4 · Databricks Apps
Turn the certified metrics into a tool people **act** with. You deploy *Sales Pulse*, a field-sales app that reads `sales_metrics` and captures trade-promotion and credit-review requests.
"""),
("run", "./00_Config"),
("md", """
---
## 1. When to build an app
{{img:04_apps_positioning}}

* **See** → dashboard. **Ask** → Genie. **Act** (write back, approve, run a workflow) → app.
* At a distributor: promo approvals, credit-limit reviews, delivery exceptions, supplier portals.
"""),
("md", """
---
## 2. How an app is built
{{img:04_apps_architecture}}

* `app.py` is your code (Streamlit here). `app.yaml` says how to start it and which resources it uses.
* Resources (SQL warehouse, Lakebase, model endpoints) are attached to the app, never hard-coded.

The next cell creates the requests table and writes the app files, configured for your schema.
"""),
("py", r'''
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {FQ}.app_requests (
  requested_at TIMESTAMP, requested_by STRING, region STRING, supplier STRING, brand STRING,
  customer_name STRING, request_type STRING, note STRING)
COMMENT 'Trade promotion / credit review requests submitted from the Sales Pulse app.'
""")

APP_YAML = f"""command: ["streamlit", "run", "app.py"]
env:
  - name: DATABRICKS_WAREHOUSE_ID
    valueFrom: sql-warehouse
  - name: METRIC_VIEW
    value: "{mv('sales_metrics')}"
  - name: REQUESTS_TABLE
    value: "{FQ_PLAIN}.app_requests"
  - name: STREAMLIT_BROWSER_GATHER_USAGE_STATS
    value: "false"
"""
APP_FILES = {"app.py": FILE_CONTENT("apps/sales_pulse/app/app.py"),
             "requirements.txt": FILE_CONTENT("apps/sales_pulse/app/requirements.txt"),
             "app.yaml": APP_YAML}
APP_DIR = f"/Workspace/Users/{USER}/.aibi_workshop/sales_pulse"
os.makedirs(APP_DIR, exist_ok=True)
for fname, content in APP_FILES.items():
    with open(f"{APP_DIR}/{fname}", "w") as f:
        f.write(content)
print(f"✅ app source written to {APP_DIR}")
'''),
("md", """
---
## 3. Deploy the app
This cell creates the app with a SQL warehouse resource and the `sql` user scope. It then grants the app's service principal only what it needs and deploys the code. This takes a few minutes.
"""),
("py", r'''
import time
APP_NAME = ("sales-pulse-" + re.sub(r"[^a-z0-9]", "", USER.split("@")[0].lower()))[:30]

try:
    app = api("GET", f"/api/2.0/apps/{APP_NAME}")
except Exception:
    app = api("POST", "/api/2.0/apps", body={
        "name": APP_NAME, "description": "Sales Pulse - Distribuidora Brasil (AI/BI workshop)",
        "resources": [{"name": "sql-warehouse", "sql_warehouse": {"id": WAREHOUSE_ID, "permission": "CAN_USE"}}],
        "user_api_scopes": ["sql"]})
save_config(app_name=APP_NAME)

for _ in range(60):                                        # wait for the app compute
    app = api("GET", f"/api/2.0/apps/{APP_NAME}")
    state = app.get("compute_status", {}).get("state")
    if state == "ACTIVE":
        break
    if state == "STOPPED":
        api("POST", f"/api/2.0/apps/{APP_NAME}/start")
    time.sleep(10)

sp = app["service_principal_client_id"]
for g in [f"GRANT USE CATALOG ON CATALOG `{CATALOG}` TO `{sp}`",
          f"GRANT USE SCHEMA ON SCHEMA {FQ} TO `{sp}`",
          f"GRANT SELECT ON VIEW {mvq('sales_metrics')} TO `{sp}`",
          f"GRANT SELECT, MODIFY ON TABLE {FQ}.app_requests TO `{sp}`"]:
    spark.sql(g)

dep = api("POST", f"/api/2.0/apps/{APP_NAME}/deployments", body={"source_code_path": APP_DIR})
for _ in range(60):
    dep = api("GET", f"/api/2.0/apps/{APP_NAME}/deployments/{dep['deployment_id']}")
    if dep.get("status", {}).get("state") in ("SUCCEEDED", "FAILED", "CANCELLED"):
        break
    time.sleep(10)
app = api("GET", f"/api/2.0/apps/{APP_NAME}")
print(f"deployment: {dep['status']['state']} · app: {app['app_status']['state']}\n👉 open: {app['url']}")
'''),
("md", """
Open the URL, accept the permission prompt, pick a region and supplier, and submit a request. Then check it landed:
"""),
("sql", "SELECT * FROM app_requests ORDER BY requested_at DESC LIMIT 10"),
("md", """
---
## 4. Who does the app act as?
{{img:04_apps_auth}}

* **Reads run as the user** (forwarded token, `sql` scope), so Unity Catalog permissions and row filters apply per person.
* **Writes run as the app's service principal**, which has `MODIFY` on `app_requests` only.
"""),
("md", """
---
## 5. Going to production
{{img:04_apps_cicd}}

* Code in Git. A bundle (`databricks.yml`) deploys the same app to dev and prod from CI.
* Watch the app's **Logs** tab, and **stop apps you aren't using**: they bill while running.

**Find your app:** *Who* uses it, *what* they do in Excel today, *which data* it needs, and *how* you'll measure success in a 2-week pilot.
"""),
("md", """
---
## 🎯 Wrap-up
| Module | One thing to do next week |
|---|---|
| Metric Views | Certify 3–5 contested KPIs in one metric view |
| Dashboards | Rebuild one high-traffic report on it |
| Genie | Pilot one Genie Agent with 5 users and 10 benchmarks |
| Apps | Validate one app idea with 3–5 users |

🧹 **Clean up:** delete your app (*Compute → Apps*), your Genie Agent and dashboard, remove your `AIBI Workshop (<you>)` domains and draft Pages, then run `DROP SCHEMA <catalog>.<schema> CASCADE`.
"""),
]
