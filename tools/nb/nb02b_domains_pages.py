NAME = "02b_Domains_and_Pages"

CELLS = [
("md", """
# Module 1b · Domains & Pages
Organise the certified metric views from `02_Metric_Views` the way the business thinks (**domains**), and write down what each KPI means (**Pages**).

{{img:01_domains_pages}}

* A **domain** is a business area on the **Discover** page (Sales, Finance, Supply Chain). A metric view joins a domain when it carries the domain's **governed tag**.
* A **Page** is the governed business definition of a term: what "OTIF" means, how it is calculated, who owns it. Genie One cites Pages in its answers.

**Run `02_Metric_Views` first.** This notebook tags the views it created.
"""),
("run", "./00_Config"),
("md", """
---
## 1. Many people, one notebook: how nobody collides
Everyone in the room runs this same notebook, and some of what it creates is **account-wide**:

| Object | Scope | What would clash | What this notebook does |
|---|---|---|---|
| Governed tag & domain | **Account-wide**, one domain per tag key | 30 people creating `AIBI Workshop/Sales` | Each person gets a **personal root domain** `AIBI Workshop (<you>)` with subdomains `Sales (<you>)`, `Finance (<you>)` and `Supply Chain (<you>)`, so you can spot yours in Discover at a glance |
| Metric view | Your schema | Everyone's views look alike in Discover and search | Your views are named `<view>_<you>` (e.g. `sales_metrics_<you>`), and only your own are tagged |
| Page | Inside a domain, names aren't unique | 30 "Net Revenue" pages side by side | Pages go into your own domains. In a shared domain they get a ` (<you>)` suffix |
| Re-runs | | Deleting someone else's work | Saves the IDs of what **you** created in your workshop settings and only ever replaces those |

Creating domains needs permission to create governed tags plus **MANAGE DISCOVER**, and each person uses **4 domains** of the account's domain quota. If you can't create them, the notebook rolls back what it started and falls back automatically:
1. **personal**: your own domains (preferred).
2. **shared**: the facilitator's `AIBI Workshop/...` domains, if they exist. Pages are suffixed with your name.
3. **general**: no workshop domains at all. Draft Pages go to the account's *General* domain, suffixed with your name, and views aren't tagged.
"""),
("py", r'''
require("sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics")

SHARED_ROOT = "AIBI Workshop"                     # optional, pre-created by the facilitator
MY_ROOT = f"{SHARED_ROOT} ({ME})"                 # your personal root domain, e.g. AIBI Workshop (ana_silva)
SUBS = ["Sales", "Finance", "Supply Chain"]
MY_SUB = {s: f"{MY_ROOT}/{s} ({ME})" for s in SUBS}   # e.g. AIBI Workshop (ana_silva)/Sales (ana_silva)
DESCRIPTIONS = {
    "root": f"AI/BI workshop domain of {USER}: certified metric views and business terms of Distribuidora Brasil.",
    "Sales": f"Net revenue, margin, cases, active customers and supplier scorecards ({USER}).",
    "Finance": f"Plan vs. actual, targets and receivables ({USER}).",
    "Supply Chain": f"OTIF, fill rate, late deliveries and returns ({USER}).",
}
print(f"Your domains: '{MY_ROOT}' with subdomains " + ", ".join(f"'{s} ({ME})'" for s in SUBS))
'''),
("md", """
---
## 2. Create your domains
Each domain needs a **governed tag** with the same key (an account-level tag policy). The cell below creates the tag and the domain, and reuses them if they exist from an earlier run. Your root domain lists you as business owner.
"""),
("py", r'''
from urllib.parse import quote


def tag_exists(key):
    try:
        api("GET", f"/api/2.1/tag-policies/{quote(key, safe='')}")
        return True
    except Exception:
        return False


created_tags = set(CFG.get("my_tag_policies", []))
new_tags, new_domains = [], []              # created in THIS run: rolled back if a later step fails


def ensure(key, desc, parent_id=None):
    """Create (or reuse) the governed tag `key` and the domain backed by it. Single attempts, no retries."""
    if not tag_exists(key):
        api_once("POST", "/api/2.1/tag-policies", body={"tag_key": key, "description": desc})
        new_tags.append(key)
    d = find_domain(key, refresh=True)
    if not d:
        d = api_once("POST", "/api/2.0/domains",
                     body={"tag_key": key, "description": desc, **({"parent_domain_id": parent_id} if parent_id else {})})
        new_domains.append(d["name"])
    return d


domain_of, mode = {}, None
try:
    root = ensure(MY_ROOT, DESCRIPTIONS["root"])
    for s in SUBS:
        domain_of[s] = ensure(MY_SUB[s], DESCRIPTIONS[s], root["domain_id"])
    mode = "personal"
    created_tags.update(new_tags)
    save_config(my_domains=[root["name"]] + [domain_of[s]["name"] for s in SUBS])
except Exception as e:
    msg = str(e).splitlines()[0]
    if "maximum allowed number of domains" in msg:
        print("ℹ️ This account has reached its maximum number of Discover domains, so personal domains can't be created.\n"
              "   Ask an admin to delete unused domains, or use the shared AIBI Workshop domains.")
    else:
        print(f"ℹ️ Can't create personal domains ({msg[:200]})")
    for name in reversed(new_domains):      # roll back this run's partial work
        try:
            api("DELETE", f"/api/2.0/{name}")
        except Exception:
            pass
    for key in reversed(new_tags):
        try:
            api("DELETE", f"/api/2.1/tag-policies/{quote(key, safe='')}")
        except Exception:
            pass
    shared = {s: find_domain(f"{SHARED_ROOT}/{s}", refresh=True) for s in SUBS}
    if all(shared.values()):
        mode, domain_of = "shared", shared
    else:
        mode, g = "general", general_domain_name()
        if not g:
            raise Exception("No domain available for Pages. Ask your facilitator to create the AIBI Workshop domains.")
        domain_of = {s: {"name": g, "tag_key": None} for s in SUBS}
save_config(domain_mode=mode, domain_root=MY_ROOT if mode == "personal" else SHARED_ROOT,
            my_tag_policies=sorted(created_tags))

print(f"\nMode: {mode.upper()}")
for s in SUBS:
    d = domain_of[s]
    print(f"  {s:13s} → {d.get('tag_key') or 'General domain'}  ({d.get('name')})")
'''),
("md", """
---
## 3. Put your metric views into the domains
Tagging a view with the domain's key is all it takes. Your views are in your own schema, so your tags never touch anyone else's objects. Views built later (`sales_trends` in `05_Genie_Self_Service`, and `abinbev_sales_metrics` and `receivables_metrics` in the Deep Dive) are tagged if they already exist. Re-run this notebook after building them.
"""),
("py", r'''
DOMAIN_OF = {"sales_metrics": "Sales", "sales_trends": "Sales", "abinbev_sales_metrics": "Sales",
             "plan_vs_actual_metrics": "Finance", "receivables_metrics": "Finance",
             "fulfillment_metrics": "Supply Chain"}

for view, key in CFG.get("my_view_tags", []):     # undo tags from an earlier run (e.g. another mode)
    try:
        spark.sql(f"ALTER VIEW {mvq(view)} UNSET TAGS ('{key}')")
    except Exception:
        pass

tagged = []
for view, sub in DOMAIN_OF.items():
    key = domain_of[sub].get("tag_key")
    if not spark.catalog.tableExists(mv(view)):
        continue
    if not key:
        print(f"⏭️  {mv_name(view):40s} not tagged (no workshop domain)")
        continue
    try:
        spark.sql(f"ALTER VIEW {mvq(view)} SET TAGS ('{key}')")
        tagged.append((view, key))
        print(f"🏷️  {mv_name(view):40s} → {key}")
    except Exception as e:
        print(f"⚠️ {mv_name(view)}: {str(e).splitlines()[0][:160]} (you need ASSIGN on tag '{key}')")
save_config(my_view_tags=tagged)
'''),
("md", """
---
## 4. Write the business definitions as Pages
One draft Page per key metric. Each Page names its owner and points to the certified metric view and measure that implement it. Re-running the cell replaces **your** drafts and nobody else's.
"""),
("py", r'''
SUFFIX = "" if mode == "personal" else f" ({ME})"
PAGES = [
    ("Net Revenue", "Sales", ["faturamento", "receita"], "Value after discounts in BRL, cancelled orders excluded.", "sales_metrics", "net_revenue"),
    ("Gross Margin %", "Sales", ["margem"], "(Net revenue - cost of goods sold) / net revenue.", "sales_metrics", "gross_margin_pct"),
    ("Year-over-year growth", "Sales", ["YoY", "crescimento anual"], "Net revenue this month vs. the same month last year.", "sales_trends", "yoy_growth_pct"),
    ("Target Attainment", "Finance", ["atingimento"], "Actual net revenue / FP&A target for the same region and month.", "plan_vs_actual_metrics", "attainment"),
    ("OTIF", "Supply Chain", ["on time in full"], "Share of delivered lines that arrived on time and with all cases ordered.", "fulfillment_metrics", "otif_rate"),
]

for name in CFG.get("page_names", []):            # only the drafts YOU created earlier
    try:
        api("DELETE", f"/api/2.0/knowledge/{name}")
    except Exception:
        pass

created = []
for title, sub, syn, desc, view, measure in PAGES:
    if not spark.catalog.tableExists(mv(view)):
        continue
    body = (f"## Definition\n{desc}\n\n## How it is calculated\nCertified metric view `{mv(view)}`, measure `{measure}`.\n\n"
            f"## Owner\n{USER} (AI/BI workshop)")
    p = api("POST", "/api/2.0/knowledge/pages", body={"domain": domain_of[sub]["name"], "display_name": title + SUFFIX,
            "description": desc, "synonyms": syn, "body": body, "state": "DRAFT"})
    created.append(p["name"])
    print(f"📄 '{title + SUFFIX}' → {domain_of[sub].get('tag_key') or 'General'} (draft)")
save_config(page_names=created)
'''),
("md", """
👉 Open **Discover → Domains** and find `AIBI Workshop (<you>)`. Look at the subdomains, the tagged metric views and the draft Pages.

* Everything here is a **draft**. Publishing a domain or Page makes it visible to the whole account, so in a shared workshop leave them as drafts. In a real rollout, a domain owner adds sections (*Certified metric views*, *Genie Agents*, *Business terms*) and publishes.
* In production there is **one** Sales domain, owned by the business, and the Page names have no suffix. Personal domains are only a workshop device.

"""),
("md", """
## ✅ Check your understanding
1. Why does a metric view show up in a domain without any change to its YAML?
2. Which of the objects in this notebook are account-wide, and how did we keep them from clashing?
3. What's the difference between a measure's `comment` in the YAML and a Page?

📚 [Domains](https://docs.databricks.com/aws/en/uc-semantics/domains) · [Pages](https://docs.databricks.com/aws/en/uc-semantics/pages)

➡️ Next: **`04_AIBI_Dashboards`**
"""),
]
