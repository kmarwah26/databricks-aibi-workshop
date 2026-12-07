"""Sales Pulse - a Databricks App (Streamlit) for Distribuidora Brasil field sales and key-account managers.

* Reads certified KPIs from the `sales_metrics` metric view ON BEHALF OF THE USER (user authorization),
  so Unity Catalog permissions apply to the person using the app.
* Writes trade-promotion / credit-review requests to an app-owned table AS THE APP'S SERVICE PRINCIPAL.
"""
import os

import pandas as pd
import streamlit as st
from databricks import sql
from databricks.sdk.core import Config

cfg = Config()  # DATABRICKS_HOST / CLIENT_ID / CLIENT_SECRET are injected by Databricks Apps
HTTP_PATH = f"/sql/1.0/warehouses/{os.environ['DATABRICKS_WAREHOUSE_ID']}"   # from the sql-warehouse resource
METRIC_VIEW = os.environ.get("METRIC_VIEW", "main.aibi_workshop.sales_metrics")
REQUESTS_TABLE = os.environ.get("REQUESTS_TABLE", "main.aibi_workshop.app_requests")

user = st.context.headers.get("x-forwarded-email", "unknown user")


def user_connection():
    """Connect as the signed-in user (needs the `sql` user-authorization scope)."""
    token = st.context.headers.get("x-forwarded-access-token")
    if not token:  # user authorization not enabled -> fall back to the app identity
        return app_connection()
    return sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH, access_token=token)


def app_connection():
    """Connect as the app's service principal."""
    return sql.connect(server_hostname=cfg.host, http_path=HTTP_PATH, credentials_provider=lambda: cfg.authenticate)


@st.cache_data(ttl=600, show_spinner="Loading…")
def _cached_query(statement: str, params: tuple, cache_user: str) -> pd.DataFrame:
    # cache_user is part of the cache key: results can differ per user, so never share them
    with user_connection() as conn, conn.cursor() as cur:
        cur.execute(statement, dict(params))
        return cur.fetchall_arrow().to_pandas()


def query(statement: str, params: dict | None = None) -> pd.DataFrame:
    return _cached_query(statement, tuple(sorted((params or {}).items())), user)


st.set_page_config(page_title="Sales Pulse", layout="wide")
st.title("📈 Sales Pulse · Distribuidora Brasil")
st.caption(f"Signed in as {user} · certified metrics from `{METRIC_VIEW}`")

c1, c2, c3 = st.columns(3)
region = c1.selectbox("Region", query(f"SELECT region FROM {METRIC_VIEW} GROUP BY ALL ORDER BY region")["region"].tolist())
supplier = c2.selectbox("Supplier", query(f"SELECT supplier FROM {METRIC_VIEW} GROUP BY ALL ORDER BY supplier")["supplier"].tolist())
year = c3.selectbox("Year", [2026, 2025, 2024, 2023])
params = {"region": region, "supplier": supplier, "year": year}
where = "WHERE region = :region AND supplier = :supplier AND order_year = :year"

kpi = query(f"""SELECT MEASURE(net_revenue) AS net_revenue, MEASURE(gross_margin_pct) AS gm_pct,
                       MEASURE(active_customers) AS active_customers, MEASURE(avg_order_value) AS aov
                FROM {METRIC_VIEW} {where}""", params).iloc[0]
k = st.columns(4)
k[0].metric("Net revenue", f"R$ {float(kpi.net_revenue or 0) / 1e6:,.1f}M")
k[1].metric("Gross margin", f"{float(kpi.gm_pct or 0):.1%}")
k[2].metric("Active customers", f"{int(kpi.active_customers or 0):,}")
k[3].metric("Avg order value", f"R$ {float(kpi.aov or 0):,.0f}")

trend = query(f"""SELECT order_month, category, MEASURE(net_revenue) AS net_revenue
                  FROM {METRIC_VIEW} {where} GROUP BY ALL ORDER BY order_month""", params)
st.subheader("Net revenue by month and category")
st.line_chart(trend, x="order_month", y="net_revenue", color="category")

brands = query(f"""SELECT brand, MEASURE(net_revenue) AS net_revenue, MEASURE(cases_sold) AS cases,
                          MEASURE(gross_margin_pct) AS gross_margin_pct
                   FROM {METRIC_VIEW} {where} GROUP BY ALL ORDER BY net_revenue DESC LIMIT 10""", params)
st.subheader("Top brands")
st.dataframe(brands, hide_index=True, use_container_width=True)

st.subheader("Request a trade promotion or credit review")
with st.form("request", clear_on_submit=True):
    customer = st.text_input("Customer name")
    brand = st.selectbox("Brand", brands["brand"].tolist() or ["(any)"])
    request_type = st.selectbox("Request type", ["Trade promotion", "Price exception", "Credit limit review"])
    note = st.text_area("Details")
    if st.form_submit_button("Submit") and customer and note:
        with app_connection() as conn, conn.cursor() as cur:   # app-owned table -> app identity
            cur.execute(
                f"""INSERT INTO {REQUESTS_TABLE}
                    (requested_at, requested_by, region, supplier, brand, customer_name, request_type, note)
                    VALUES (current_timestamp(), :by, :region, :supplier, :brand, :customer, :type, :note)""",
                {"by": user, "region": region, "supplier": supplier, "brand": brand,
                 "customer": customer, "type": request_type, "note": note},
            )
        st.success("Request submitted ✅")
