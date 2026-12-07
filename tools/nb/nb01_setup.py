NAME = "01_Setup_and_Agenda"

CELLS = [
("md", """
# AI/BI on Databricks · Onsite Workshop
From raw tables to **certified metrics**, then **dashboards**, **Genie Agents** and **apps** on top of them.

{{img:00_agenda}}

`03_Metric_Views_Deep_Dive` is reference material for after the session.
"""),
("md", """
---
## 1. Settings (once)
Run the next cell. Then enter the **catalog** your facilitator gave you in the widget at the top of the notebook and run the cell after it. Every other notebook reads these settings automatically.

Your **schema** is named after you automatically (`aibi_wshp_<your user name>`), so many people can run this same notebook without overwriting each other's data. Leave the *Schema* widget blank. Only fill it in for a variant of your own schema, such as `aibi_wshp_<you>_dev`.
"""),
("py", r'''
import re
USER = spark.sql("SELECT current_user()").first()[0]
MY_SCHEMA = "aibi_wshp_" + re.sub(r"[^a-z0-9]+", "_", USER.split("@")[0].lower()).strip("_")
dbutils.widgets.text("catalog", "main", "1. Catalog (must exist)")
dbutils.widgets.text("schema", "", "2. Schema (blank = aibi_wshp_<you>)")
print(f"👆 Enter your catalog in the widget at the top, then run the next cell.\n   Your schema will be: {MY_SCHEMA}")
'''),
("py", r'''
import json, os
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
CATALOG = dbutils.widgets.get("catalog").strip()
# Widget values are shared by everyone using this notebook, so a schema typed by someone else
# (or another user's aibi_wshp_ name) must never be picked up: default to the current user's schema.
_typed = re.sub(r"[^a-z0-9_]+", "_", dbutils.widgets.get("schema").strip().lower()).strip("_")
if _typed == MY_SCHEMA or _typed.startswith(MY_SCHEMA + "_"):
    SCHEMA = _typed                      # e.g. aibi_wshp_<you>_dev
else:
    if _typed:
        print(f"ℹ️ Ignoring schema '{_typed}': it must start with {MY_SCHEMA}. Using {MY_SCHEMA}.")
    SCHEMA = MY_SCHEMA

if spark.sql(f"SHOW CATALOGS LIKE '{CATALOG}'").count() == 0:
    raise Exception(f"Catalog '{CATALOG}' not found. Ask your facilitator which catalog to use.")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS `{CATALOG}`.`{SCHEMA}`")

whs = list(w.warehouses.list())
warehouse = next((x for x in whs if x.enable_serverless_compute), whs[0])

CONFIG_PATH = f"/Workspace/Users/{USER}/.aibi_workshop/config.json"
os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
cfg = json.load(open(CONFIG_PATH)) if os.path.exists(CONFIG_PATH) else {}
cfg.update({"catalog": CATALOG, "schema": SCHEMA, "warehouse_id": warehouse.id, "user": USER})
json.dump(cfg, open(CONFIG_PATH, "w"), indent=2)
print(f"✅ {CATALOG}.{SCHEMA} · warehouse '{warehouse.name}' · settings saved")
'''),
("run", "./00_Config"),
("md", """
---
## 2. Build the data (~2 minutes)
**Distribuidora Brasil** is a fictional distributor. It sells **AB InBev**, **PepsiCo** and **Mondelez** products to ~5,000 Brazilian retailers from 7 distribution centres. The data covers Jan 2023 – Nov 2026, in BRL. It includes summer and Carnival beer peaks, Easter chocolate, a World Cup spike in 2026, late deliveries that vary by DC, and regions that miss their targets.

{{img:01_data_model}}
"""),
("py", r'''
import importlib, aibi_datagen
importlib.reload(aibi_datagen)
staging, tables = aibi_datagen.statements(FQ)    # deterministic SQL: everyone gets the same data

for name, q in staging + tables:
    spark.sql(f"CREATE OR REPLACE TABLE {FQ}.{name} AS {q}")
for name, _ in staging:
    spark.sql(f"DROP TABLE IF EXISTS {FQ}.{name}")

COMMENTS = {
    "sales": "One row per order line (Jan 2023 - Nov 2026, BRL). net_amount = after discount; cost_amount = COGS; status = Delivered/Shipped/Open/Cancelled.",
    "customers": "5,000 retail customers: channel, tier, city, state, region, sales rep, credit limit.",
    "products": "35 SKUs from AB InBev, PepsiCo and Mondelez: brand, category, supplier, list price per case.",
    "sales_targets": "Monthly net revenue target per region (FP&A).",
    "receivables_snapshots": "Month-end open and overdue receivables per customer. Never sum across months.",
}
for t, c in COMMENTS.items():
    spark.sql(f"COMMENT ON TABLE {FQ}.{t} IS '{c}'")
    print(f"✅ {t:22s} {spark.table(f'{FQ}.{t}').count():>12,} rows")
'''),
("sql", """
-- Net revenue (R$ millions) by year and supplier
SELECT year(s.order_date) AS year, p.supplier, ROUND(SUM(s.net_amount) / 1e6, 1) AS net_revenue_brl_m
FROM sales s JOIN products p USING (product_key)
WHERE s.status <> 'Cancelled'
GROUP BY ALL ORDER BY year, supplier
"""),
("md", """
✅ Ready. Open **`02_Metric_Views`**.
"""),
]
