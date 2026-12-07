NAME = "facilitator/F01_Facilitator_Setup"

CELLS = [
("md", """
# Facilitator appendix · environment setup (run once before the workshop, as an admin/curator)
Attendees **can't create catalogs**, so the facilitator prepares the environment:

| Step | What | Needs |
|---|---|---|
| 1 | Choose the workshop **catalog** and grant attendees `USE CATALOG` + `CREATE SCHEMA` **or** pre-create one schema per attendee | Catalog owner / `MANAGE` |
| 2 | Grant `CAN USE` on a serverless SQL warehouse | Warehouse `CAN MANAGE` |
| 3 | Create the **governed tags** and **Discover domains**: `AIBI Workshop` with subdomains *Sales*, *Finance*, *Supply Chain* | `MANAGE DISCOVER` (account/workspace admin) |
| 4 | Let attendees tag assets into the domains (`ASSIGN` on the tags) and draft Pages | Curator |
| 5 | After the workshop: clean up schemas, Genie Agents, Pages | Owner |

Attendees skip this appendix (it does nothing while `FACILITATOR_MODE = "off"`). Facilitators set the mode in the first cell below, or set `"facilitator_mode"` in config.json.
"""),
("py", r'''
# Facilitator settings - edit here (attendees leave FACILITATOR_MODE = "off"; nothing below runs then)
FACILITATOR_MODE = CFG.get("facilitator_mode", "off")      # "off" | "check" | "apply" | "cleanup"
F_CATALOG = CATALOG                                         # the workshop catalog (must already exist)
GROUP = "account users"                                     # attendee group to grant
EMAILS = []                                                 # optional: pre-create one schema per attendee
ROOT = DOMAIN_ROOT
SUBS = ["Sales", "Finance", "Supply Chain"]
MODE = FACILITATOR_MODE
CATALOG_F = F_CATALOG
print(f"facilitator mode={MODE} catalog={CATALOG_F} group={GROUP} attendees={len(EMAILS)} root={ROOT}")


def schema_for(email):
    return "aibi_wshp_" + re.sub(r"[^a-z0-9]+", "_", email.split("@")[0].lower()).strip("_")
'''),
("md", "## 1–2. Catalog, schemas & warehouse access"),
("py", r'''
if MODE == "off":
    print("Facilitator appendix skipped (FACILITATOR_MODE = 'off').")
grants = [] if MODE == "off" else [f"GRANT USE CATALOG ON CATALOG `{CATALOG_F}` TO `{GROUP}`",
          f"GRANT CREATE SCHEMA ON CATALOG `{CATALOG_F}` TO `{GROUP}`"]
pre = []
for e in (EMAILS if MODE != "off" else []):
    s = schema_for(e)
    pre += [f"CREATE SCHEMA IF NOT EXISTS `{CATALOG_F}`.`{s}` COMMENT 'AI/BI workshop sandbox for {e}'",
            f"GRANT ALL PRIVILEGES ON SCHEMA `{CATALOG_F}`.`{s}` TO `{e}`"]
for stmt in grants + pre:
    if MODE == "apply":
        try:
            spark.sql(stmt); print("✅", stmt)
        except Exception as ex:
            print("⚠️", stmt, "→", str(ex).splitlines()[0][:150])
    else:
        print("would run:", stmt)

whs = list(w.warehouses.list()) if MODE != "off" else []
if whs: print("\nSQL warehouses (grant the attendee group CAN USE on one of them in the UI or via permissions API):")
for x in whs:
    print(f"  {x.id}  {x.name:35s} serverless={x.enable_serverless_compute} state={x.state}")
'''),
("md", """
## 3. Governed tags & Discover domains
Domains are backed by governed tags (account-level **tag policies**). We create one root domain and three subdomains:
`AIBI Workshop`, `AIBI Workshop/Sales`, `AIBI Workshop/Finance`, `AIBI Workshop/Supply Chain`.
New domains are **drafts**. Publish them from Discover → domain → *Edit Sections → Publish* after adding sections.
"""),
("py", r'''
def all_domains():
    out, tok = [], None
    for _ in range(50):
        r = api("GET", "/api/2.0/domains", query={"page_size": 100, **({"page_token": tok} if tok else {})})
        out += r.get("domains", []); tok = r.get("next_page_token")
        if not tok:
            break
    return out


def ensure_tag_policy(key, desc):
    try:
        api("POST", "/api/2.1/tag-policies", body={"tag_key": key, "description": desc})
        print(f"✅ tag policy '{key}'")
    except Exception as e:
        m = str(e).splitlines()[0]
        print(("ℹ️ exists: " if "already" in m.lower() else "⚠️ ") + f"'{key}' {m[:160]}")


DESCRIPTIONS = {
    ROOT: "Metric views, dashboards, Genie Agents and business terms created in the AI/BI onsite workshop.",
    f"{ROOT}/Sales": "Net revenue, margin, cases, active customers and supplier scorecards (sales_metrics, sales_trends, abinbev_sales_metrics).",
    f"{ROOT}/Finance": "Plan vs. actual, targets and receivables (plan_vs_actual_metrics, receivables_metrics).",
    f"{ROOT}/Supply Chain": "OTIF, fill rate, late deliveries, returns and inventory (fulfillment_metrics, inventory_metrics).",
}

existing = {d["tag_key"]: d for d in all_domains()} if MODE != "off" else {}
if MODE == "apply":
    ensure_tag_policy(ROOT, DESCRIPTIONS[ROOT])
    if ROOT not in existing:
        try:
            existing[ROOT] = api("POST", "/api/2.0/domains", body={"tag_key": ROOT, "subtitle": "AI/BI workshop",
                                                                    "description": DESCRIPTIONS[ROOT]})
            print(f"✅ domain {ROOT}")
        except Exception as e:
            print("⚠️ domain", ROOT, str(e).splitlines()[0][:200])
    root_id = existing.get(ROOT, {}).get("domain_id")
    for s in SUBS:
        key = f"{ROOT}/{s}"
        ensure_tag_policy(key, DESCRIPTIONS[key])
        if key not in existing and root_id:
            try:
                existing[key] = api("POST", "/api/2.0/domains", body={"tag_key": key, "parent_domain_id": root_id,
                                                                       "description": DESCRIPTIONS[key]})
                print(f"✅ subdomain {key}")
            except Exception as e:
                print("⚠️ subdomain", key, str(e).splitlines()[0][:200])
for k in ([ROOT] + [f"{ROOT}/{s}" for s in SUBS]) if MODE != "off" else []:
    d = existing.get(k)
    print(f"{'✅' if d else '❌'} {k:32s} {('id=' + d['domain_id'] + ' draft=' + str(d.get('effective_draft'))) if d else 'missing'}")
'''),
("md", """
### 4. Let attendees use the domains
* **Tag assignment:** in Catalog Explorer → *Governed tags* → each `AIBI Workshop/...` tag → *Permissions* → grant **ASSIGN** to the attendee group. Without it, `ALTER VIEW … SET TAGS` fails for attendees. The notebooks catch the error and carry on.
* **Pages:** `MANAGE PAGES` is granted to all account users by default, so attendees can draft. To review before publishing, revoke it on the domain and grant it to facilitators.
* **Domain page:** add sections *Certified metric views* (search `metrics`), *Genie Agents*, *Business terms*, then **Publish**.

## 5. Clean-up after the workshop
Set `FACILITATOR_MODE = "cleanup"` to list (and drop) attendee schemas, workshop Genie Agents and draft Pages you own.
"""),
("py", r'''
if MODE == "cleanup":
    for r in spark.sql(f"SHOW SCHEMAS IN `{CATALOG_F}` LIKE 'aibi_wshp_*'").collect():
        s = r[0]
        spark.sql(f"DROP SCHEMA IF EXISTS `{CATALOG_F}`.`{s}` CASCADE"); print("🗑️ schema", s)
    tok = None
    for _ in range(50):
        r = api("GET", "/api/2.0/genie/spaces", query={"page_size": 100, **({"page_token": tok} if tok else {})})
        for sp in r.get("spaces", []):
            if sp.get("title", "").startswith(("Commercial Performance (", "Supply Chain Ops (")):
                api("DELETE", f"/api/2.0/genie/spaces/{sp['space_id']}"); print("🗑️ genie", sp["title"])
        tok = r.get("next_page_token")
        if not tok:
            break
else:
    print("Mode is not 'cleanup' - nothing deleted.")
'''),
]
