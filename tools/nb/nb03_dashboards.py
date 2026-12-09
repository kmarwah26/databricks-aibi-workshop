NAME = "04_AIBI_Dashboards"

CELLS = [
("md", """
# Module 3 · AI/BI Dashboards
Build the **Commercial Overview** dashboard for regional sales and category managers, on top of the certified metric views from module 1.

{{img:02_dashboard_design}}
"""),
("run", "./00_Config"),
("md", """
---
## 1. Build the dashboard
* Run the cell. It creates (or updates) the dashboard in your home folder, publishes it and prints the link.
* Each dataset queries a **metric view** with `MEASURE()` and returns additive parts (net revenue, COGS = cost of goods sold, OTIF lines), so ratios like gross margin % stay correct for any filter.
"""),
("py", r'''
import json

DATASETS = {
    "kpi": ("KPIs by month, region, supplier, channel", f"""
SELECT order_month, region, supplier, channel,
       MEASURE(net_revenue) AS net_revenue, MEASURE(net_revenue) - MEASURE(cogs) AS gross_margin, MEASURE(cases_sold) AS cases_sold
FROM {mv('sales_metrics')}
GROUP BY ALL"""),
    "otif": ("Fulfillment by month, region, DC", f"""
SELECT delivery_month, region, distribution_center,
       MEASURE(delivered_lines) AS delivered_lines,
       MEASURE(otif_rate) * MEASURE(delivered_lines) AS otif_lines,
       MEASURE(late_rate) * MEASURE(delivered_lines) AS late_lines
FROM {mv('fulfillment_metrics')}
GROUP BY ALL"""),
    "plan": ("Plan vs actual by month and region", f"""
SELECT month, region, MEASURE(actual_revenue) AS actual_revenue, MEASURE(target_revenue) AS target_revenue
FROM {mv('plan_vs_actual_metrics')}
GROUP BY ALL"""),
    "top_customers": ("Top customers 2026", f"""
SELECT c.customer_name, c.channel, c.city, c.region, p.supplier,
       SUM(s.net_amount) AS net_revenue, SUM(s.net_amount - s.cost_amount) AS gross_margin,
       COUNT(DISTINCT s.order_key) AS orders
FROM {FQ_PLAIN}.sales s
JOIN {FQ_PLAIN}.customers c USING (customer_key)
JOIN {FQ_PLAIN}.products p USING (product_key)
WHERE s.status <> 'Cancelled' AND s.order_date >= DATE'2026-01-01'
GROUP BY ALL"""),
}


def q(dataset, fields, disaggregated=False, name="main_query"):
    return {"name": name, "query": {"datasetName": dataset, "disaggregated": disaggregated,
                                    "fields": [{"name": n, "expression": e} for n, e in fields]}}


def widget(wid, x, y, w, h, queries=None, spec=None, text=None):
    wd = {"name": wid}
    if text:
        wd["multilineTextboxSpec"] = {"lines": text}
    else:
        wd["queries"], wd["spec"] = queries, spec
    return {"widget": wd, "position": {"x": x, "y": y, "width": w, "height": h}}


OTIF_DEFINITION = "On time in full: share of delivered order lines that arrived by the promised date with every case ordered."


def counter(wid, x, dataset, expr, title, description=None):
    frame = {"showTitle": True, "title": title, **({"showDescription": True, "description": description} if description else {})}
    return widget(wid, x, 2, 1, 2, [q(dataset, [("value", expr)])],
                  {"version": 2, "widgetType": "counter", "encodings": {"value": {"fieldName": "value", "displayName": title}},
                   "frame": frame})


def filter_widget(wid, x, field_by_dataset, title, kind="filter-multi-select"):
    queries, fields = [], []
    for ds, field in field_by_dataset.items():
        qn = f"filter_{wid}_{ds}"
        queries.append(q(ds, [(field, f"`{field}`"), (f"{field}_associativity", "COUNT_IF(`associative_filter_predicate_group`)")], name=qn))
        fields.append({"fieldName": field, "displayName": title, "queryName": qn})
    return widget(wid, x, 0, 1, 2, queries, {"version": 2, "widgetType": kind, "encodings": {"fields": fields},
                                              "frame": {"showTitle": True, "title": title}})


layout = [
    widget("hdr", 0, 0, 3, 2, text=["## Distribuidora Brasil · Commercial Overview\n",
                                    "Net revenue, margin, targets and on-time delivery by region and supplier · amounts in BRL\n"]),
    filter_widget("f_date", 3, {"kpi": "order_month", "otif": "delivery_month", "plan": "month"}, "Month", "filter-date-range-picker"),
    filter_widget("f_region", 4, {"kpi": "region", "otif": "region", "plan": "region", "top_customers": "region"}, "Region"),
    filter_widget("f_supplier", 5, {"kpi": "supplier", "top_customers": "supplier"}, "Supplier"),
    counter("k_rev", 0, "kpi", "SUM(`net_revenue`)", "Net revenue (R$)"),
    counter("k_gm", 1, "kpi", "SUM(`gross_margin`) / SUM(`net_revenue`)", "Gross margin %"),
    counter("k_cases", 2, "kpi", "SUM(`cases_sold`)", "Cases sold"),
    counter("k_otif", 3, "otif", "SUM(`otif_lines`) / SUM(`delivered_lines`)", "OTIF", OTIF_DEFINITION),
    widget("trend", 0, 4, 4, 5, [q("plan", [("month", "`month`"), ("actual", "SUM(`actual_revenue`)"), ("target", "SUM(`target_revenue`)")])],
           {"version": 3, "widgetType": "line",
            "encodings": {"x": {"fieldName": "month", "scale": {"type": "temporal"}, "displayName": "Month"},
                          "y": {"scale": {"type": "quantitative"},
                                "fields": [{"fieldName": "actual", "displayName": "Actual"},
                                           {"fieldName": "target", "displayName": "Target"}]}},
            "frame": {"showTitle": True, "title": "Net revenue vs. target"}}),
    widget("by_supplier", 4, 4, 2, 5, [q("kpi", [("supplier", "`supplier`"), ("net_revenue", "SUM(`net_revenue`)")])],
           {"version": 3, "widgetType": "bar",
            "encodings": {"x": {"fieldName": "supplier", "scale": {"type": "categorical", "sort": {"by": "y-reversed"}}, "displayName": "Supplier"},
                          "y": {"fieldName": "net_revenue", "scale": {"type": "quantitative"}, "displayName": "Net revenue"},
                          "label": {"show": True}},
            "frame": {"showTitle": True, "title": "Net revenue by supplier"}}),
    widget("otif_dc", 0, 9, 3, 5, [q("otif", [("distribution_center", "`distribution_center`"),
                                              ("otif", "SUM(`otif_lines`) / SUM(`delivered_lines`)")])],
           {"version": 3, "widgetType": "bar",
            "encodings": {"x": {"fieldName": "distribution_center", "scale": {"type": "categorical", "sort": {"by": "y"}}, "displayName": "Distribution center"},
                          "y": {"fieldName": "otif", "scale": {"type": "quantitative"}, "displayName": "OTIF"}},
            "frame": {"showTitle": True, "title": "OTIF by distribution center (lowest first)",
                      "showDescription": True, "description": OTIF_DEFINITION}}),
    widget("top", 3, 9, 3, 5, [q("top_customers", [(c, f"`{c}`") for c in
                                                   ["customer_name", "channel", "city", "supplier", "net_revenue", "gross_margin", "orders"]],
                                 disaggregated=True)],
           {"version": 2, "widgetType": "table", "rowsPerPage": 10,
            "encodings": {"columns": [{"fieldName": c, "displayName": t} for c, t in
                                      [("customer_name", "Customer"), ("channel", "Channel"), ("city", "City"), ("supplier", "Supplier"),
                                       ("net_revenue", "Net revenue"), ("gross_margin", "Gross margin"), ("orders", "Orders")]]},
            "frame": {"showTitle": True, "title": "Top customers 2026"}}),
]

serialized = {
    "datasets": [{"name": k, "displayName": d, "queryLines": [sql_]} for k, (d, sql_) in DATASETS.items()],
    "pages": [{"name": "overview", "displayName": "Commercial Overview", "pageType": "PAGE_TYPE_CANVAS", "layout": layout}],
    "uiSettings": {"genieSpace": {"isEnabled": True, "enablementMode": "ENABLED"}},   # "Ask Genie" on the published dashboard
}

DISPLAY_NAME = f"Commercial Overview - {USER.split('@')[0]}"
body = {"display_name": DISPLAY_NAME, "warehouse_id": WAREHOUSE_ID, "serialized_dashboard": json.dumps(serialized)}

dash_id = CFG.get("dashboard_id")
if not dash_id:  # re-use a dashboard with the same name if one exists
    try:
        dash_id = api("GET", "/api/2.0/workspace/get-status",
                      query={"path": f"/Users/{USER}/{DISPLAY_NAME}.lvdash.json"}).get("resource_id")
    except Exception:
        dash_id = None
if dash_id:
    try:
        api("PATCH", f"/api/2.0/lakeview/dashboards/{dash_id}", body=body)
    except Exception:
        dash_id = None
if not dash_id:
    dash_id = api("POST", "/api/2.0/lakeview/dashboards", body={**body, "parent_path": f"/Users/{USER}"})["dashboard_id"]
save_config(dashboard_id=dash_id)

api("POST", f"/api/2.0/lakeview/dashboards/{dash_id}/published", body={"embed_credentials": True, "warehouse_id": WAREHOUSE_ID})
print(f"✅ Draft (edit):  {w.config.host}/dashboardsv3/{dash_id}")
print(f"✅ Published:     {w.config.host}/dashboardsv3/{dash_id}/published")
'''),
("md", """
---
## 2. Extend it with Genie Code
Open the **draft** link. Every dataset in the *Data* tab queries one of your certified metric views.

Then open the **AI assistant** in the dashboard editor and paste the two prompts below, **one at a time**. Copy the text from each cell, paste it into the assistant, press Enter and wait for the widgets to appear before pasting the next.
"""),
("md", """
**Prompt 1 · margin and volume**
```text
Add a bar chart of gross margin % by supplier (SUM(gross_margin) / SUM(net_revenue) from the kpi dataset) and a line chart of cases sold by month, split by channel.
```
"""),
("md", """
**Prompt 2 · supply chain: when and where deliveries slip**
```text
Add a page "Supply chain: when and where deliveries slip" using the otif dataset, filtered to 2025 and 2026, with two charts: (1) a line chart of OTIF % by month split by region, where OTIF % = SUM(otif_lines) / SUM(delivered_lines), shown as a percentage; (2) a heatmap of late delivery % with distribution center on the y-axis and month on the x-axis, where late delivery % = SUM(late_lines) / SUM(delivered_lines).
```
**What to look for:**
* **CD Recife, Feb–May 2026:** the Northeast line drops from about 84% to 61% OTIF and Recife's heatmap row turns dark. Recife lost its main carrier contract; it recovers in June. This is the delivery side of Problem 2 in `02_Metric_Views`.
* **CD Manaus, from July 2025:** a new river-route hub cuts late deliveries from about 18% to 8%. The North line climbs and the Manaus row cools.
* **Every December:** the whole network slips with the Christmas peak (about 12% late against 8% in other months).
"""),
("md", """
---
## 3. Talk to your data with Genie
The build cell switched on **Genie** for this dashboard. On the **published** dashboard, viewers click **Ask Genie** and ask follow-up questions in plain language, in English or Portuguese. Genie answers from the dashboard's own datasets, so the answers use the same certified metric views as the charts.

{{img:05_dashboard_genie}}

Try it on the published link: *"What happened to OTIF in the Northeast in 2026?"* or *"Qual centro de distribuição teve mais atrasos em 2026?"*
"""),
("md", """
---
## 4. Make it interactive
{{img:02_dashboard_filters}}

* Month, Region and Supplier filters apply to every chart with that field. Click a bar to **cross-filter**.
* Use **drill-through** for detail pages and `:parameters` in dataset SQL for what-ifs.
"""),
("md", """
---
## 5. Publish and share
{{img:02_dashboard_publish}}

* **Embedded credentials** (used above) show data through your access. **Individual credentials** apply each viewer's row-level security.
* Add a **schedule** and **subscriptions** so the right people get the numbers without opening the dashboard.

➡️ Next: **`05_Databricks_Apps`**
"""),
]
