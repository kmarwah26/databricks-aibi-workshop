"""Build Databricks-importable .ipynb notebooks from tools/nb/*.py content modules.

Each content module defines NAME (output file stem) and CELLS: a list of (kind, source) tuples
where kind is "md", "py" or "sql". In markdown, {{img:<name>}} embeds images/<name>.png inline
(base64) so the notebooks are fully self-contained after import.

Usage:  python3 tools/build_notebooks.py   (layout: see LAYOUT below)
"""
import base64
import glob
import importlib.util
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def img_tag(name):
    with open(os.path.join(ROOT, "images", name + ".png"), "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f'<img src="data:image/png;base64,{data}" alt="{name}" style="width:100%; max-width:1100px;"/>'


def lines(src):
    src = src.strip("\n")
    parts = src.split("\n")
    return [p + "\n" for p in parts[:-1]] + [parts[-1]]


def cell(kind, src):
    if kind == "md":
        src = re.sub(r"\{\{img:(\w+)\}\}", lambda m: img_tag(m.group(1)), src.strip("\n"))
        return {"cell_type": "markdown", "metadata": {}, "source": lines(src)}
    if kind == "py":  # INLINE_FILE("relative/path") pastes a repo file's code into the cell
        src = re.sub(r'#\s*INLINE_FILE\("([^"]+)"\)', lambda m: open(os.path.join(ROOT, m.group(1))).read().strip(), src)
    if kind == "py":  # FILE_CONTENT("relative/path") embeds a repo file as a Python string literal
        src = re.sub(r'FILE_CONTENT\("([^"]+)"\)',
                     lambda m: repr(open(os.path.join(ROOT, m.group(1))).read()), src)
    if kind == "sql":
        src = "%sql\n" + src.strip("\n")
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": lines(src)}


CONFIG_IMPORT = "%run ./_resources/config"

# ---- how content modules (tools/nb/*.py) are combined into the 6 workshop notebooks -------------
PARTS = [("p2_customer_grain", 1), ("p3_time", 2), ("p4_balances", 3), ("p6_performance", 4)]
LAYOUT = [
    ("01_Setup_and_Agenda", "nb01_setup", []),
    ("02_Metric_Views", "nb02_metric_views", []),
    ("02b_Metric_Views_Best_Practices", None, [m for m, _ in PARTS]),
    ("03_Genie_Self_Service", "nb04_genie", []),
    ("04_AIBI_Dashboards", "nb03_dashboards", []),
    ("05_Databricks_Apps", "nb05_apps", []),
]
GUIDE_LABEL = {**{f"{n:02d}" if n < 8 else "12": f"Best practice {n}" for _, n in PARTS},
               "08": "04 appendix", "09": "05 appendix", "10": "06 appendix", "11": "07 appendix"}
DEEP_DIVE_INTRO = """
# Module 1b · Metric Views best practices
`02_Metric_Views` built three views on clean, well-shaped data. Real models need a few more patterns. These are the four that come up most often, each with the YAML to copy.

| # | Best practice | Use it for | How |
|---|---|---|---|
| 1 | **Customer questions: start from the customer** | Credit limits, customer counts, revenue per customer | `source: customers` + `one_to_many` join to sales |
| 2 | **Time comparisons: use window measures** | Last year, last month, rolling periods, year to date | `window` measures (evaluated before the `WHERE`) |
| 3 | **Balances: take the last value, not the sum** | Receivables, stock, headcount, open orders | `semiadditive: last` |
| 4 | **Performance: cluster the source table first** | Slow dashboards on large tables | `CLUSTER BY`, then materialize if needed |

We start with a quick look at how to organise certified metrics for the business (no code), then the four practices. Run the config cell first; each practice is independent and uses the data from `01_Setup_and_Agenda`.
"""

ONTOLOGY_CELLS = [
("md", """
---
## Organise metrics for the business: domains, Pages and ontology
Certified metric views answer *how* a KPI is calculated. Business users also need to **find** it and know **what it means**. Unity Catalog's **Discover** page does that with two building blocks.

### Domains: where to find a metric
A **domain** is a business area (Sales, Finance, Supply Chain) with an owner. Metric views, dashboards and Genie agents join a domain by carrying its governed tag, so people browse by area instead of by `catalog.schema`.

{{img:02b_domains}}
"""),
("md", """
### Pages: what a metric means
A **Page** is the governed business definition of a term: definition, synonyms, owner, and a link to the metric view and measure that calculate it. The Page says *what*, the metric view says *how*.

{{img:02b_page}}
"""),
("md", """
### Together: a business ontology
An **ontology** is the shared vocabulary of the business: its terms and how they connect. Domains group the terms, Pages define them, metric views calculate them, and tables hold the data. Making this chain explicit and governed is what lets Genie turn *"on-time delivery"* into the certified OTIF, and gives everyone the same answer.

{{img:02b_ontology}}

Domains are backed by account-wide governed tags, so in production a data governance team usually sets them up once per business area.
"""),
]


CLOSING = """
---
## Also worth knowing
Two more topics, not covered hands-on here:

* **Fan-out.** Joining a coarser table (monthly targets) onto a finer one (order lines) repeats each target on every line, as you saw in Problem 2 of `02_Metric_Views`. Bring both facts to the same grain in a SQL `source` first, as `plan_vs_actual_metrics` does.
* **Variants without copy-paste.** When a team wants its own version of a view (an AB InBev scorecard, a +4% price what-if), don't copy the YAML: the copies drift apart and you're back to several answers for one KPI. Use the certified view as the `source` of the new one and reuse its measures with `MEASURE(net_revenue)`, or add **parameters** that users set at query time. [Composability](https://docs.databricks.com/aws/en/uc-semantics/metric-views/advanced-techniques#composability)

✅ Next: **`03_Genie_Self_Service`**
"""


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "nb", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CELLS


def retext(src):
    """Rename notebooks/guides to the consolidated 6-notebook layout."""
    src = src.replace("guides/ (G01–G07)", "`02b_Metric_Views_Best_Practices`").replace("G01–G07", "Best practices 1–4")
    src = re.sub(r"`?guides/G(\d\d)_[A-Za-z0-9_]+`?", lambda m: GUIDE_LABEL[m.group(1)], src)
    src = re.sub(r"\bG(0[1-9]|1[0-2])\b", lambda m: GUIDE_LABEL[m.group(1)], src)
    return src


def appendix(cells, title_prefix):
    out = []
    for i, (k, src) in enumerate(cells):
        if k == "run":
            continue
        if i == 0 and k == "md":
            body = src.strip("\n")
            body = re.sub(r"^# (G\d\d|F\d\d) · ", "# ", body)
            body = re.sub(r"^# ", f"# {title_prefix}", body, count=1)
            out.append(("md", "---\n" + body))
        else:
            out.append((k, src))
    return out


def write(name, cells, raw=False):
    nb = {
        "cells": [cell(k, s if raw else retext(s)) for k, s in cells],
        "metadata": {
            "application/vnd.databricks.v1+notebook": {"language": "python", "notebookName": os.path.basename(name)},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }
    out = os.path.join(ROOT, "notebooks", name + ".ipynb")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(nb, f, indent=1)
    print(f"built {os.path.relpath(out, ROOT)}  ({len(nb['cells'])} cells, {os.path.getsize(out) // 1024} KB)")


def build_all():
    os.makedirs(os.path.join(ROOT, "notebooks"), exist_ok=True)
    # shared helpers as small notebooks, loaded with %run (notebooks survive .dbc/.zip import; plain .py files don't)
    for f in ("aibi_config.py", "aibi_datagen.py"):
        if os.path.exists(os.path.join(ROOT, "notebooks", f)):
            os.remove(os.path.join(ROOT, "notebooks", f))
    cfg = open(os.path.join(ROOT, "tools", "aibi_config.py")).read()
    write("_resources/config", [("md", "# Shared settings\nRun by every workshop notebook with `%run ./_resources/config`. Don't run or edit it on its own."),
                        ("py", cfg)], raw=True)
    gen = open(os.path.join(ROOT, "tools", "nb", "_datagen.py")).read()
    body = "\n".join(("    " + l) if l.strip() else l for l in gen.splitlines())
    write("_resources/datagen", [("md", "# Synthetic data generator\nRun by `01_Setup_and_Agenda` with `%run ./_resources/datagen`. Defines `statements(FQ)`."),
                         ("py", "def statements(FQ):\n    \"\"\"Deterministic SQL for the Distribuidora Brasil data: (staging, final) lists of (table, query).\"\"\"\n"
                                + body + "\n    return DATAGEN_SQL, FINAL_SQL")], raw=True)
    for name, main, extras in LAYOUT:
        if main:
            cells = [(("py", CONFIG_IMPORT) if s.endswith("/config") else ("py", "%run " + s)) if k == "run" else (k, s) for k, s in load(main)]
            for e in extras:
                label = "Facilitator appendix · " if e.startswith("f") else "📚 Appendix · "
                cells += appendix(load(e), label)
        else:
            cells = [("md", DEEP_DIVE_INTRO)] + ONTOLOGY_CELLS + [("py", CONFIG_IMPORT)]
            for m, n in PARTS:
                cells += appendix(load(m), f"{n} · ")
            cells.append(("md", CLOSING))
        write(name, cells)


if __name__ == "__main__":
    build_all()
