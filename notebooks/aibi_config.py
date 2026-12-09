"""AI/BI workshop shared configuration (imported by every notebook with `from aibi_config import *`).

Loads the settings saved once by 01_Setup_and_Agenda from /Workspace/Users/<you>/.aibi_workshop/config.json,
sets the current catalog/schema and provides helpers: sql, try_sql, create_metric_view, api, save_config,
...  Nothing here asks for input.
"""
from databricks.sdk.runtime import spark, dbutils, display  # notebook globals, available to this module
import json, os, re, uuid
from databricks.sdk import WorkspaceClient

USER = spark.sql("SELECT current_user()").first()[0]
CONFIG_PATH = f"/Workspace/Users/{USER}/.aibi_workshop/config.json"

if not os.path.exists(CONFIG_PATH):
    raise Exception("⚠️ Workshop not configured yet. Open 01_Setup_and_Agenda, fill in the widgets once and run it. "
                    f"(expected {CONFIG_PATH})")

with open(CONFIG_PATH) as _f:
    CFG = json.load(_f)

CATALOG = CFG["catalog"]
SCHEMA = CFG["schema"]
WAREHOUSE_ID = CFG.get("warehouse_id")
FQ = f"`{CATALOG}`.`{SCHEMA}`"      # quoted prefix for SQL
FQ_PLAIN = f"{CATALOG}.{SCHEMA}"    # unquoted prefix for YAML `source:` and Genie identifiers
spark.sql(f"USE CATALOG `{CATALOG}`")
spark.sql(f"USE SCHEMA `{SCHEMA}`")

w = WorkspaceClient()

# ---- personal metric view names --------------------------------------------------------------------
# Many attendees share the workspace, so every metric view carries its owner's user name:
# create_metric_view("sales_metrics", ...) creates sales_metrics_<you>.
# Python cells use mv("sales_metrics") (catalog.schema.name) or mvq() (quoted for SQL DDL).
# %sql cells use a SQL session variable per view, private to your session:  FROM IDENTIFIER(sales_mv)
ME = re.sub(r"[^a-z0-9]+", "_", USER.split("@")[0].lower()).strip("_")
METRIC_VIEWS = ["sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics",
                "customer_metrics", "receivables_metrics",
                "g03_time_cookbook"]


def mv_name(base):
    """Your name for a workshop metric view: sales_metrics -> sales_metrics_<you>."""
    return f"{base}_{ME}"


def mv(base):
    """catalog.schema.<base>_<you>, for YAML `source:`, Genie, dashboards and f-string SQL."""
    return f"{FQ_PLAIN}.{mv_name(base)}"


def mvq(base):
    """Quoted `catalog`.`schema`.`<base>_<you>`, for SQL DDL such as ALTER VIEW."""
    return f"{FQ}.`{mv_name(base)}`"


def mv_var(base):
    """Name of the SQL session variable holding the view's full name: sales_metrics -> sales_mv."""
    return base.replace("_metrics", "") + "_mv"


for _b in METRIC_VIEWS:
    spark.sql(f"DECLARE OR REPLACE VARIABLE {mv_var(_b)} STRING DEFAULT '{mv(_b)}'")


def save_config(**kv):
    """Add/overwrite keys in the shared workshop config (e.g. the Genie Agent IDs you create)."""
    CFG.update(kv)
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(CFG, f, indent=2)


def sql(q, **args):
    """Run SQL (optionally with :named parameters) and display the result."""
    display(spark.sql(q, args=args) if args else spark.sql(q))


def try_sql(q, note="", **args):
    """Like sql(), but prints a friendly message instead of failing (system tables, preview features)."""
    try:
        sql(q, **args)
    except Exception as e:
        print(f"ℹ️ Skipped{(' - ' + note) if note else ''}: {str(e).splitlines()[0][:300]}")


def create_metric_view(name, yaml_body, show=False):
    """CREATE OR REPLACE the metric view <name>_<you> in your schema from a YAML string."""
    ddl = f"CREATE OR REPLACE VIEW {mvq(name)}\nWITH METRICS\nLANGUAGE YAML\nAS $$\n{yaml_body.strip()}\n$$"
    spark.sql(ddl)
    if show:
        print(yaml_body.strip())
    print(f"✅ metric view {mv(name)}" + (f"  · in %sql: IDENTIFIER({mv_var(name)})" if name in METRIC_VIEWS else ""))


def api(method, path, body=None, query=None):
    """Call a Databricks REST API as the current user (used for Genie)."""
    return w.api_client.do(method, path, body=body, query=query)


def hex_id():
    """Random 32-character hex id (Genie serialized_space items need one each)."""
    return uuid.uuid4().hex


def require(*objects):
    """Fail early with a helpful message if prerequisite objects from earlier notebooks are missing."""
    missing = [o for o in objects if not spark.catalog.tableExists(mv(o) if o in METRIC_VIEWS else f"{FQ_PLAIN}.{o}")]
    if missing:
        raise Exception(f"Missing {missing} in {FQ_PLAIN}. Run 01_Setup_and_Agenda and 02_Metric_Views first.")


print(f"user {USER} · catalog {CATALOG} · schema {SCHEMA} · warehouse {WAREHOUSE_ID}\n"
      f"your metric views are named <name>_{ME}; in %sql cells use e.g. FROM IDENTIFIER(sales_mv)")
