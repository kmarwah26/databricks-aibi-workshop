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
PARTS = [("g01_mv_yaml", 1), ("g02_mv_joins", 2), ("g03_mv_windows", 3), ("g04_mv_compose", 4),
         ("g05_mv_materialization", 5), ("g06_mv_governance", 6), ("g07_mv_troubleshooting", 7), ("g12_mv_powerbi", 8)]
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
# Metric Views — Deep Dive (reference)
Everything beyond the 40-minute session, in one place. Run the config cell first. After that, each **Part** is independent: jump to what you need, or run top to bottom (~25 min). Parts reuse the metric views built in `02_Metric_Views`.

| Part | Topic |
|---|---|
| 1 | YAML reference & authoring: every key, naming, semantic metadata, format gallery, YAML gotchas |
| 2 | Joins & data modeling: star/snowflake, `rely`, **fan-out demo**, `one_to_many`, multi-grain facts, join tests |
| 3 | Window measures cookbook: MoM, YoY, rolling, YTD/QTD, leading, rolling distinct, **semi-additive balances** |
| 4 | Composability, parameters & wildcards: layered semantic layer |
| 5 | Materialization & performance: design, verification, other levers |
| 6 | Governance: permissions, certification, lineage, CI/CD & versioning (domains & Pages: `02b_Domains_and_Pages`) |
| 7 | Troubleshooting & anti-patterns: errors and wrong-number patterns with reproductions |
| 8 | **Power BI**: publish metric views as a governed semantic model (Beta) |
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
                cells += appendix(load(m), f"Part {n} · ")
        write(name, cells)


if __name__ == "__main__":
    build_all()
