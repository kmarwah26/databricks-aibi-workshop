NAME = "guides/G06_MV_Governance_Domains_Pages_Lifecycle"

CELLS = [
("md", """
# G06 · Governance: certify, organise, document, version
{{img:01_mv_lifecycle}}

* **Certify or deprecate** with the governed tag `system.certification_status`. Badges show in Catalog Explorer, Discover, dashboards and Genie.
* **Grant** `SELECT` on the metric view only. Consumers don't need access to the raw tables.
"""),
("run", "../00_Config"),
("py", r'''
# certify one view and deprecate another (built in Parts 3 and 4), show the tags, then undo the deprecation
for view, status in [("receivables_metrics", "certified"), ("abinbev_sales_metrics", "deprecated")]:
    if spark.catalog.tableExists(f"{FQ_PLAIN}.{view}"):
        spark.sql(f"ALTER VIEW {FQ}.{view} SET TAGS ('system.certification_status' = '{status}')")
    else:
        print(f"⏭️ {view} not found: run Part {3 if view.startswith('receivables') else 4} first")
sql(f"""SELECT table_name, tag_name, tag_value FROM `{CATALOG}`.information_schema.table_tags
        WHERE schema_name = '{SCHEMA}' ORDER BY table_name, tag_name""")
if spark.catalog.tableExists(f"{FQ_PLAIN}.abinbev_sales_metrics"):
    spark.sql(f"ALTER VIEW {FQ}.abinbev_sales_metrics UNSET TAGS ('system.certification_status')")
'''),
("md", """
### Domains and Pages
See **`02b_Domains_and_Pages`**: it tags views into domains and drafts Pages, with each attendee working in their own namespace.
"""),
("md", """
### Lineage
Unity Catalog records which tables feed each metric view, and which dashboards and Genie Agents read it.
"""),
("py", r'''
try_sql(f"""
SELECT source_table_full_name, target_table_full_name, MAX(event_time) AS last_seen
FROM system.access.table_lineage
WHERE target_table_full_name LIKE '{FQ_PLAIN}.%' AND event_time >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY last_seen DESC LIMIT 20""", note="needs SELECT on system.access.table_lineage")
'''),
("md", """
### Versioning in practice
* Keep one YAML file per metric view in Git. CI runs `CREATE OR REPLACE` plus a reconciliation test per environment.
* **Additive change** (new measure): just redeploy. **Breaking change** (rename, new grain): publish `…_v2`, deprecate the old view, use lineage to move consumers.
"""),
]
