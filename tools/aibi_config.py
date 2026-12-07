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

# ---- personal metric view names --------------------------------------------------------------------
# Many attendees share the workspace, so every metric view carries its owner's user name:
# create_metric_view("sales_metrics", ...) creates sales_metrics_<you>.
# Python cells use mv("sales_metrics") (catalog.schema.name) or mvq() (quoted for SQL DDL).
# %sql cells use a SQL session variable per view, private to your session:  FROM IDENTIFIER(sales_mv)
ME = re.sub(r"[^a-z0-9]+", "_", USER.split("@")[0].lower()).strip("_")
METRIC_VIEWS = ["sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics", "sales_trends",
                "abinbev_sales_metrics", "customer_metrics", "receivables_metrics",
                "g01_bad", "g02_fanout_wrong", "g03_time_cookbook", "g04_scenarios"]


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
    """Call a Databricks REST API as the current user (used for Genie, Domains, Pages)."""
    return w.api_client.do(method, path, body=body, query=query)


def api_once(method, path, body=None):
    """Like api(), but a single attempt with no automatic retries.
    The SDK retries 429 responses for up to 5 minutes; quota errors such as the account's domain limit
    also come back as 429, so creates that can hit a quota use this to fail fast with the real message."""
    import requests
    r = requests.request(method, f"{w.config.host}{path}", json=body, timeout=60,
                         headers={**w.config.authenticate(), "Content-Type": "application/json"})
    if r.status_code >= 300:
        try:
            msg = r.json().get("message", r.text)
        except Exception:
            msg = r.text
        raise Exception(f"{r.status_code} {msg[:300]}")
    return r.json() if r.text.strip() else {}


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




DOMAIN_ROOT = "AIBI Workshop"   # shared root domain (facilitator-created, optional)
DOMAIN_SUBS = ["Sales", "Finance", "Supply Chain"]


def setup_my_domains():
    """Create (or reuse) your personal domains 'AIBI Workshop (<you>)' with subdomains '<Sub> (<you>)'.

    Domains are backed by ACCOUNT-WIDE governed tags, so every name carries your user name. Creates are single
    attempts (api_once); if one fails (no permission, account domain quota) this run's partial work is rolled back
    and it falls back to the facilitator's shared domains, or to the General domain.
    Returns (mode, {sub: domain dict}); mode is 'personal', 'shared' or 'general'. Saves what you own in your config."""
    from urllib.parse import quote
    root_key = f"{DOMAIN_ROOT} ({ME})"
    keys = {s: f"{root_key}/{s} ({ME})" for s in DOMAIN_SUBS}
    owned_tags, new_tags, new_domains = set(CFG.get("my_tag_policies", [])), [], []

    def tag_exists(key):
        try:
            api("GET", f"/api/2.1/tag-policies/{quote(key, safe='')}")
            return True
        except Exception:
            return False

    def ensure(key, desc, parent_id=None):
        if not tag_exists(key):
            api_once("POST", "/api/2.1/tag-policies", body={"tag_key": key, "description": desc})
            new_tags.append(key)
        d = find_domain(key, refresh=True)
        if not d:
            d = api_once("POST", "/api/2.0/domains", body={"tag_key": key, "description": desc,
                                                          **({"parent_domain_id": parent_id} if parent_id else {})})
            new_domains.append(d["name"])
        return d

    try:
        root = ensure(root_key, f"AI/BI workshop domain of {USER}.")
        domain_of = {s: ensure(keys[s], f"{s} metrics of the AI/BI workshop ({USER}).", root["domain_id"]) for s in DOMAIN_SUBS}
        mode = "personal"
        save_config(my_domains=[root["name"]] + [domain_of[s]["name"] for s in DOMAIN_SUBS],
                    my_tag_policies=sorted(owned_tags | set(new_tags)))
    except Exception as e:
        msg = str(e).splitlines()[0]
        print("ℹ️ " + ("This account has reached its maximum number of Discover domains." if "maximum allowed number of domains" in msg
                       else f"Can't create personal domains ({msg[:200]})."))
        for name in reversed(new_domains):
            try:
                api("DELETE", f"/api/2.0/{name}")
            except Exception:
                pass
        for key in reversed(new_tags):
            try:
                api("DELETE", f"/api/2.1/tag-policies/{quote(key, safe='')}")
            except Exception:
                pass
        shared = {s: find_domain(f"{DOMAIN_ROOT}/{s}", refresh=True) for s in DOMAIN_SUBS}
        if all(shared.values()):
            mode, domain_of = "shared", shared
        else:
            g = general_domain_name()
            if not g:
                raise Exception("No domain available for Pages. Ask your facilitator to create the AIBI Workshop domains.")
            mode, domain_of = "general", {s: {"name": g, "tag_key": None} for s in DOMAIN_SUBS}
    save_config(domain_mode=mode, domain_root=root_key if mode == "personal" else DOMAIN_ROOT)
    print(f"Mode: {mode.upper()}")
    for s in DOMAIN_SUBS:
        print(f"  {s:13s} → {domain_of[s].get('tag_key') or 'General domain'}")
    return mode, domain_of



def require(*objects):
    """Fail early with a helpful message if prerequisite objects from earlier notebooks are missing."""
    missing = [o for o in objects if not spark.catalog.tableExists(mv(o) if o in METRIC_VIEWS else f"{FQ_PLAIN}.{o}")]
    if missing:
        raise Exception(f"Missing {missing} in {FQ_PLAIN}. Run 01_Setup_and_Agenda and 02_Metric_Views first.")


_SQL_WORDS = {"filter", "where", "and", "or", "not", "in", "is", "null", "case", "when", "then", "else", "end", "as",
              "distinct", "true", "false", "like", "ilike", "between", "interval", "date", "timestamp", "day", "days",
              "month", "months", "year", "years", "over", "asc", "desc", "nulls", "first", "last", "rlike"}


def metric_view_spec(view):
    """Return the parsed YAML spec of a metric view in your schema."""
    import yaml
    ddl = spark.sql(f"SHOW CREATE TABLE {mvq(view)}").first()[0]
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


print(f"user {USER} · catalog {CATALOG} · schema {SCHEMA} · warehouse {WAREHOUSE_ID}\n"
      f"your metric views are named <name>_{ME}; in %sql cells use e.g. FROM IDENTIFIER(sales_mv)")
