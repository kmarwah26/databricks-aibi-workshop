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


CONFIG_IMPORT = "import importlib, aibi_config\nimportlib.reload(aibi_config)   # pick up the latest saved settings\nfrom aibi_config import *"

# ---- how content modules (tools/nb/*.py) are combined into the 7 workshop notebooks -------------
PARTS = [("p1_fanout", 1), ("p2_customer_grain", 2), ("p3_time", 3), ("p4_balances", 4), ("p5_reuse", 5),
         ("p6_performance", 6)]
LAYOUT = [
    ("01_Setup_and_Agenda", "nb01_setup", []),
    ("02_Metric_Views", "nb02_metric_views", []),
    ("02b_Domains_and_Pages", "nb02b_domains_pages", []),
    ("03_Metric_Views_Deep_Dive", None, [m for m, _ in PARTS]),
    ("04_AIBI_Dashboards", "nb03_dashboards", []),
    ("05_Genie_Self_Service", "nb04_genie", []),
    ("06_Databricks_Apps", "nb05_apps", []),
]
GUIDE_LABEL = {**{f"{n:02d}" if n < 8 else "12": f"Deep Dive Part {n}" for _, n in PARTS},
               "08": "04 appendix", "09": "05 appendix", "10": "06 appendix", "11": "07 appendix"}
DEEP_DIVE_INTRO = """
# Metric Views: modeling pitfalls (reference)
`02_Metric_Views` built three views on clean, well-shaped data. Real models hit a handful of traps that return **wrong numbers without any error**. This notebook walks through the six you're most likely to meet, each the same way:

**the question** a business user asks → **the trap** (with a diagram) → **see it** (the wrong number) → **the fix** (the YAML) → **check it**.

| # | Pitfall | Symptom | Fix |
|---|---|---|---|
| 1 | **Fan-out** | Targets thousands of times too big | Join facts at a shared grain in a SQL source |
| 2 | **Wrong grain for customer questions** | Credit limit counted once per sales line | `source: customers` + `one_to_many` join |
| 3 | **Time comparisons and filters** | Last year is empty after `WHERE year = 2026` | `window` measures (evaluated before the `WHERE`) |
| 4 | **Balances summed over time** | Receivables 12× too high for a year | `semiadditive: last` |
| 5 | **Copy-pasted variants** | Two "net revenue" definitions drift apart | Compose on the certified view; parameters |
| 6 | **Slow dashboards** | Every click scans millions of rows | Cluster the source, then materialize |

Run the config cell first. Each pitfall is independent and uses the views from `02_Metric_Views`.
"""


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "nb", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CELLS


def retext(src):
    """Rename notebooks/guides to the consolidated 7-notebook layout."""
    for old, new in [("06_Cost_and_Query_Optimization", "07_Cost_and_Query_Optimization"),
                     ("05_Databricks_Apps", "06_Databricks_Apps"), ("04_Genie_Self_Service", "05_Genie_Self_Service"),
                     ("03_AIBI_Dashboards", "04_AIBI_Dashboards"), ("`00_Config`", "`aibi_config`"),
                     ("00_Config", "aibi_config")]:
        src = src.replace(old, new)
    src = src.replace("guides/ (G01–G07)", "`03_Metric_Views_Deep_Dive`").replace("G01–G07", "Deep Dive Parts 1–8")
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


def write(name, cells):
    nb = {
        "cells": [cell(k, retext(s)) for k, s in cells],
        "metadata": {
            "application/vnd.databricks.v1+notebook": {"language": "python", "notebookName": name},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }
    out = os.path.join(ROOT, "notebooks", name + ".ipynb")
    with open(out, "w") as f:
        json.dump(nb, f, indent=1)
    print(f"built {os.path.relpath(out, ROOT)}  ({len(nb['cells'])} cells, {os.path.getsize(out) // 1024} KB)")


def build_all():
    os.makedirs(os.path.join(ROOT, "notebooks"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "tools", "aibi_config.py"), os.path.join(ROOT, "notebooks", "aibi_config.py"))
    # data generator as an importable helper: statements(FQ) -> (staging, tables)
    gen = open(os.path.join(ROOT, "tools", "nb", "_datagen.py")).read()
    body = "\n".join(("    " + l) if l.strip() else l for l in gen.splitlines())
    with open(os.path.join(ROOT, "notebooks", "aibi_datagen.py"), "w") as f:
        f.write('"""Synthetic data for the AI/BI workshop (Distribuidora Brasil). Used by 01_Setup_and_Agenda."""\n\n'
                "def statements(FQ):\n" + body + "\n    return DATAGEN_SQL, FINAL_SQL\n")
    for name, main, extras in LAYOUT:
        if main:
            cells = [("py", CONFIG_IMPORT) if k == "run" else (k, s) for k, s in load(main)]
            for e in extras:
                label = "Facilitator appendix · " if e.startswith("f") else "📚 Appendix · "
                cells += appendix(load(e), label)
        else:
            cells = [("md", DEEP_DIVE_INTRO), ("py", CONFIG_IMPORT)]
            for m, n in PARTS:
                cells += appendix(load(m), f"Pitfall {n} · ")
        write(name, cells)


if __name__ == "__main__":
    build_all()
