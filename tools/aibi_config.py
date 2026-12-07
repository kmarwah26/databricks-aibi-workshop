"""AI/BI workshop shared configuration (imported by every notebook with `from aibi_config import *`).

Loads the settings saved once by 01_Setup_and_Agenda from /Workspace/Users/<you>/.aibi_workshop/config.json,
sets the current catalog/schema and provides helpers: sql, try_sql, create_metric_view, api, save_config,
find_domain, pbi_check, ...  Nothing here asks for input.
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
    """CREATE OR REPLACE a metric view in your schema from a YAML string."""
    ddl = f"CREATE OR REPLACE VIEW {FQ}.`{name}`\nWITH METRICS\nLANGUAGE YAML\nAS $$\n{yaml_body.strip()}\n$$"
    spark.sql(ddl)
    if show:
        print(yaml_body.strip())
    print(f"✅ metric view {FQ_PLAIN}.{name}")


def api(method, path, body=None, query=None):
    """Call a Databricks REST API as the current user (used for Genie, Domains, Pages)."""
    return w.api_client.do(method, path, body=body, query=query)


def hex_id():
    return uuid.uuid4().hex


_DOMAINS = None


def list_domains(refresh=False):
    """All Discover domains visible to you (cached; refresh=True re-reads them)."""
    global _DOMAINS
    if _DOMAINS is None or refresh:
        _DOMAINS, tok = [], None
        for _ in range(50):
            r = api("GET", "/api/2.0/domains", query={"page_size": 100, **({"page_token": tok} if tok else {})})
            _DOMAINS += r.get("domains", [])
            tok = r.get("next_page_token")
            if not tok:
                break
    return _DOMAINS


def find_domain(tag_key, refresh=False):
    """Return the domain dict whose governed tag is `tag_key`, or None."""
    return next((d for d in list_domains(refresh) if d.get("tag_key") == tag_key), None)


def general_domain_name():
    """Resource name of the account's default 'General' domain (fallback home for Pages)."""
    d = next((d for d in list_domains() if d.get("name", "").startswith("domains/system-general-domain")), None)
    if d:
        return d["name"]
    try:  # the General domain id is derived from the account id
        acct = api("GET", "/api/2.1/tag-policies", query={"page_size": 1})["tag_policies"][0]["account_id"]
        return f"domains/system-general-domain-{acct}"
    except Exception:
        return None


DOMAIN_ROOT = CFG.get("domain_root", "AIBI Workshop")   # set per user by 02b_Domains_and_Pages
SUBDOMAINS = {"Sales": f"{DOMAIN_ROOT}/Sales", "Finance": f"{DOMAIN_ROOT}/Finance",
              "Supply Chain": f"{DOMAIN_ROOT}/Supply Chain"}


def require(*objects):
    """Fail early with a helpful message if prerequisite objects from earlier notebooks are missing."""
    missing = [o for o in objects if not spark.catalog.tableExists(f"{FQ_PLAIN}.{o}")]
    if missing:
        raise Exception(f"Missing {missing} in {FQ_PLAIN}. Run 01_Setup_and_Agenda and 02_Metric_Views first.")


_SQL_WORDS = {"filter", "where", "and", "or", "not", "in", "is", "null", "case", "when", "then", "else", "end", "as",
              "distinct", "true", "false", "like", "ilike", "between", "interval", "date", "timestamp", "day", "days",
              "month", "months", "year", "years", "over", "asc", "desc", "nulls", "first", "last", "rlike"}


def metric_view_spec(view):
    """Return the parsed YAML spec of a metric view in your schema."""
    import yaml
    ddl = spark.sql(f"SHOW CREATE TABLE {FQ}.`{view}`").first()[0]
    return yaml.safe_load(ddl.split("$$")[1])


def pbi_check(view, show=True):
    """Heuristic readiness check for 'Publish to Power BI' (Beta): which measures would be published or dropped."""
    spec = metric_view_spec(view)
    fields = spec.get("fields") or spec.get("dimensions") or []
    field_names = {f.get("name") for f in fields if f.get("name")}
    field_exprs = {re.sub(r"^source\.", "", str(f.get("expr", "")).strip()) for f in fields if f.get("name")}
    params = {p["name"] for p in spec.get("parameters", []) or []}
    src = str(spec.get("source", "")).strip()
    src_is_mv = False
    if re.fullmatch(r"[\w`]+\.[\w`]+\.[\w`]+", src):
        c, s_, t = [x.strip("`") for x in src.split(".")]
        src_is_mv = spark.sql(f"SELECT 1 FROM `{c}`.information_schema.tables WHERE table_schema = '{s_}' "
                              f"AND table_name = '{t}' AND table_type = 'METRIC_VIEW'").count() > 0
    measures = spec.get("measures", []) or []
    names = [m.get("name") for m in measures]
    status, deps = {}, {}
    for m in measures:
        name, expr, why = m.get("name") or "(unnamed)", str(m.get("expr", "")), []
        if not m.get("name") or expr.strip().endswith("*"):
            why.append("unnamed / wildcard measure")
        if len(m.get("window") or []) > 1:
            why.append("more than one window spec (e.g. YTD)")
        e = re.sub(r"'[^']*'", "''", expr)
        refs = re.findall(r"MEASURE\(\s*`?([\w ]+?)`?\s*\)", e, flags=re.I)
        deps[name] = refs
        if refs and src_is_mv:
            why.append("MEASURE() over a source metric view")
        e = re.sub(r"MEASURE\([^)]*\)", " ", e, flags=re.I)
        for ident in re.findall(r"(?<![\w.])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?![\w.])(?!\s*\()", e):
            if ident.lower() in _SQL_WORDS:
                continue
            if ident in params:
                why.append(f"reads parameter '{ident}'")
                continue
            parts = ident.split(".")
            if parts[0] == "source" and len(parts) == 2:
                col = parts[1]
            elif len(parts) > 1:
                why.append(f"reads joined/nested column '{ident}' (declare it as a field)")
                continue
            else:
                col = parts[0]
            if col not in field_names and col not in field_exprs:
                why.append(f"input column '{col}' is not declared as a field")
        status[name] = sorted(set(why))
    changed = True
    while changed:                      # measures built on dropped measures are dropped too
        changed = False
        for n, refs in deps.items():
            if not status[n] and any(status.get(r) for r in refs):
                status[n] = ["built on a dropped measure"]; changed = True
    rows = [(view, n, "✅ publish" if not w_ else "❌ dropped", "; ".join(w_)) for n, w_ in status.items()]
    if not field_names:
        rows.insert(0, (view, "(view)", "❌ fails", "metric view has no dimensions/fields"))
    if show:
        ok = sum(r[2].startswith("✅") for r in rows)
        print(f"{view}: {ok}/{len(rows)} measures publishable to Power BI")
        display(spark.createDataFrame(rows, "metric_view STRING, measure STRING, result STRING, reason STRING"))
    return rows


print(f"user {USER} · catalog {CATALOG} · schema {SCHEMA} · warehouse {WAREHOUSE_ID}")
