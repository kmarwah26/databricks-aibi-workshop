NAME = "02b_Domains_and_Pages"

CELLS = [
("md", """
# Module 1b · Domains & Pages
Organise the certified metric views from `02_Metric_Views` the way the business thinks (**domains**), and write down what each KPI means (**Pages**).

{{img:01_domains_pages}}

* A **domain** is a business area on the **Discover** page (Sales, Finance, Supply Chain). A metric view joins a domain when it carries the domain's **governed tag**.
* A **Page** is the governed business definition of a term: what "OTIF" means, how it is calculated, who owns it. Genie One cites Pages in its answers.

**Run `02_Metric_Views` first.**
"""),
("run", "./00_Config"),
("md", """
---
## 1. Create your domains
Governed tags and domains are **account-wide**, and everyone in the room runs this notebook. So everything you create carries your user name: `AIBI Workshop (<you>)` with subdomains `Sales (<you>)`, `Finance (<you>)` and `Supply Chain (<you>)`. If you can't create domains (permission or the account's domain quota), the notebook falls back to the facilitator's shared domains, or to the *General* domain.
"""),
("py", r'''
require("sales_metrics", "plan_vs_actual_metrics", "fulfillment_metrics")
mode, domain_of = setup_my_domains()
'''),
("md", """
---
## 2. Put your metric views into the domains
Tagging a view with the domain's key is all it takes. No change to the YAML.
"""),
("py", r'''
DOMAIN_OF = {"sales_metrics": "Sales", "plan_vs_actual_metrics": "Finance", "fulfillment_metrics": "Supply Chain"}

for view, sub in DOMAIN_OF.items():
    key = domain_of[sub].get("tag_key")
    if key:
        spark.sql(f"ALTER VIEW {mvq(view)} SET TAGS ('{key}')")
        print(f"🏷️  {mv_name(view):40s} → {key}")
save_config(my_view_tags=[(v, domain_of[s]["tag_key"]) for v, s in DOMAIN_OF.items() if domain_of[s].get("tag_key")])
'''),
("md", """
---
## 3. Write the business definitions as Pages
One draft Page per domain, pointing to the certified view and measure that implement it. Re-running replaces **your** drafts only.
"""),
("py", r'''
SUFFIX = "" if mode == "personal" else f" ({ME})"
PAGES = [
    ("Net Revenue", "Sales", ["faturamento", "receita"], "Value after discounts in BRL, cancelled orders excluded.", "sales_metrics", "net_revenue"),
    ("Target Attainment", "Finance", ["atingimento"], "Actual net revenue / FP&A target for the same region and month.", "plan_vs_actual_metrics", "attainment"),
    ("OTIF", "Supply Chain", ["on time in full"], "Share of delivered lines that arrived on time and with all cases ordered.", "fulfillment_metrics", "otif_rate"),
]
for name in CFG.get("page_names", []):            # your drafts from an earlier run
    try:
        api("DELETE", f"/api/2.0/knowledge/{name}")
    except Exception:
        pass
created = []
for title, sub, syn, desc, view, measure in PAGES:
    body = f"## Definition\n{desc}\n\n## How it is calculated\nMetric view `{mv(view)}`, measure `{measure}`.\n\n## Owner\n{USER}"
    p = api("POST", "/api/2.0/knowledge/pages", body={"domain": domain_of[sub]["name"], "display_name": title + SUFFIX,
            "description": desc, "synonyms": syn, "body": body, "state": "DRAFT"})
    created.append(p["name"])
    print(f"📄 '{title + SUFFIX}' (draft)")
save_config(page_names=created)
'''),
("md", """
👉 Open **Discover → Domains** and find `AIBI Workshop (<you>)`: your subdomains, tagged metric views and draft Pages.

Everything here stays a **draft**, because publishing makes it visible to the whole account. In production there is **one** Sales domain owned by the business, and no name suffixes.

➡️ Next: **`04_Genie_Self_Service`**
"""),
]
