"""Generate workshop diagrams as SVG (no external dependencies).

Usage:  python3 tools/diagrams.py            -> writes images/*.svg
Then:   python3 tools/render_png.py          -> writes images/*.png (headless Chrome)
"""
import math
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")

# ---- palette ---------------------------------------------------------------
NAVY = "#1B3139"
LAVA = "#FF3621"
OAT = "#F9F7F4"
GRAY = "#5A6F77"
LGRAY = "#C9D1D4"
WHITE = "#FFFFFF"
BLUE, BLUE_L = "#2272B4", "#E6F0FA"
GREEN, GREEN_L = "#0B8A6A", "#E3F4EE"
AMBER, AMBER_L = "#C97C10", "#FCF1DE"
RED, RED_L = "#D93A26", "#FDECE9"
PURPLE, PURPLE_L = "#6E4BA0", "#F0EAF7"
SLATE_L = "#EEF1F2"
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"
MONO = "SFMono-Regular, Menlo, Consolas, monospace"

_markers = set()


def T(x, y, s, size=14, weight="normal", anchor="middle", color=NAVY, mono=False, italic=False, halo=False):
    lines = str(s).split("\n")
    fam = MONO if mono else FONT
    style = ' font-style="italic"' if italic else ""
    h = f' stroke="{OAT}" stroke-width="5" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    out = [f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
           f'text-anchor="{anchor}" fill="{color}" xml:space="preserve"{style}{h}>']
    for i, ln in enumerate(lines):
        dy = 0 if i == 0 else size * 1.3
        out.append(f'<tspan x="{x}" dy="{dy}">{escape(ln)}</tspan>')
    out.append("</text>")
    return "".join(out)


def rect(x, y, w, h, fill=WHITE, stroke=LGRAY, rx=10, sw=1.5, dash=False, opacity=1):
    d = ' stroke-dasharray="7 5"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{d} fill-opacity="{opacity}"/>')


def box(x, y, w, h, title=None, sub=None, fill=WHITE, stroke=LGRAY, tcolor=NAVY, scolor=GRAY,
        tsize=16, ssize=12.5, rx=10, dash=False, align="middle", sw=1.5, mono_sub=False):
    parts = [rect(x, y, w, h, fill, stroke, rx, sw, dash)]
    sub_lines = sub.split("\n") if sub else []
    th = tsize * 1.25 if title else 0
    sh = len(sub_lines) * ssize * 1.3
    gap = 6 if (title and sub) else 0
    total = th + gap + sh
    ty = y + h / 2 - total / 2 + tsize * 0.95
    tx = x + w / 2 if align == "middle" else x + 16
    if title:
        parts.append(T(tx, ty, title, tsize, "bold", align if align == "middle" else "start", tcolor))
    if sub:
        sy = (ty + gap + ssize * 1.15) if title else (y + h / 2 - sh / 2 + ssize * 0.95)
        parts.append(T(tx, sy, sub, ssize, "normal", align if align == "middle" else "start", scolor, mono=mono_sub))
    return "".join(parts)


def _marker(color):
    mid = "m" + color.strip("#")
    _markers.add(color)
    return mid


def arrow(x1, y1, x2, y2, color=GRAY, label=None, dash=False, sw=2, lsize=12, loff=(0, -8), lcolor=None):
    mid = _marker(color)
    d = ' stroke-dasharray="6 5"' if dash else ""
    s = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"{d} '
         f'marker-end="url(#{mid})"/>')
    if label:
        s += T((x1 + x2) / 2 + loff[0], (y1 + y2) / 2 + loff[1], label, lsize, "normal", "middle",
               lcolor or color, halo=True)
    return s


def path_arrow(d, color=GRAY, dash=False, sw=2):
    mid = _marker(color)
    da = ' stroke-dasharray="6 5"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da} marker-end="url(#{mid})"/>'


def doc(w, h, body, title=None, subtitle=None):
    defs = "".join(
        f'<marker id="m{c.strip("#")}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
        for c in sorted(_markers))
    head = ""
    if title:
        head += T(40, 44, title, 24, "bold", "start", NAVY)
        head += f'<rect x="40" y="54" width="56" height="4" fill="{LAVA}"/>'
    if subtitle:
        head += T(110, 60, subtitle, 13.5, "normal", "start", GRAY)
    _markers.clear()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs>{defs}</defs><rect width="{w}" height="{h}" fill="{OAT}"/>{head}{body}</svg>')


def chip(x, y, w, h, text, fill, color, size=13, mono=False):
    return rect(x, y, w, h, fill, fill, rx=h / 2) + T(x + w / 2, y + h / 2 + size * 0.36, text, size, "bold",
                                                      color=color, mono=mono)


D = {}

# =============================================================================
# 00 - agenda
# =============================================================================
def agenda():
    rows = [
        ("Welcome & objectives", 5, SLATE_L, NAVY, "Setup once - the settings carry through every notebook"),
        ("1 · Metric Views", 40, BLUE_L, BLUE, "Business problems · semantic layer · MEASURE() · certified views"),
        ("1b · Domains & Pages", 10, BLUE_L, BLUE, "Your own Discover domains, tagged views and draft Pages"),
        ("2 · Genie self-service", 35, PURPLE_L, PURPLE, "One Genie Agent on the metric views · best practices · benchmarks"),
        ("3 · AI/BI Dashboards", 25, GREEN_L, GREEN, "Design · interactivity · publishing"),
        ("4 · Databricks Apps", 25, AMBER_L, AMBER, "Use cases · build/deploy · auth · operations"),
        ("Wrap-up & next steps", 5, SLATE_L, NAVY, ""),
    ]
    b = []
    y = 95
    for name, mins, fill, col, sub in rows:
        b.append(rect(40, y, 1120, 52, fill, col, rx=8))
        b.append(f'<rect x="40" y="{y}" width="6" height="52" fill="{col}"/>')
        b.append(T(64, y + (23 if sub else 32), name, 16, "bold", "start", NAVY))
        if sub:
            b.append(T(64, y + 42, sub, 12.5, "normal", "start", GRAY))
        y += 62
    return doc(1200, y + 20, "".join(b), "Workshop agenda")


D["00_agenda"] = agenda


# =============================================================================
# 01 - metric views
# =============================================================================
def semantic_layer():
    b = []
    srcs = [("Delta tables", "order lines, customers, ..."), ("Views & SQL queries", "pre-joined / cleaned"),
            ("Federated sources", "Lakehouse Federation"), ("Other metric views", "compose & reuse")]
    for i, (t, s) in enumerate(srcs):
        y = 120 + i * 95
        b.append(box(40, y, 230, 75, t, s, WHITE, LGRAY))
        b.append(arrow(272, y + 37, 356, 220 + i * 55, GRAY))
    b.append(T(155, 105, "SOURCES", 12, "bold", color=GRAY))
    b.append(rect(360, 105, 440, 395, WHITE, BLUE, rx=14, sw=2.5))
    b.append(T(580, 140, "Metric View", 22, "bold", color=BLUE))
    b.append(T(580, 162, "one governed definition of the business logic", 12.5, color=GRAY))
    chips = ["Source, filter & joins  (the grain)", "Fields  (dimensions to group / filter by)",
             "Measures  (aggregations, composed via MEASURE())", "Window measures  (MoM, YTD, rolling)",
             "Semantic metadata  (display names, formats, synonyms)", "Materialization  (optional pre-aggregation)"]
    for i, c in enumerate(chips):
        y = 180 + i * 52
        b.append(rect(385, y, 390, 42, BLUE_L, BLUE_L, rx=8))
        b.append(T(400, y + 26, c, 13.5, "normal", "start", NAVY))
    cons = [("SQL & notebooks", "SELECT MEASURE(net_revenue) ..."), ("AI/BI Dashboards", "metric view as dataset"),
            ("Genie Agents", "natural-language questions"), ("Databricks Apps", "custom apps & APIs"),
            ("Alerts & external BI", "JDBC / ODBC tools")]
    b.append(T(1030, 105, "CONSUMERS", 12, "bold", color=GRAY))
    for i, (t, s) in enumerate(cons):
        y = 115 + i * 78
        b.append(box(900, y, 260, 64, t, s, WHITE, LGRAY, tsize=15))
        b.append(arrow(804, 200 + i * 50, 896, y + 32, BLUE))
    b.append(rect(40, 525, 1120, 52, NAVY, NAVY, rx=10))
    b.append(T(600, 557, "Unity Catalog governance:  permissions · ownership · lineage · certification · tags · audit",
               15, "bold", color=WHITE))
    return doc(1200, 600, "".join(b), "The semantic layer: define once, use everywhere")


D["01_semantic_layer"] = semantic_layer


def mv_anatomy():
    rows = [
        ("version: 1.1\ncomment: \"Order KPIs ...\"", "Spec version + description", "1.1 enables display_name, format, synonyms", SLATE_L, NAVY),
        ("source: main.wshp.order_lines", "Source = the grain", "Table, view, SQL query, or another metric view", BLUE_L, BLUE),
        ("filter: line_status <> 'Cancelled'", "Always-on filter", "Applied to every query against the view", BLUE_L, BLUE),
        ("joins:\n  - name: customer ...", "Joins (star / snowflake)", "many_to_one by default; nest for snowflake", GREEN_L, GREEN),
        ("fields:\n  - name: supplier ...", "Fields = dimensions", "Group & filter by; may reference earlier fields", PURPLE_L, PURPLE),
        ("measures:\n  - name: net_revenue ...", "Measures", "Aggregates; compose with MEASURE(); window:", AMBER_L, AMBER),
        ("materialization:\n  schedule: every 6 hours", "Materialization (optional)", "Pre-aggregations kept fresh by a managed pipeline", RED_L, RED),
    ]
    b = [T(300, 92, "YAML definition", 13, "bold", color=GRAY), T(880, 92, "What it does", 13, "bold", color=GRAY)]
    y = 105
    for code, t, s, fill, col in rows:
        b.append(rect(40, y, 520, 64, NAVY, NAVY, rx=8))
        b.append(f'<rect x="40" y="{y}" width="8" height="64" fill="{col}"/>')
        b.append(T(64, y + 27 if "\n" in code else y + 37, code, 14, "normal", "start", "#E8EEF0", mono=True))
        b.append(arrow(566, y + 32, 616, y + 32, col))
        b.append(box(620, y, 540, 64, t, s, fill, col, tsize=15, ssize=12.5, align="start"))
        y += 76
    return doc(1200, y + 20, "".join(b), "Anatomy of a metric view")


D["01_mv_anatomy"] = mv_anatomy


def measure_query_time():
    b = []
    b.append(rect(250, 85, 700, 140, NAVY, NAVY, rx=12))
    b.append(T(600, 112, "Defined once in the metric view", 14, "bold", color="#FFB4A8"))
    b.append(T(280, 140, "net_revenue      = SUM(net_amount)\ncogs             = SUM(cost_amount)\n"
                         "gross_margin_pct = (MEASURE(net_revenue) - MEASURE(cogs))\n                   / MEASURE(net_revenue)",
               14, "normal", "start", WHITE, mono=True))
    qs = [
        ("GROUP BY supplier", ["supplier", "net rev", "GM %"],
         [["Mondelez", "R$312M", "25.5%"], ["AB InBev", "R$303M", "13.7%"], ["PepsiCo", "R$296M", "21.1%"]]),
        ("WHERE category='Beer'\nGROUP BY order_month", ["month", "net rev", "GM %"],
         [["2026-05", "R$19.8M", "12.9%"], ["2026-06", "R$28.0M", "12.1%"], ["2026-07", "R$27.3M", "12.2%"]]),
        ("GROUP BY channel, tier", ["channel", "tier", "GM %"],
         [["Pharmacy", "Indep.", "29.8%"], ["Supermkt", "Mid", "21.9%"], ["Supermkt", "Key", "17.5%"]]),
    ]
    for i, (q, hdr, rows) in enumerate(qs):
        x = 40 + i * 385
        b.append(arrow(600, 208, x + 175, 262, BLUE))
        b.append(rect(x, 265, 350, 260, WHITE, LGRAY, rx=12))
        b.append(T(x + 18, 292, "SELECT ..., MEASURE(...)", 13, "bold", "start", BLUE, mono=True))
        b.append(T(x + 18, 314, q, 13, "normal", "start", NAVY, mono=True))
        ty = 362
        b.append(rect(x + 18, ty - 18, 314, 28, SLATE_L, SLATE_L, rx=4))
        for j, h in enumerate(hdr):
            b.append(T(x + 30 + j * 105, ty, h, 12.5, "bold", "start", GRAY))
        for r, row in enumerate(rows):
            yy = ty + 34 + r * 32
            for j, c in enumerate(row):
                b.append(T(x + 30 + j * 105, yy, c, 13, "normal", "start", NAVY, mono=True))
            b.append(f'<line x1="{x + 18}" y1="{yy + 12}" x2="{x + 332}" y2="{yy + 12}" stroke="{SLATE_L}"/>')
    b.append(T(600, 560, "Same definition, aggregated at query time for whatever grouping & filter is asked "
                         "→ ratios stay correct at every grain (no average-of-averages).", 14, "bold", color=NAVY))
    b.append(T(600, 582, "Numbers are illustrative.", 11.5, color=GRAY, italic=True))
    return doc(1200, 605, "".join(b), "MEASURE(): aggregate at query time")


D["01_measure_query_time"] = measure_query_time


def entity(x, y, w, name, cols, col, fill, tag=None, dash=False):
    h = 44 + 21 * len(cols) + 10
    s = [rect(x, y, w, h, WHITE, col, rx=10, sw=2, dash=dash),
         f'<path d="M{x} {y + 10} a10 10 0 0 1 10 -10 h{w - 20} a10 10 0 0 1 10 10 v26 h-{w} z" fill="{fill}"/>',
         T(x + 14, y + 25, name, 15, "bold", "start", col)]
    if tag:
        s.append(T(x + w - 12, y + 24, tag, 11, "bold", "end", col))
    for i, c in enumerate(cols):
        s.append(T(x + 14, y + 58 + i * 21, c, 12.5, "normal", "start", NAVY, mono=True))
    return "".join(s), h


def data_model():
    b = []
    e, _ = entity(430, 90, 330, "sales", ["order_key, line_number", "order_date", "customer_key  FK", "product_key  FK",
                  "distribution_center, carrier", "status", "quantity_cases", "gross / net / cost_amount",
                  "promised / delivery_date", "delivered / returned_cases"], BLUE, BLUE_L, "FACT · 2.2M rows")
    b.append(e)
    e, _ = entity(40, 90, 300, "customers", ["customer_key  PK", "customer_name", "channel, customer_tier",
                                             "city, state_name, region", "sales_rep, credit_limit"], GREEN, GREEN_L, "5,000")
    b.append(e)
    e, _ = entity(850, 90, 300, "products", ["product_key  PK", "product_name, brand", "category",
                                             "supplier", "list_price_case"], GREEN, GREEN_L, "35 SKUs")
    b.append(e)
    e, _ = entity(40, 360, 300, "sales_targets", ["region", "target_month", "target_net_revenue"],
                  PURPLE, PURPLE_L, "PLAN", dash=True)
    b.append(e)
    e, _ = entity(850, 360, 300, "receivables_snapshots", ["customer_key", "snapshot_date (month-end)",
                                                           "open / overdue receivables"], PURPLE, PURPLE_L, None, dash=True)
    b.append(e)
    b.append(arrow(428, 170, 342, 170, GRAY, "N : 1", loff=(0, -10)))
    b.append(arrow(762, 170, 846, 170, GRAY, "N : 1", loff=(0, -10)))
    b.append(arrow(190, 356, 190, 230, PURPLE, "by region", dash=True, loff=(40, 0)))
    b.append(path_arrow("M848 430 C 600 430, 360 430, 330 256", PURPLE, dash=True))
    b.append(T(430, 470, "Distribuidora Brasil · Jan 2023 – Nov 2026 · BRL", 14, "bold", "start"))
    b.append(T(430, 490, "Suppliers: AB InBev · PepsiCo · Mondelez · dashed = finance data at another grain", 12.5, "normal", "start", GRAY))
    return doc(1200, 520, "".join(b), "Workshop data: 5 tables")


def domains_pages():
    b = []
    b.append(rect(40, 80, 1120, 44, NAVY, NAVY, rx=10))
    b.append(T(60, 108, "Discover  ›  Browse by domain  ›  AIBI Workshop", 15, "bold", "start", WHITE))
    b.append(T(1140, 108, "domain = governed tag", 12.5, "normal", "end", "#CFE0E5"))
    cols = [("Sales", "AIBI Workshop/Sales", BLUE, BLUE_L,
             ["sales_metrics  ✔ certified"],
             ["Net Revenue"], ["Genie: Distribuidora Brasil Analyst", "Dashboard: Commercial Overview"]),
            ("Finance", "AIBI Workshop/Finance", PURPLE, PURPLE_L,
             ["plan_vs_actual_metrics  ✔ certified"],
             ["Target Attainment"], ["Genie: Distribuidora Brasil Analyst"]),
            ("Supply Chain", "AIBI Workshop/Supply Chain", AMBER, AMBER_L,
             ["fulfillment_metrics  ✔ certified"],
             ["OTIF"], ["Genie: Distribuidora Brasil Analyst"])]
    for i, (t, tag, c, f, mvs, pages, cons) in enumerate(cols):
        x = 40 + i * 380
        b.append(rect(x, 140, 360, 380, f, c, rx=12, sw=2))
        b.append(T(x + 18, 170, t + "  (subdomain)", 17, "bold", "start", c))
        b.append(T(x + 18, 190, f"tag: '{tag}'", 11.5, "normal", "start", GRAY, mono=True))
        y = 212
        for head, items, fill in (("METRIC VIEWS — how it's calculated", mvs, WHITE),
                                  ("PAGES — what it means", pages, WHITE),
                                  ("CONSUMERS", cons, WHITE)):
            b.append(T(x + 18, y, head, 11.5, "bold", "start", NAVY))
            y += 8
            for it in items:
                b.append(rect(x + 18, y, 324, 26, fill, LGRAY, rx=6))
                b.append(T(x + 30, y + 18, it, 12.5, "normal", "start", NAVY, mono=(head.startswith("METRIC"))))
                y += 31
            y += 14
    b.append(T(40, 552, "Page = governed business definition (description, synonyms, owner, related assets).  "
                        "Metric view = executable logic.  Link them both ways.", 13, "bold", "start", NAVY))
    b.append(T(40, 574, "Membership is driven by tags:  ALTER VIEW sales_metrics SET TAGS ('AIBI Workshop/Sales')   "
                        "→ the view appears on the Sales domain page.", 12.5, "normal", "start", GRAY, mono=False))
    return doc(1200, 600, "".join(b), "Domains & Pages: organise metrics the way the business thinks")


D["01_domains_pages"] = domains_pages


D["01_data_model"] = data_model


def window_ranges():
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]
    anchor = 4
    x0, cw = 400, 95
    b = []
    ax = x0 + anchor * cw
    b.append(rect(ax + 2, 92, cw - 4, 382, "#FFE3DE", "none", rx=6))
    for i, m in enumerate(months):
        b.append(T(x0 + i * cw + cw / 2, 115, m, 14, "bold", color=LAVA if i == anchor else GRAY))
    b.append(T(ax + cw / 2, 490, "anchor row (the month in the result)", 12, "bold", color=LAVA))
    rows = [
        ("range: current", "this period only", {4}, BLUE),
        ("range: trailing 1 month", "previous period → MoM", {3}, PURPLE),
        ("range: trailing 3 month", "3 months before anchor", {1, 2, 3}, PURPLE),
        ("range: trailing 3 month inclusive", "rolling 3 months incl. anchor", {2, 3, 4}, GREEN),
        ("range: cumulative", "running total to anchor", {0, 1, 2, 3, 4}, AMBER),
        ("range: all", "every row (share of total)", set(range(8)), GRAY),
    ]
    y = 135
    for lab, sub, inc, col in rows:
        b.append(T(40, y + 20, lab, 13.5, "bold", "start", NAVY, mono=True))
        b.append(T(40, y + 39, sub, 12, "normal", "start", GRAY))
        for i in range(8):
            fill = col if i in inc else WHITE
            b.append(rect(x0 + i * cw + 8, y + 8, cw - 16, 34, fill, col if i in inc else LGRAY, rx=6))
        y += 56
    b.append(T(40, 530, "Add  offset: -12 month  to shift the frame (same month last year → YoY).   "
                        "semiadditive: last  for balances/snapshots (don't sum across periods).",
               13, "normal", "start", NAVY))
    return doc(1200, 560, "".join(b), "Window measures: which rows does each range include?")


D["01_window_ranges"] = window_ranges


def mv_lifecycle():
    steps = [("Author", "YAML in Git\ndev schema", BLUE, BLUE_L),
             ("Validate", "reconcile vs. trusted\nSQL & known totals", PURPLE, PURPLE_L),
             ("Publish", "prod schema\nGRANT SELECT", GREEN, GREEN_L),
             ("Certify", "system.certification\n_status = certified", AMBER, AMBER_L),
             ("Consume", "SQL · Dashboards\nGenie · Apps", BLUE, BLUE_L),
             ("Monitor & evolve", "lineage, usage,\nversion, deprecate", RED, RED_L)]
    b = []
    w, g, x = 168, 24, 35
    for i, (t, s, col, fill) in enumerate(steps):
        xx = x + i * (w + g)
        b.append(box(xx, 105, w, 140, None, None, fill, col, sw=2))
        b.append(f'<circle cx="{xx + w / 2}" cy="135" r="15" fill="{col}"/>')
        b.append(T(xx + w / 2, 140, str(i + 1), 14, "bold", color=WHITE))
        b.append(T(xx + w / 2, 180, t, 16, "bold", color=NAVY))
        b.append(T(xx + w / 2, 205, s, 12, color=GRAY))
        if i < len(steps) - 1:
            b.append(arrow(xx + w + 2, 175, xx + w + g - 2, 175, GRAY))
    last = x + 5 * (w + g) + w / 2
    first = x + w / 2
    b.append(path_arrow(f"M{last} 248 C {last} 320, {first} 320, {first} 252", LAVA, dash=True))
    b.append(T(600, 322, "Change = new version through a pull request → re-validate → re-publish (CREATE OR REPLACE)",
               13.5, "bold", color=LAVA, halo=True))
    return doc(1200, 360, "".join(b), "Metric lifecycle: from draft to certified")


D["01_mv_lifecycle"] = mv_lifecycle


# =============================================================================
# 02 - dashboards
# =============================================================================
def dashboard_design():
    b = []
    steps = [("Audience", "Who opens it? Exec, manager, analyst, partner?"),
             ("Questions", "The 3–5 questions they ask every week"),
             ("Decisions", "What will they do differently after looking?"),
             ("Metrics", "Certified measures from a metric view"),
             ("Layout & visuals", "Summary → trend → breakdown → detail")]
    for i, (t, s) in enumerate(steps):
        y = 90 + i * 100
        b.append(box(40, y, 380, 78, t, s, WHITE, GREEN, tsize=16, align="start", sw=2))
        b.append(f'<circle cx="400" cy="{y + 18}" r="11" fill="{GREEN}"/>')
        b.append(T(400, y + 23, str(i + 1), 12, "bold", color=WHITE))
        if i < 4:
            b.append(arrow(230, y + 80, 230, y + 98, GREEN))
    # wireframe
    X, Y, W, H = 480, 90, 680, 478
    b.append(rect(X, Y, W, H, WHITE, NAVY, rx=12, sw=2))
    b.append(f'<path d="M{X} {Y + 12} a12 12 0 0 1 12 -12 h{W - 24} a12 12 0 0 1 12 12 v34 h-{W} z" fill="{NAVY}"/>')
    b.append(T(X + 18, Y + 30, "Commercial overview", 15, "bold", "start", WHITE))
    for i, f in enumerate(["Date range ▾", "Region ▾", "Supplier ▾"]):
        b.append(rect(X + 330 + i * 112, Y + 11, 104, 24, "#2E4A54", "#2E4A54", rx=5))
        b.append(T(X + 382 + i * 112, Y + 28, f, 12, color=WHITE))
    kpis = [("Net revenue", "R$ 84.1M", "▲ 6.3% YoY"), ("Gross margin", "19.4%", "▼ 0.3 pt"), ("Active customers", "4,212", "▲ 2.1%"),
            ("OTIF", "88.6%", "▲ 0.8 pt")]
    for i, (k, v, d) in enumerate(kpis):
        kx = X + 18 + i * 163
        b.append(rect(kx, Y + 62, 150, 82, SLATE_L, SLATE_L, rx=8))
        b.append(T(kx + 12, Y + 84, k, 12, "bold", "start", GRAY))
        b.append(T(kx + 12, Y + 114, v, 22, "bold", "start", NAVY))
        b.append(T(kx + 12, Y + 134, d, 11.5, "bold", "start", GREEN if "▲" in d else RED))
    # line chart
    b.append(rect(X + 18, Y + 158, 390, 170, WHITE, LGRAY, rx=8))
    b.append(T(X + 30, Y + 178, "Net revenue vs. target", 12.5, "bold", "start"))
    pts = [(0, 60), (1, 52), (2, 64), (3, 48), (4, 40), (5, 44), (6, 30), (7, 34), (8, 22), (9, 26)]
    line = " ".join(f"{X + 40 + px * 38},{Y + 200 + py * 1.8}" for px, py in pts)
    b.append(f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="3"/>')
    b.append(f'<line x1="{X + 40}" y1="{Y + 250}" x2="{X + 382}" y2="{Y + 232}" stroke="{AMBER}" stroke-width="2" stroke-dasharray="6 4"/>')
    # bar chart
    b.append(rect(X + 422, Y + 158, 240, 170, WHITE, LGRAY, rx=8))
    b.append(T(X + 434, Y + 178, "Net revenue by supplier", 12.5, "bold", "start"))
    for i, v in enumerate([120, 100, 92, 70, 52]):
        b.append(rect(X + 440, Y + 192 + i * 26, v * 1.6, 17, BLUE if i == 0 else "#8DB5DB", "none", rx=3))
    # table
    b.append(rect(X + 18, Y + 342, 644, 120, WHITE, LGRAY, rx=8))
    b.append(T(X + 30, Y + 362, "Detail: top customers & SKUs (drill-through target)", 12.5, "bold", "start"))
    for r in range(4):
        b.append(rect(X + 30, Y + 374 + r * 21, 620, 15, SLATE_L if r == 0 else "#F7F8F8", "none", rx=2))
    b.append(T(X + W / 2, Y + H + 26, "Summary on top · trends and breakdowns in the middle · detail at the bottom",
               12.5, color=GRAY, italic=True))
    return doc(1200, 610, "".join(b), "Design the dashboard from the decision backwards")


D["02_dashboard_design"] = dashboard_design


def dashboard_filters():
    b = []
    b.append(rect(40, 85, 780, 470, WHITE, GREEN, rx=14, sw=2.5))
    b.append(T(60, 112, "DASHBOARD  —  global filters (apply to every page)", 14, "bold", "start", GREEN))
    for i, f in enumerate(["Date range", "Region"]):
        b.append(chip(470 + i * 120, 96, 110, 26, f + " ▾", GREEN_L, GREEN, 12))
    # page 1
    b.append(rect(65, 140, 360, 395, GREEN_L, GREEN, rx=10, dash=True))
    b.append(T(80, 165, "Page: Overview", 14, "bold", "start", NAVY))
    b.append(chip(260, 150, 150, 24, "page filter: Channel", WHITE, GREEN, 11.5))
    b.append(box(85, 190, 320, 120, "Bar: net revenue by region", "click a bar ⇒ cross-filters\nother visuals on the page",
                 WHITE, LGRAY, tsize=14, ssize=12))
    b.append(box(85, 360, 320, 150, "Line: monthly net revenue", "widget filter:\nsupplier = AB InBev", WHITE, LGRAY,
                 tsize=14, ssize=12))
    b.append(arrow(245, 312, 245, 356, LAVA, "cross-filter", loff=(48, 4)))
    # page 2
    b.append(rect(455, 140, 345, 395, SLATE_L, GRAY, rx=10, dash=True))
    b.append(T(470, 165, "Page: Region detail", 14, "bold", "start", NAVY))
    b.append(box(475, 190, 305, 150, "Table: customers in region", "receives region from\ndrill-through", WHITE, LGRAY,
                 tsize=14, ssize=12))
    b.append(box(475, 360, 305, 150, "Counter: top-N with :top_n", "parameter changes the\ndataset SQL itself",
                 WHITE, LGRAY, tsize=14, ssize=12))
    b.append(path_arrow("M407 230 C 440 230, 440 260, 471 260", PURPLE, sw=2.5))
    b.append(T(440, 214, "drill-through", 12, "bold", color=PURPLE, halo=True))
    # legend
    items = [("Global filter", "all pages · set once", GREEN),
             ("Page filter", "one page", GREEN),
             ("Widget filter", "one visual, fixed by author", NAVY),
             ("Cross-filter", "click a mark to filter peers", LAVA),
             ("Drill-through", "jump to a detail page with context", PURPLE),
             ("Parameter", ":param injected into dataset SQL", BLUE),
             ("Calculated field", "measure/dimension on top of a dataset", AMBER)]
    b.append(T(850, 112, "Interactivity toolkit", 15, "bold", "start"))
    for i, (t, s, c) in enumerate(items):
        y = 132 + i * 60
        b.append(rect(850, y, 310, 50, WHITE, LGRAY, rx=8))
        b.append(f'<rect x="850" y="{y}" width="6" height="50" fill="{c}"/>')
        b.append(T(868, y + 21, t, 13.5, "bold", "start"))
        b.append(T(868, y + 39, s, 12, "normal", "start", GRAY))
    return doc(1200, 580, "".join(b), "Filter scopes & interactive analysis")


D["02_dashboard_filters"] = dashboard_filters


def dashboard_publish():
    b = []
    b.append(box(40, 150, 200, 130, "Draft", "authors iterate\n(CAN EDIT)", WHITE, GREEN, sw=2))
    b.append(arrow(242, 215, 296, 215, GREEN, "Publish", loff=(0, -10)))
    b.append(box(300, 90, 370, 110, "Shared data permissions",
                 "queries run with the publisher's credentials;\nviewers don't need table access", GREEN_L, GREEN,
                 tsize=15))
    b.append(box(300, 230, 370, 110, "Individual data permissions",
                 "queries run as each viewer; UC row\nfilters & column masks apply per user", BLUE_L, BLUE, tsize=15))
    T_ = [("Share", "users, groups, account users\nvia Databricks One"),
          ("Schedules", "refresh on a cron;\nwarm cache before peak"),
          ("Subscriptions", "email / Slack snapshots\nto users & destinations"),
          ("Embed", "iframe in portals & apps")]
    for i, (t, s) in enumerate(T_):
        y = 75 + i * 82
        b.append(box(760, y, 400, 70, t, s, WHITE, LGRAY, tsize=14.5, ssize=12, align="start"))
        b.append(arrow(672, 215, 756, y + 35, GRAY))
    b.append(path_arrow("M960 410 C 960 450, 140 450, 140 284", LAVA, dash=True))
    b.append(T(560, 444, "usage stats + viewer feedback → iterate on the draft, republish", 13.5, "bold", color=LAVA,
               halo=True))
    return doc(1200, 470, "".join(b), "Publishing, permissions & distribution")


D["02_dashboard_publish"] = dashboard_publish


# =============================================================================
# 03 - genie
# =============================================================================
def genie_context():
    layers = [
        ("Benchmarks & feedback", "evaluate answers — not used as context", WHITE, PURPLE, True),
        ("Trusted assets", "parameterized example SQL & UC SQL functions", PURPLE, PURPLE, False),
        ("Instructions & example SQL", "business rules, terminology, how to answer common questions", "#8E6CC0", "#8E6CC0", False),
        ("Knowledge store", "descriptions · synonyms · join relationships · SQL expressions (measures, filters, fields) · prompt matching", "#B49AD8", "#B49AD8", False),
        ("Curated data", "a focused set of tables, views & metric views for ONE domain", PURPLE_L, "#B49AD8", False),
        ("Unity Catalog foundation", "table/column comments · PK/FK constraints · tags · permissions", NAVY, NAVY, False),
    ]
    b = []
    y = 90
    for i, (t, s, fill, col, dash) in enumerate(layers):
        w = 440 + i * 118
        x = 680 - w / 2
        dark = fill in (PURPLE, NAVY, "#8E6CC0")
        b.append(box(x, y, w, 70, t, s, fill, col, WHITE if dark else NAVY, "#EDE6F6" if dark else GRAY,
                     tsize=16, ssize=12.5, dash=dash, sw=2))
        y += 80
    b.append(arrow(60, 560, 60, 100, PURPLE, sw=3))
    b.append(T(78, 110, "more specific,\nmore trusted", 12.5, "bold", "start", PURPLE))
    b.append(T(78, 540, "broad,\nreusable", 12.5, "bold", "start", GRAY))
    return doc(1240, 600, "".join(b), "Layers of context that make Genie accurate")


D["03_genie_context"] = genie_context


def genie_loop():
    nodes = [("Scope", "users, domain,\ntop 20 questions"), ("Build context", "data, knowledge store,\ninstructions, SQL"),
             ("Benchmark", "representative questions\nwith expected SQL"), ("Pilot", "real users ask;\nthumbs up / down"),
             ("Review", "history, feedback,\nfailed benchmarks")]
    b = []
    w, g, x0 = 200, 30, 40
    for i, (t, s_) in enumerate(nodes):
        x = x0 + i * (w + g)
        b.append(box(x, 100, w, 140, None, None, PURPLE_L if i % 2 == 0 else WHITE, PURPLE, sw=2))
        b.append(f'<circle cx="{x + w / 2}" cy="132" r="15" fill="{PURPLE}"/>')
        b.append(T(x + w / 2, 137, str(i + 1), 14, "bold", color=WHITE))
        b.append(T(x + w / 2, 178, t, 16, "bold"))
        b.append(T(x + w / 2, 203, s_, 12, color=GRAY))
        if i < 4:
            b.append(arrow(x + w + 2, 170, x + w + g - 2, 170, PURPLE))
    last = x0 + 4 * (w + g) + w / 2
    b.append(path_arrow(f"M{last} 243 C {last} 320, {x0 + 230 + w / 2} 320, {x0 + 230 + w / 2} 247", LAVA, dash=True))
    b.append(T(600, 318, "fix the context (not the question) → re-run benchmarks → widen the audience as accuracy rises",
               13.5, "bold", color=LAVA, halo=True))
    return doc(1200, 350, "".join(b), "Improve answer quality iteratively")


D["03_genie_loop"] = genie_loop


def genie_fit():
    b = []
    X, Y, W, H = 190, 95, 960, 430
    q = [(X, Y, "Certified report", "audited numbers (finance close,\nregulatory) — metric view + review",
          AMBER_L, AMBER),
         (X + W / 2, Y, "Analyst (+ Genie Agent mode)", "new data, causal 'why', forecasts,\nhigh-stakes decisions",
          RED_L, RED),
         (X, Y + H / 2, "AI/BI Dashboard", "known KPIs, monitored every day/week\n\"How are we tracking vs target?\"",
          GREEN_L, GREEN),
         (X + W / 2, Y + H / 2, "Genie (Chat mode)", "ad-hoc slicing of a curated domain\n\"Which brand drove the Carnival peak?\"",
          PURPLE_L, PURPLE)]
    for x, y, t, s, f, c in q:
        b.append(box(x + 6, y + 6, W / 2 - 12, H / 2 - 12, t, s, f, c, tsize=18, ssize=13.5, sw=2))
    b.append(arrow(X, Y + H + 22, X + W, Y + H + 22, GRAY, sw=2.5))
    b.append(T(X, Y + H + 46, "question is known & recurring", 13, "bold", "start", GRAY))
    b.append(T(X + W, Y + H + 46, "question is new / exploratory", 13, "bold", "end", GRAY))
    b.append(arrow(X - 24, Y + H, X - 24, Y, GRAY, sw=2.5))
    b.append(T(X - 40, Y + H, "low risk, well-modeled", 13, "bold", "start", GRAY).replace(
        "<text ", f'<text transform="rotate(-90 {X - 40} {Y + H})" '))
    b.append(T(X - 40, Y + 190, "high stakes", 13, "bold", "start", GRAY).replace(
        "<text ", f'<text transform="rotate(-90 {X - 40} {Y + 190})" '))
    return doc(1200, 600, "".join(b), "Where self-service fits — and when to call an analyst")


D["03_genie_fit"] = genie_fit


# =============================================================================
# 04 - apps
# =============================================================================
def apps_positioning():
    b = []
    b.append(f'<defs><linearGradient id="g1"><stop offset="0" stop-color="{GREEN}"/><stop offset=".5" stop-color="{PURPLE}"/>'
             f'<stop offset="1" stop-color="{AMBER}"/></linearGradient></defs>')
    b.append('<rect x="40" y="88" width="1100" height="14" rx="7" fill="url(#g1)"/>')
    b.append(f'<path d="M1140 80 L1165 95 L1140 110 z" fill="{AMBER}"/>')
    cols = [("SEE", "AI/BI Dashboards", GREEN, GREEN_L,
             ["Curated visuals & KPIs", "Read-only, scheduled", "Built by analysts", "Low code"]),
            ("ASK", "Genie", PURPLE, PURPLE_L,
             ["Natural-language questions", "Read-only SQL on curated data", "Curated by domain experts", "No code"]),
            ("ACT", "Databricks Apps", AMBER, AMBER_L,
             ["Custom UI, forms, write-back", "Workflows, approvals, GenAI", "Built by developers", "Python / Node.js"])]
    for i, (verb, t, c, f, items) in enumerate(cols):
        x = 40 + i * 380
        b.append(T(x + 170, 140, verb, 20, "bold", color=c))
        b.append(rect(x, 155, 340, 230, f, c, rx=12, sw=2))
        b.append(T(x + 170, 190, t, 18, "bold", color=NAVY))
        for j, it in enumerate(items):
            b.append(T(x + 30, 228 + j * 36, "•  " + it, 14, "normal", "start", NAVY))
    b.append(T(600, 420, "They compose: embed a dashboard or Genie inside an App, or link from a dashboard to an App "
                         "that takes the action.", 14, "bold", color=NAVY))
    return doc(1200, 450, "".join(b), "Choosing the right experience")


D["04_apps_positioning"] = apps_positioning


def apps_architecture():
    b = []
    b.append(box(40, 255, 170, 100, "Users", "browser / SSO\n(workspace identity)", WHITE, NAVY, sw=2))
    b.append(arrow(212, 305, 286, 305, NAVY, "HTTPS", loff=(0, -10)))
    b.append(rect(290, 90, 380, 440, AMBER_L, AMBER, rx=14, sw=2.5))
    b.append(T(480, 122, "Databricks App", 20, "bold", color=AMBER))
    b.append(T(480, 142, "serverless container in your workspace", 12.5, color=GRAY))
    inner = [("Your code", "Streamlit · Dash · Gradio · Flask/FastAPI\nReact · Express · ..."),
             ("app.yaml", "start command + env vars\n(valueFrom: resources)"),
             ("Dependencies", "requirements.txt / package.json"),
             ("Identities", "app service principal +\nforwarded user token (OBO)")]
    for i, (t, s) in enumerate(inner):
        b.append(box(310, 160 + i * 90, 340, 78, t, s, WHITE, LGRAY, tsize=14.5, ssize=12, align="start"))
    res = [("SQL warehouse", "query tables & metric views"), ("Lakebase (Postgres)", "low-latency app state & write-back"),
           ("Model Serving / FM APIs", "LLMs, agents, custom models"), ("Genie API", "conversational analytics"),
           ("Jobs & pipelines", "trigger workflows"), ("Secrets & UC Volumes", "credentials, files")]
    for i, (t, s) in enumerate(res):
        y = 90 + i * 74
        b.append(box(780, y, 380, 62, t, s, WHITE, BLUE, tsize=14.5, ssize=12, align="start"))
        b.append(arrow(672, 310, 776, y + 31, BLUE))
    b.append(rect(40, 548, 1120, 46, NAVY, NAVY, rx=10))
    b.append(T(600, 577, "Unity Catalog enforces permissions for whichever identity the app uses", 15, "bold",
               color=WHITE))
    return doc(1200, 610, "".join(b), "Databricks Apps architecture")


D["04_apps_architecture"] = apps_architecture


def apps_auth():
    b = []
    lanes = [("App authorization — the app's service principal", 90, GREEN, GREEN_L,
              ["Any user", "App", "SQL warehouse", "Unity Catalog"],
              ["", "DATABRICKS_CLIENT_ID /\n_SECRET injected", "", "sees: app SP\nsame data for everyone"],
              "Good for: shared reference data, app-owned tables, background tasks, external APIs"),
             ("User authorization — on behalf of the user", 320, BLUE, BLUE_L,
              ["Alice / Bob", "App", "SQL warehouse", "Unity Catalog"],
              ["", "x-forwarded-access-token\nscoped: sql, genie, files…", "", "sees: each user\nrow filters & masks apply"],
              "Good for: per-user entitlements, audit attribution to the real user, Genie on behalf of the user")]
    for title, y, c, f, nodes, notes, good in lanes:
        b.append(rect(30, y, 1140, 205, f, c, rx=14, sw=1.5))
        b.append(T(50, y + 28, title, 16, "bold", "start", c))
        for i, n in enumerate(nodes):
            x = 60 + i * 280
            b.append(box(x, y + 48, 220, 56, n, None, WHITE, c, tsize=15, sw=2))
            if notes[i]:
                b.append(T(x + 110, y + 126, notes[i], 12, "normal", "middle", NAVY, mono=(i == 1)))
            if i < 3:
                b.append(arrow(x + 222, y + 76, x + 276, y + 76, c))
        b.append(T(50, y + 188, good, 13, "bold", "start", NAVY))
    b.append(T(600, 555, "Combine both: user auth for reading governed data, app auth for writing to app-owned tables.",
               13.5, "bold", color=LAVA))
    return doc(1200, 580, "".join(b), "Access patterns: app identity vs. user identity")


D["04_apps_auth"] = apps_auth


def apps_cicd():
    b = []
    steps = [("Develop", "local IDE\ndatabricks apps run-local", BLUE, BLUE_L),
             ("Pull request", "code review\nsecrets never in code", PURPLE, PURPLE_L),
             ("CI", "lint · unit tests\ndatabricks bundle validate", AMBER, AMBER_L),
             ("Deploy → dev", "bundle deploy -t dev\nsmoke test", GREEN, GREEN_L),
             ("Deploy → prod", "service principal runs\nbundle deploy -t prod", RED, RED_L)]
    w, g = 200, 30
    for i, (t, s, c, f) in enumerate(steps):
        x = 40 + i * (w + g)
        b.append(box(x, 100, w, 120, t, s, f, c, tsize=16, ssize=12, sw=2))
        if i < 4:
            b.append(arrow(x + w + 2, 160, x + w + g - 2, 160, GRAY))
    envs = [("dev target", "app name: wshp-app-dev-<user>\ncatalog: dev · CAN MANAGE: developer", BLUE),
            ("prod target", "app name: wshp-app · catalog: prod\nCAN USE: business group · CAN MANAGE: owners", RED)]
    for i, (t, s, c) in enumerate(envs):
        x = 40 + i * 570
        b.append(box(x, 260, 550, 90, t, s, WHITE, c, tsize=15, ssize=12.5, align="start", sw=2))
    b.append(T(600, 390, "One databricks.yml defines the app + its resources; targets swap names, catalogs & permissions.",
               13.5, "bold", color=NAVY))
    return doc(1200, 420, "".join(b), "Git-based delivery with Declarative Automation Bundles")


D["04_apps_cicd"] = apps_cicd


# =============================================================================
# 05 - cost & performance
# =============================================================================
def cost_funnel():
    steps = [("Find", "system.query.history\nwarehouse monitoring\nsystem.billing.usage", BLUE, BLUE_L),
             ("Prioritize", "impact = frequency ×\nduration × cost\n(dashboards, Genie, jobs)", PURPLE, PURPLE_L),
             ("Diagnose", "Query Profile: scans,\npruning, spill, shuffle,\nqueueing", AMBER, AMBER_L),
             ("Fix", "SQL rewrite · clustering\nstats · materialize\ncache · right-size", GREEN, GREEN_L),
             ("Verify", "before / after:\np95 latency, bytes read,\nDBUs per day", RED, RED_L)]
    b = []
    w, g = 206, 22
    for i, (t, s, c, f) in enumerate(steps):
        x = 40 + i * (w + g)
        pts = f"{x},100 {x + w - 22},100 {x + w},175 {x + w - 22},250 {x},250 {x + 22 if i else x},175"
        b.append(f'<polygon points="{pts}" fill="{f}" stroke="{c}" stroke-width="2"/>')
        b.append(T(x + w / 2 + 4, 140, t, 18, "bold", color=c))
        b.append(T(x + w / 2 + 4, 170, s, 12.5, color=NAVY))
    b.append(rect(40, 285, 1120, 50, NAVY, NAVY, rx=10))
    b.append(T(600, 316, "Repeat monthly · keep a cost & performance dashboard · set budgets and alerts", 15, "bold",
               color=WHITE))
    return doc(1200, 360, "".join(b), "Optimization playbook")


D["05_cost_funnel"] = cost_funnel


def diamond(cx, cy, w, h, text, fill, col):
    pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
    return f'<polygon points="{pts}" fill="{fill}" stroke="{col}" stroke-width="2"/>' + T(cx, cy - 2, text, 13, "bold")


def query_path():
    b = []
    r1, r2 = 240, 500
    b.append(box(40, r1 - 40, 160, 80, "Query", "dashboard, Genie,\nnotebook, app", WHITE, NAVY, sw=2, ssize=11.5))
    b.append(arrow(202, r1, 248, r1, GRAY))
    b.append(diamond(340, r1, 180, 110, "Result cache\nhit?", GREEN_L, GREEN))
    b.append(arrow(340, r1 - 56, 340, 152, GREEN, "yes", loff=(18, 4)))
    b.append(box(250, 85, 180, 64, "Return in ms", "no compute used", GREEN_L, GREEN, tsize=14, ssize=11.5))
    b.append(arrow(432, r1, 508, r1, GRAY, "no", loff=(0, -8)))
    b.append(diamond(600, r1, 180, 110, "Capacity\navailable?", AMBER_L, AMBER))
    b.append(arrow(600, r1 + 56, 600, 336, AMBER, "no", loff=(16, 0)))
    b.append(box(510, 340, 180, 70, "Queue", "autoscale adds clusters\n(up to max)", AMBER_L, AMBER, tsize=14,
                 ssize=11.5))
    b.append(path_arrow(f"M510 375 C 470 375, 470 {r1 + 30}, 530 {r1 + 22}", AMBER, dash=True))
    b.append(arrow(692, r1, 758, r1, GRAY, "yes", loff=(0, -8)))
    b.append(box(762, r1 - 50, 230, 100, "Plan & optimize", "statistics · AQE · Photon\npredicate pushdown",
                 BLUE_L, BLUE, tsize=15, ssize=12))
    b.append(arrow(877, r1 + 52, 877, r2 - 52, GRAY))
    b.append(box(762, r2 - 50, 230, 100, "Read data", "disk cache → cloud storage\nfile pruning via clustering/stats",
                 BLUE_L, BLUE, tsize=15, ssize=12))
    b.append(arrow(760, r2, 694, r2, GRAY))
    b.append(box(462, r2 - 50, 230, 100, "Join & aggregate", "shuffle · broadcast\nwatch for spill & skew",
                 BLUE_L, BLUE, tsize=15, ssize=12))
    b.append(arrow(460, r2, 404, r2, GRAY))
    b.append(box(172, r2 - 50, 230, 100, "Return result", "stored in result cache\nfor identical re-runs",
                 WHITE, NAVY, tsize=15, ssize=12, sw=2))
    b.append(rect(1020, 85, 150, 470, WHITE, LGRAY, rx=10))
    b.append(T(1095, 112, "Levers", 15, "bold"))
    lev = ["cache:\nresult, disk", "sizing:\nT-shirt", "scaling:\nmin/max\nclusters", "layout:\nliquid\nclustering",
           "SQL:\nfilters, joins,\nfewer columns", "materialize:\nMVs, metric\nview MVs"]
    yy = 140
    for l in lev:
        b.append(T(1095, yy, l, 12, color=NAVY))
        yy += 14 * (l.count("\n") + 1) + 22
    return doc(1200, 590, "".join(b), "Where time goes in a SQL warehouse query")


D["05_query_path"] = query_path


def warehouse_sizing():
    b = []
    b.append(rect(40, 85, 545, 330, WHITE, BLUE, rx=14, sw=2))
    b.append(T(312, 118, "Scale UP — cluster size (2X-Small … 4X-Large)", 15, "bold", color=BLUE))
    sizes = [("XS", 34), ("S", 50), ("M", 70), ("L", 94), ("XL", 124)]
    x = 90
    for n, s in sizes:
        b.append(rect(x, 330 - s, s, s, BLUE_L, BLUE, rx=6))
        b.append(T(x + s / 2, 352, n, 13, "bold", color=BLUE))
        x += s + 28
    b.append(T(312, 388, "for heavier individual queries: big scans & joins, spill to disk", 13, color=NAVY))
    b.append(rect(615, 85, 545, 330, WHITE, GREEN, rx=14, sw=2))
    b.append(T(888, 118, "Scale OUT — min / max clusters", 15, "bold", color=GREEN))
    for i in range(4):
        x = 650 + i * 92
        b.append(rect(x, 230, 76, 76, GREEN_L if i < 3 else WHITE, GREEN, rx=6, dash=(i == 3)))
        b.append(T(x + 38, 274, f"M #{i + 1}", 12.5, "bold", color=GREEN))
    for j in range(6):
        b.append(rect(1030 + (j % 3) * 36, 170 + (j // 3) * 36, 28, 28, AMBER_L, AMBER, rx=4))
    b.append(T(1084, 160, "queued queries", 11.5, "bold", color=AMBER))
    b.append(arrow(1030, 248, 988, 256, AMBER))
    b.append(T(888, 388, "for concurrency: many dashboard / Genie users at peak", 13, color=NAVY))
    b.append(rect(40, 440, 1120, 70, NAVY, NAVY, rx=10))
    b.append(T(600, 470, "Serverless SQL: seconds to start, intelligent workload management, auto-stop in minutes.",
               14.5, "bold", color=WHITE))
    b.append(T(600, 494, "Separate warehouses by workload (BI · ad hoc · ETL) so you can size, tag & charge back each.",
               13, color="#CFE0E5"))
    return doc(1200, 535, "".join(b), "Warehouse sizing: up vs. out")


D["05_warehouse_sizing"] = warehouse_sizing


def latency_cost():
    b = []
    X0, Y0, X1, Y1 = 110, 430, 760, 90
    b.append(f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="{NAVY}" stroke-width="2"/>')
    b.append(f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="{NAVY}" stroke-width="2"/>')
    b.append(T((X0 + X1) / 2, Y0 + 32, "more compute (bigger size, more clusters, materializations)", 13, "bold", color=GRAY))
    cost = f"M{X0 + 10} {Y0 - 30} L {X1 - 20} {Y1 + 20}"
    b.append(f'<path d="{cost}" stroke="{RED}" stroke-width="3.5" fill="none"/>')
    lat_pts = " ".join(f"{X0 + 10 + i * 10.3:.1f},{Y0 - 20 - 300 / (1 + i / 8):.1f}" for i in range(0, 61))
    b.append(f'<polyline points="{lat_pts}" stroke="{BLUE}" stroke-width="3.5" fill="none"/>')
    b.append(T(X1 - 10, Y1 + 14, "cost", 14, "bold", "end", RED))
    b.append(T(X1 - 10, Y0 - 120, "latency", 14, "bold", "end", BLUE))
    sx = X0 + 10 + 18 * 10.3
    b.append(rect(sx - 55, Y1 + 10, 110, Y0 - Y1 - 20, GREEN_L, "none", rx=8, opacity=0.7))
    b.append(T(sx, Y1 + 36, "sweet spot", 14, "bold", color=GREEN))
    b.append(T(sx, Y1 + 54, "meets the SLA", 12, color=GREEN))
    b.append(rect(810, 90, 350, 340, WHITE, LGRAY, rx=12))
    b.append(T(830, 122, "Signals to monitor after a change", 15, "bold", "start"))
    sig = ["p50 / p95 query duration", "time queued at capacity", "bytes read vs. files pruned", "spill to disk",
           "result & disk cache hit rate", "DBUs per day per warehouse", "cost per dashboard / Genie Agent",
           "user-perceived latency (SLA)"]
    for i, s in enumerate(sig):
        b.append(T(835, 160 + i * 33, "▸  " + s, 13.5, "normal", "start", NAVY))
    return doc(1200, 490, "".join(b), "Latency vs. spend: find the knee of the curve")


D["05_latency_cost"] = latency_cost


def powerbi():
    b = []
    b.append(rect(40, 90, 330, 400, BLUE_L, BLUE, rx=14, sw=2))
    b.append(T(205, 122, "Unity Catalog metric view", 17, "bold", color=BLUE))
    items = [("fields", "→ columns (incl. joined dims)"), ("measure inputs", "must be fields too"),
             ("measures", "→ DAX measures"), ("comment / format", "→ field properties"),
             ("certification, grants", "stay in Unity Catalog")]
    for i, (k, v) in enumerate(items):
        y = 145 + i * 66
        b.append(rect(60, y, 290, 54, WHITE, LGRAY, rx=8))
        b.append(T(76, y + 23, k, 13.5, "bold", "start", NAVY, mono=True))
        b.append(T(76, y + 42, v, 12, "normal", "start", GRAY))
    b.append(box(440, 120, 300, 110, "Publish", "Catalog Explorer → Publish →\nPublish to Power BI (one-off)", WHITE, NAVY,
                 tsize=16, ssize=12.5, sw=2))
    b.append(box(440, 270, 300, 110, "Automate", "Lakeflow Job → Power BI task\n(after upstream refresh / schedule)",
                 WHITE, NAVY, tsize=16, ssize=12.5, sw=2))
    b.append(arrow(372, 220, 436, 175, NAVY))
    b.append(arrow(372, 300, 436, 325, NAVY))
    b.append(rect(810, 90, 350, 400, AMBER_L, AMBER, rx=14, sw=2))
    b.append(T(985, 122, "Power BI semantic model", 17, "bold", color=AMBER))
    b.append(box(830, 140, 310, 70, "1 table per metric view", "no relationships to build", WHITE, LGRAY, tsize=14, ssize=12))
    b.append(box(830, 225, 310, 110, "DirectQuery (default)", "live queries to Databricks SQL\nUC row filters, masks & ABAC apply",
                 GREEN_L, GREEN, tsize=14, ssize=12))
    b.append(box(830, 350, 310, 120, "Import", "copy refreshed into Power BI\nPower BI permissions apply\n(UC policies don't cover the copy)",
                 RED_L, RED, tsize=14, ssize=12))
    b.append(arrow(742, 175, 806, 175, NAVY))
    b.append(arrow(742, 325, 806, 300, NAVY))
    b.append(T(600, 530, "One-way sync: edit measures in the metric view, not in Power BI. Republishing updates DAX, adds new fields.",
               13.5, "bold", color=NAVY))
    b.append(T(600, 554, "Beta: a workspace admin enables “Publish Metric Views To Power BI” on the Previews page.",
               12.5, color=GRAY))
    return doc(1200, 580, "".join(b), "Metric views in Power BI: one governed semantic layer")


D["01_powerbi"] = powerbi


# =============================================================================
# 01 - metric view limits to design around
# =============================================================================
def mv_limits():
    cards = [
        ("One source = one grain", RED, RED_L,
         "Each view has a single source.\nJoining a coarser fact (monthly targets)\nonto a finer one (order lines) repeats\nit on every row: SUM is inflated.",
         "Bring both facts to the shared grain in\na SQL source (plan_vs_actual_metrics),\nor build one view per fact."),
        ("Join types: LEFT only", AMBER, AMBER_L,
         "Joins are always LEFT joins from the\nsource: no inner, right or full outer.\nThey are many_to_one by default, so the\nkey must be unique on the joined side.",
         "Need another join type? Write it in a\nSQL source (like plan_vs_actual_metrics).\nTest join keys in CI."),
        ("Query rules", BLUE, BLUE_L,
         "Measures need MEASURE() and a\nGROUP BY. No SELECT *. Filter\nmeasures with HAVING, not WHERE.\nUse names, not display names.",
         "Teach the pattern once:\nSELECT field, MEASURE(m)\nFROM view GROUP BY ALL"),
        ("Results aren't additive", PURPLE, PURPLE_L,
         "A query result is just numbers:\naveraging its ratios or summing its\ndistinct counts downstream gives a\nwrong total.",
         "Ask the metric view for the total at\nthe grain you need instead of\nre-aggregating its output."),
        ("Materialization has limits", GREEN, GREEN_L,
         "Not with row filters, column masks,\ncurrent_user() or parameters. Serves\nthe last refresh. Composed measures\nmay not be served from it.",
         "Cluster the source table first.\nMaterialize only heavy, repeated\ngroupings of atomic measures."),
        ("Runtime-dependent features", NAVY, SLATE_L,
         "Window offset, composed views,\ncertification tags and materialization\nneed a recent runtime.",
         "Use serverless or DBR 17.3 LTS+,\nand dry-run the notebooks on the\nevent workspace."),
    ]
    b = []
    W, H, X0, Y0, GX, GY = 360, 300, 40, 90, 20, 20
    for i, (title, col, fill, limit, fix) in enumerate(cards):
        x = X0 + (i % 3) * (W + GX)
        y = Y0 + (i // 3) * (H + GY)
        b.append(rect(x, y, W, H, WHITE, col, rx=10))
        b.append(f'<rect x="{x}" y="{y}" width="{W}" height="44" rx="10" fill="{fill}"/>')
        b.append(f'<rect x="{x}" y="{y + 34}" width="{W}" height="10" fill="{fill}"/>')
        b.append(f'<rect x="{x}" y="{y}" width="6" height="{H}" fill="{col}"/>')
        b.append(T(x + 22, y + 29, title, 16.5, "bold", "start", col))
        b.append(T(x + 22, y + 72, "LIMIT", 11, "bold", "start", GRAY))
        b.append(T(x + 22, y + 92, limit, 13, "normal", "start", NAVY))
        b.append(f'<line x1="{x + 22}" y1="{y + 180}" x2="{x + W - 22}" y2="{y + 180}" stroke="{LGRAY}" stroke-width="1"/>')
        b.append(T(x + 22, y + 204, "DESIGN AROUND IT", 11, "bold", "start", GREEN))
        b.append(T(x + 22, y + 224, fix, 13, "normal", "start", NAVY))
    return doc(1200, Y0 + 2 * H + GY + 30, "".join(b), "Metric views: limits to design around")


D["01_mv_limits"] = mv_limits


# =============================================================================
# 03 - Deep Dive pitfalls
# =============================================================================
def _table(x, y, cols, rows, widths, head_fill=SLATE_L, rh=30, hl=None, hl_fill=RED_L, hl_color=RED):
    """Small table: cols = header labels, rows = list of row tuples; hl = set of (row, col) to highlight."""
    out, W = [], sum(widths)
    out.append(rect(x, y, W, rh, head_fill, LGRAY, rx=4))
    cx = x
    for c, wdt in zip(cols, widths):
        out.append(T(cx + 10, y + rh * 0.68, c, 12, "bold", "start", GRAY)); cx += wdt
    for r, row in enumerate(rows):
        ry = y + rh * (r + 1)
        out.append(rect(x, ry, W, rh, WHITE, LGRAY, rx=0, sw=1))
        cx = x
        for c, (val, wdt) in enumerate(zip(row, widths)):
            if hl and (r, c) in hl:
                out.append(rect(cx + 2, ry + 3, wdt - 4, rh - 6, hl_fill, "none", rx=3))
                out.append(T(cx + 10, ry + rh * 0.68, val, 12.5, "bold", "start", hl_color))
            else:
                out.append(T(cx + 10, ry + rh * 0.68, val, 12.5, "normal", "start", NAVY, italic=(val.startswith("…"))))
            cx += wdt
    return "".join(out)


def fanout():
    b = []
    b.append(T(40, 100, "sales_targets  ·  one row per region × month", 14, "bold", "start", NAVY))
    b.append(_table(40, 112, ["region", "month", "target"], [("Northeast", "Mar 2026", "R$ 22.4M")], [120, 100, 110]))
    b.append(T(420, 100, "sales  ·  one row per order line", 14, "bold", "start", NAVY))
    b.append(_table(420, 112, ["line", "region", "month"], [("1", "Northeast", "Mar 2026"), ("2", "Northeast", "Mar 2026"),
                                                             ("3", "Northeast", "Mar 2026"), ("… ~11,300 lines", "", "")],
                    [130, 110, 100]))
    b.append(arrow(372, 142, 412, 142, GRAY))
    b.append(T(800, 100, "joined: the target lands on EVERY line", 14, "bold", "start", RED))
    b.append(_table(800, 112, ["line", "target"], [("1", "R$ 22.4M"), ("2", "R$ 22.4M"), ("3", "R$ 22.4M"), ("… ~11,300 lines", "R$ 22.4M")],
                    [170, 190], hl={(0, 1), (1, 1), (2, 1), (3, 1)}))
    b.append(arrow(764, 172, 794, 172, GRAY))
    b.append(box(800, 280, 360, 56, "SUM(target) ≈ R$ 252,000M", "≈ 11,300× too big, and no error", RED_L, RED, RED, RED, tsize=16, ssize=12.5))
    b.append(rect(40, 370, 1120, 92, GREEN_L, GREEN, rx=10))
    b.append(T(64, 400, "The fix: bring both facts to the shared grain first", 16, "bold", "start", GREEN))
    b.append(T(64, 426, "Sum sales to region × month inside a SQL source, then join the targets: one row per region-month, so SUM(target) = R$ 22.4M.",
               13.5, "normal", "start", NAVY))
    b.append(T(64, 448, "That's exactly how plan_vs_actual_metrics is built in 02_Metric_Views.", 13.5, "normal", "start", NAVY))
    return doc(1200, 490, "".join(b), "Pitfall 1 · Fan-out: joining a coarser fact onto a finer one")


def one_to_many():
    b = []
    b.append(T(40, 100, "Naive: start from sales, join customers", 15, "bold", "start", RED))
    b.append(_table(40, 114, ["sales line", "customer", "credit limit"], [("1", "Bar do Silva", "R$ 50k"), ("2", "Bar do Silva", "R$ 50k"),
                                                                      ("3", "Bar do Silva", "R$ 50k"), ("4", "Bar do Silva", "R$ 50k")],
                    [120, 170, 140], hl={(0, 2), (1, 2), (2, 2), (3, 2)}))
    b.append(box(40, 284, 430, 56, "SUM(credit limit) = R$ 200k", "the customer's limit counted once per sales line", RED_L, RED, RED, RED,
                 tsize=16, ssize=12.5))
    b.append(T(620, 100, "Right: start from customers, join sales one_to_many", 15, "bold", "start", GREEN))
    b.append(_table(620, 114, ["customer", "credit limit"], [("Bar do Silva", "R$ 50k")], [220, 140], head_fill=GREEN_L))
    b.append(T(620, 196, "sales (cardinality: one_to_many)", 13, "bold", "start", GRAY))
    b.append(_table(620, 206, ["sales line", "net amount"], [("1", "R$ 1.2k"), ("2", "R$ 0.8k"), ("3", "R$ 1.5k"), ("4", "R$ 0.5k")],
                    [220, 140], head_fill=GREEN_L))
    b.append(path_arrow("M 990 145 C 1030 145, 1030 240, 990 240", GREEN))
    b.append(T(1040, 196, "1 customer\n→ many lines", 12.5, "normal", "start", GREEN))
    b.append(box(620, 370, 540, 56, "credit limit = R$ 50k   ·   net revenue = R$ 4.0k",
                 "customer measures stay at customer grain; sales measures sum the lines", GREEN_L, GREEN, GREEN, GREEN, tsize=15, ssize=12.5))
    return doc(1200, 450, "".join(b), "Pitfall 2 · The wrong grain for customer questions")


def semiadditive():
    b = []
    vals = [v / 207.0 for v in [170.0, 183.6, 197.3, 199.9, 187.6, 174.3, 172.2, 168.9, 172.1, 186.7, 196.4, 207.0]]
    months = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
    x0, base, scale, bw = 60, 360, 190, 38
    b.append(T(40, 100, "Month-end open receivables, 2025 (a balance, not a flow)", 15, "bold", "start", NAVY))
    for i, (v, m) in enumerate(zip(vals, months)):
        x = x0 + i * (bw + 10); h = v * scale
        col = GREEN if i == 11 else LGRAY
        b.append(rect(x, base - h, bw, h, col, "none", rx=3))
        b.append(T(x + bw / 2, base + 20, m, 12.5, "bold" if i == 11 else "normal", "middle", NAVY))
    b.append(T(x0 + 11 * (bw + 10) + bw / 2, base - vals[-1] * scale - 10, "R$ 207M", 12.5, "bold", "middle", GREEN))
    b.append(box(680, 130, 480, 90, "SUM over 2025 = R$ 2,216M  ✗", "adds up 12 snapshots of the same money:\nno customer ever owed that", RED_L, RED, RED, RED,
                 tsize=16, ssize=13))
    b.append(box(680, 245, 480, 90, "semiadditive: last = R$ 207M  ✓", "the closing balance: the December (or latest)\nsnapshot of the period", GREEN_L, GREEN, GREEN, GREEN,
                 tsize=16, ssize=13))
    b.append(T(680, 372, "Still fine to SUM across customers or regions on the same date.", 13.5, "normal", "start", GRAY))
    return doc(1200, 410, "".join(b), "Pitfall 4 · Balances can't be added up over time")


D["03_fanout"] = fanout
D["03_one_to_many"] = one_to_many
D["03_semiadditive"] = semiadditive


# =============================================================================
# 05 - talk to the dashboard with Genie
# =============================================================================
def dashboard_genie():
    b = []
    # --- dashboard mock (left)
    b.append(rect(40, 84, 700, 470, WHITE, LGRAY, rx=12))
    b.append(T(64, 118, "Distribuidora Brasil · Commercial Overview", 17, "bold", "start", NAVY))
    b.append(T(64, 140, "Net revenue, margin, targets and on-time delivery by region and supplier · amounts in BRL", 11.5, "normal", "start", GRAY))
    for i, (lab, val, col) in enumerate([("Net revenue", "R$ 3.3B", NAVY), ("Gross margin %", "19.4%", NAVY),
                                          ("Cases sold", "42.2M", NAVY), ("OTIF", "87.2%", AMBER)]):
        x = 64 + i * 166
        b.append(rect(x, 160, 150, 74, SLATE_L, "none", rx=8))
        b.append(T(x + 14, 184, lab, 11.5, "bold", "start", GRAY))
        b.append(T(x + 14, 218, val, 22, "bold", "start", col))
    b.append(rect(64, 252, 400, 280, SLATE_L, "none", rx=8))
    b.append(T(80, 276, "Net revenue vs. target", 12.5, "bold", "start", NAVY))
    pts_a = [(90, 470), (140, 455), (190, 440), (240, 448), (290, 420), (340, 405), (390, 380), (440, 360)]
    pts_t = [(90, 460), (140, 448), (190, 432), (240, 430), (290, 412), (340, 398), (390, 385), (440, 370)]
    b.append('<polyline fill="none" stroke="%s" stroke-width="3" points="%s"/>' % (BLUE, " ".join(f"{x},{y}" for x, y in pts_a)))
    b.append('<polyline fill="none" stroke="%s" stroke-width="2" stroke-dasharray="6 5" points="%s"/>' % (GRAY, " ".join(f"{x},{y}" for x, y in pts_t)))
    b.append(rect(480, 252, 236, 280, SLATE_L, "none", rx=8))
    b.append(T(496, 276, "OTIF by distribution center", 12.5, "bold", "start", NAVY))
    for i, (dc, v) in enumerate([("Recife", 0.78), ("Manaus", 0.82), ("Caxias", 0.87), ("Goiania", 0.88), ("Contagem", 0.90), ("Jundiai", 0.92)]):
        y = 296 + i * 36
        b.append(T(496, y + 15, dc, 11, "normal", "start", GRAY))
        b.append(rect(560, y + 2, 140 * v, 18, AMBER if i == 0 else LGRAY, "none", rx=3))
    # Ask Genie button
    b.append(rect(600, 100, 120, 32, PURPLE, PURPLE, rx=16))
    b.append(T(660, 121, "✦ Ask Genie", 13, "bold", "middle", WHITE))
    b.append(path_arrow("M 722 116 C 760 116, 760 116, 788 116", PURPLE))
    # --- Genie panel (right)
    b.append(rect(790, 84, 370, 470, WHITE, PURPLE, rx=12, sw=2))
    b.append(f'<rect x="790" y="84" width="370" height="44" rx="12" fill="{PURPLE_L}"/>')
    b.append(f'<rect x="790" y="116" width="370" height="12" fill="{PURPLE_L}"/>')
    b.append(T(810, 112, "✦ Genie · ask about this dashboard", 14, "bold", "start", PURPLE))
    b.append(rect(880, 144, 262, 52, BLUE_L, "none", rx=10))
    b.append(T(896, 166, "What happened to OTIF in the", 12.5, "normal", "start", NAVY))
    b.append(T(896, 184, "Northeast in 2026?", 12.5, "normal", "start", NAVY))
    b.append(rect(806, 210, 338, 300, SLATE_L, "none", rx=10))
    b.append(T(822, 234, "OTIF in the Northeast fell to 62% in", 12.5, "normal", "start", NAVY))
    b.append(T(822, 252, "Feb–May 2026, driven by CD Recife,", 12.5, "normal", "start", NAVY))
    b.append(T(822, 270, "and recovered to 81% in June.", 12.5, "normal", "start", NAVY))
    vals = [("J", 81), ("F", 61), ("M", 61), ("A", 63), ("M", 64), ("J", 81), ("J", 85)]
    for i, (m, v) in enumerate(vals):
        x = 836 + i * 42; h = (v - 40) * 3.2
        col = RED if v < 70 else PURPLE
        b.append(rect(x, 470 - h, 28, h, col, "none", rx=3))
        b.append(T(x + 14, 466 - h, f"{v}%", 10.5, "bold", "middle", col))
        b.append(T(x + 14, 488, m, 11, "normal", "middle", GRAY))
    b.append(T(822, 302, "CD Recife · OTIF by month, 2026", 11.5, "bold", "start", GRAY))
    b.append(T(810, 532, "Answered from the dashboard's datasets · Show SQL", 11.5, "normal", "start", GRAY, italic=True))
    b.append(T(40, 586, "Viewers ask follow-up questions next to the charts, in English or Portuguese. "
               "Genie writes SQL over the same certified metric views, so the numbers match the dashboard.", 13, "normal", "start", GRAY))
    return doc(1200, 610, "".join(b), "Talk to your data: Genie inside the dashboard")


D["05_dashboard_genie"] = dashboard_genie


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in D.items():
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(fn())
        print("wrote", name)
