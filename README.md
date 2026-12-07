# AI/BI onsite workshop: Metric Views, Dashboards, Genie, Apps

Self-contained Databricks notebooks with key concepts, embedded diagrams, hands-on labs and facilitator notes.

**Scenario:** *Distribuidora Brasil*, a fictional B2B distributor selling AB InBev, PepsiCo and Mondelez products to ~5,000 Brazilian retailers (supermarkets, convenience stores, bars & restaurants, cash & carry, pharmacies) from 7 distribution centres. The data is synthetic and deterministic, generated in `01_Setup_and_Agenda` (Jan 2023 – Nov 2026, BRL). It covers sales, supply chain (OTIF, fill rate, returns, inventory) and finance (targets, invoices, receivables).
The *Ontology Builder* topic is **out of scope** because the feature is still in development. Metric Views get the full 40-minute slot instead.

## Agenda

Breaks happen whenever the room needs them, so the agenda lists durations only.

| Notebook | Module | Min |
|---|---|---|
| `01_Setup_and_Agenda` | Welcome, one-time setup, dataset | 5 |
| `02_Metric_Views` | Business problems · semantic layer · MEASURE() · three certified views · certification · Power BI · reconciliation | 40 |
| `02b_Domains_and_Pages` | Personal Discover domains, tagging, draft Pages (multi-user safe) | 10 |
| `03_Metric_Views_Deep_Dive` | Reference: YAML, joins, windows, composability, materialization, governance, troubleshooting, Power BI | self-study |
| `04_AIBI_Dashboards` | Foundations · design · interactivity · publishing (+ design guide appendix) | 25 |
| `05_Genie_Self_Service` | Genie Agents on metric views · context (incl. the `sales_trends` window-measure view) · benchmarks · operations | 35 |
| `06_Databricks_Apps` | Use cases · build/deploy · auth · operations (+ patterns appendix) | 25 |

Every metric view is named after its owner (`sales_metrics_<user>`, in schema `aibi_wshp_<user>`). `%sql` cells reach it through a per-session SQL variable, e.g. `FROM IDENTIFIER(sales_mv)`. See `aibi_config.py`.

## Repository layout

```
notebooks/                 ← import this folder into the workspace (images are embedded)
  01_Setup_and_Agenda … 06_Databricks_Apps   (7 notebooks, incl. 02b_Domains_and_Pages)
  aibi_config.py, aibi_datagen.py   shared helpers imported by the notebooks (keep them in the same folder)
apps/sales_pulse/          sample Databricks App (Streamlit) + databricks.yml bundle for module 4
images/                    all diagrams (SVG source + PNG)
tools/                     generators: diagrams.py → render_png.py → build_notebooks.py (content in tools/nb/)
```

## Before the workshop (facilitator checklist)

1. **Import** the `notebooks/` folder into a shared workspace folder (Workspace → Import, or `databricks workspace import-dir notebooks /Workspace/Shared/bees_workshop`). Keep all notebooks and `aibi_config.py` in the **same folder**.
2. **Compute:** attendees use serverless notebook compute, or DBR 17.3 LTS+. You need a **serverless SQL warehouse** for dashboards, Genie and apps.
3. **Permissions:** attendees need `USE CATALOG` + `CREATE SCHEMA` on the target catalog (default `main`, changeable via widget). Each attendee gets their own schema `aibi_wshp_<user>`. Attendees enter the catalog once in `01_Setup_and_Agenda`. Everything else reads the saved settings.
4. **System tables** (monitoring cells in modules 3–4): grant `SELECT` on `system.query.history`, `system.billing.*`, `system.compute.*`, `system.access.audit`, or present those cells from an admin screen.
5. **Dry-run `01_Setup_and_Agenda`** (~2 min) and `02_Metric_Views` end-to-end on the event workspace. Some features depend on the runtime: window `offset`, composed metric views, SQL certification tagging and materialization. The cells catch those failures and print a note.
6. **Apps demo (module 4):** pre-deploy `apps/sales_pulse` (update `METRIC_VIEW` / `REQUESTS_TABLE` in `app/app.yaml`, add the `sql-warehouse` resource, enable the `sql` user scope, grant the app service principal as shown in the notebook).
7. **Genie (module 3):** optionally pre-build a reference Genie Agent so slower attendees can follow along.
8. **Discover domains (`02b_Domains_and_Pages`):** domains are backed by **account-wide** governed tags, so the notebook gives every attendee a personal root domain `AIBI Workshop (<user>)` with subdomains `Sales (<user>)`, `Finance (<user>)` and `Supply Chain (<user>)`, and only touches objects whose IDs it saved for that user. This needs permission to create governed tags plus `MANAGE DISCOVER`. If attendees don't have them, either grant them or pre-create shared domains `AIBI Workshop/Sales`, `/Finance`, `/Supply Chain` and grant **ASSIGN** on those tags. The notebook then uses them and suffixes Page names with the user name. Without either, Pages go to the General domain as drafts.
9. **After the workshop:** drop the `aibi_wshp_*` schemas. Remove each attendee's `AIBI Workshop (<user>)` domains, governed tags and draft Pages (IDs are saved in `/Workspace/Users/<user>/.aibi_workshop/config.json`; a dedicated clean-up notebook is planned). Delete the "Commercial Performance (…)" and "Supply Chain Ops (…)" Genie Agents, the draft dashboards, the draft Pages and any `sales-pulse-*` apps.

## Regenerating content

Edit content in `tools/nb/*.py` and diagrams in `tools/diagrams.py`, then run:

```bash
python3 tools/diagrams.py && python3 tools/render_png.py && python3 tools/build_notebooks.py
```

(`render_png.py` uses headless Google Chrome. Set `CHROME=/path/to/chrome` if it isn't in the default macOS location.)

## Notes on product naming (as of Dec 2026)

* Genie Spaces are now **Genie Agents**. They have Chat mode and Agent mode (formerly Research Agent).
* Databricks Asset Bundles are now **Declarative Automation Bundles**. The CLI is still `databricks bundle …`.
* Metric view YAML 1.1 uses `fields:` for dimensions.
