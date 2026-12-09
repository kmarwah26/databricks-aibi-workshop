# Databricks AI/BI workshop: Metric Views, Genie, Dashboards and Apps

A hands-on workshop that goes from raw tables to **certified business metrics**, then puts them to work in a **Genie Agent**, an **AI/BI dashboard** and a **Databricks App**. Everything runs from self-contained Databricks notebooks with embedded diagrams, and many people can run the same notebooks at the same time without stepping on each other.

![Workshop agenda](images/00_agenda.png)

## The scenario

*Distribuidora Brasil* is a fictional B2B distributor that sells AB InBev, PepsiCo and Mondelez products to about 5,000 Brazilian retailers (supermarkets, convenience stores, bars & restaurants, cash & carry, pharmacies) from 7 distribution centres.

The setup notebook generates the data: synthetic, deterministic (everyone gets the same numbers), Jan 2023 – Nov 2026, in BRL. It has five tables (`sales`, `customers`, `products`, `sales_targets`, `receivables_snapshots`) and some stories to discover along the way:

* Summer and Carnival beer peaks, Easter chocolate, a World Cup spike in June–July 2026
* Regions that miss their targets
* **CD Recife** loses its main carrier in Feb–May 2026 and on-time-in-full (OTIF) delivery collapses from 84% to 61%
* **CD Manaus** opens a river-route hub in July 2025 and halves its late deliveries
* Every December the network slips with the Christmas peak

## The notebooks

Run them in order.

| Notebook | What you do |
|---|---|
| `01_Setup_and_Agenda` | Pick your catalog once; your own schema and the data are created for you |
| `02_Metric_Views` | Start from two business problems, build three certified metric views (`sales_metrics`, `plan_vs_actual_metrics`, `fulfillment_metrics`), query them with `MEASURE()`, answer the business problems, materialize one for speed, certify them and learn their limits |
| `02b_Metric_Views_Best_Practices` | Four best practices (customer grain, time comparisons, balances, performance), each with the YAML to copy, plus notes on fan-out and reusing views |
| `03_Genie_Self_Service` | Build one Genie Agent on the certified views, apply the best practices and score it with benchmarks (English and Portuguese) |
| `04_AIBI_Dashboards` | Build the *Commercial Overview* dashboard, extend it with Genie Code, and talk to it with Genie |
| `05_Databricks_Apps` | Deploy *Sales Pulse*, a Streamlit app that reads the metric views as the user and writes requests as the app |

## Quick start

1. **Import** the workshop into one workspace folder. Pick whichever is easiest; no Git integration is needed:
   * **`.dbc` file (simplest):** download [`dist/aibi_workshop.dbc`](dist/aibi_workshop.dbc), then in the workspace go to *Workspace → (a folder) → ⋮ → Import → File* and drop the file in. It adds a folder with all eight notebooks.
   * **Databricks CLI:** `databricks workspace import-dir notebooks /Workspace/Shared/aibi_workshop`
   * **Git folder:** clone this repo into a Git folder and open `notebooks/`.

   Keep `00_Config` and `00_Datagen` in the same folder as the other notebooks: every notebook loads them with `%run`.
2. Open **`01_Setup_and_Agenda`** on serverless compute, run the first cell, type your **catalog** in the widget at the top and run the rest. Leave the *Schema* widget blank.
3. Work through `02` → `02b` → `03` → `04` → `05`. Each notebook starts with a config cell that picks up your settings.

## Requirements

| | Needed for |
|---|---|
| Unity Catalog, with `USE CATALOG` + `CREATE SCHEMA` on the workshop catalog | everything |
| Serverless notebook compute (or DBR 17.3 LTS+) | all notebooks |
| A serverless SQL warehouse (`CAN USE`) | Genie, dashboards, apps |
| Permission to create Databricks Apps | `05_Databricks_Apps` |

Some metric view features depend on the runtime (window `offset`, composed views, certification tags, materialization). Dry-run `01` and `02` on the event workspace beforehand.

## Many people, one set of notebooks

Everything an attendee creates carries their user name, so a whole room can share one copy of the notebooks:

| Object | Name |
|---|---|
| Schema | `aibi_wshp_<user>` (worked out from the signed-in user; a typed schema must start with it) |
| Metric views | `sales_metrics_<user>`, `plan_vs_actual_metrics_<user>`, … In `%sql` cells they're reached through per-session SQL variables, e.g. `FROM IDENTIFIER(sales_mv)` |
| Genie Agent | `Distribuidora Brasil Analyst (<user>)` |
| Dashboard | `Commercial Overview - <user>` |
| App | `sales-pulse-<user>` |

Each attendee's settings and the IDs of what they created are saved in `/Workspace/Users/<user>/.aibi_workshop/config.json`. The notebooks only ever replace objects listed there.

## After the workshop

Per attendee:
* Drop the schema: `DROP SCHEMA <catalog>.aibi_wshp_<user> CASCADE`
* Delete the Genie Agent, the dashboard and the `sales-pulse-<user>` app (*Compute → Apps*)

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Missing [...] Run 01_Setup_and_Agenda and 02_Metric_Views first` | Run `02_Metric_Views`; later notebooks use its metric views |
| Genie Agent creation fails with *"Table … does not exist"* | The metric views were dropped; re-run `02_Metric_Views` |
| A dashboard page you made with Genie Code disappeared | Re-running the build cell in `05` recreates the dashboard; re-run the prompts |

## Repository layout

```
notebooks/          ← import this folder: 6 workshop notebooks + 00_Config and 00_Datagen (helpers, run with %run); diagrams are embedded
dist/               aibi_workshop.dbc: the same notebooks as one file, for workspaces without Git
apps/sales_pulse/   sample Databricks App (Streamlit) and a databricks.yml bundle
images/             all diagrams (SVG source + PNG)
tools/              generators: diagrams.py → render_png.py → build_notebooks.py; notebook content lives in tools/nb/
```

### Changing the content

Edit the notebook content in `tools/nb/*.py` and the diagrams in `tools/diagrams.py`, then rebuild:

```bash
python3 tools/diagrams.py && python3 tools/render_png.py && python3 tools/build_notebooks.py
```

To refresh `dist/aibi_workshop.dbc`, import `notebooks/` into a workspace folder named `aibi_workshop` and export that folder as *DBC Archive* (`databricks workspace export <folder> --format DBC --file dist/aibi_workshop.dbc`).

`render_png.py` uses headless Google Chrome; set `CHROME=/path/to/chrome` if it isn't in the default macOS location.

## Notes

* Product names as of December 2026: Genie Spaces are now **Genie Agents**; Databricks Asset Bundles are now **Declarative Automation Bundles** (the CLI is still `databricks bundle …`); metric view YAML 1.1 uses `fields:` for dimensions.
* All data is synthetic. Company and brand names are used only to make the scenario realistic; no real sales, customer or supplier data is included.
* This is workshop material, provided as is. It is not an official Databricks product.
