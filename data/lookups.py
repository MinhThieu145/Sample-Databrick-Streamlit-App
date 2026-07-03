"""Fabricated lookup values for the demo.

Filter widgets and the data generator both read from LOOKUPS instead of
inlining option lists directly, mirroring how a real lookup/reference table
would be consumed later.
"""

LOOKUPS = {
    "status": ["Succeeded", "Failed", "InProgress", "Cancelled", "Queued"],
    "environment": ["dev", "staging", "prod"],
    "owner_team": ["Data Engineering", "Analytics", "Finance", "Marketing Ops"],
    "trigger_type": ["Scheduled", "Manual", "Child Pipeline"],
}

# Weighted so Succeeded dominates, with a realistic minority Failed and a
# handful of InProgress/Cancelled/Queued. Must sum to 1.0.
STATUS_WEIGHTS = {
    "Succeeded": 0.70,
    "Failed": 0.12,
    "InProgress": 0.06,
    "Cancelled": 0.05,
    "Queued": 0.07,
}

STATUS_ICONS = {
    "Succeeded": "✅",
    "Failed": "❌",
    "InProgress": "🔄",
    "Cancelled": "⏸️",
    "Queued": "⏳",
}

PIPELINE_NAMES = [
    "ingest_sales_daily",
    "transform_customer_360",
    "load_finance_mart",
    "ingest_web_clickstream",
    "transform_product_catalog",
    "load_marketing_attribution",
    "ingest_erp_gl_daily",
    "transform_customer_churn_features",
    "load_inventory_snapshot",
    "ingest_support_tickets",
    "transform_sales_forecast_inputs",
    "load_hr_headcount_mart",
    "ingest_pos_transactions",
    "transform_supplier_scorecard",
    "load_ar_ap_reconciliation",
    "ingest_campaign_performance",
    "transform_customer_segmentation",
    "load_pricing_elasticity_mart",
]

ERROR_MESSAGES = [
    "Source table raw.sales_transactions not found",
    "Timeout waiting for upstream dependency ingest_sales_daily",
    "Schema validation failed: column customer_id type mismatch",
    "Authentication failed against linked service adls-prod-01",
    "Out of memory: data flow exceeded allotted integration runtime capacity",
    "Duplicate primary key violation while writing to staging.customer_360",
    "Upstream file not found: /raw/finance/gl_export_2026-06-30.csv",
    "Connection reset by peer while reading from source SQL pool",
]

INVOKED_BY_NAMES = [
    "svc-adf-scheduler",
    "svc-adf-scheduler",
    "svc-adf-scheduler",
    "j.martinez",
    "a.chen",
    "r.patel",
    "m.okonkwo",
    "svc-child-pipeline-trigger",
]
