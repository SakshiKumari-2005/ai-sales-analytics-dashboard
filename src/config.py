"""Configuration constants, theme palettes, and schema definitions."""

from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SAMPLE_DATA_PATH = DATA_DIR / "sample_sales_data.csv"
SQLITE_DB_PATH = DATA_DIR / "sales_analytics.db"

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Application metadata
APP_TITLE = "PulseBI · AI Sales Analytics"
APP_SUBTITLE = "Enterprise Business Intelligence & Predictive Analytics"
APP_VERSION = "1.0.0"

# Navigation items: (label, icon, key)
NAV_ITEMS = [
    ("Overview Dashboard", "📊", "overview"),
    ("Sales Analysis", "📈", "sales_analysis"),
    ("Product Performance", "📦", "product_performance"),
    ("Customer Analytics", "👥", "customer_analytics"),
    ("Regional Analysis", "🗺️", "regional_analysis"),
    ("Sales Forecasting", "🤖", "sales_forecasting"),
    ("Business Insights", "💡", "business_insights"),
    ("Dataset Management", "🗂️", "dataset_management"),
]

# Navy blue, white, and light blue professional color themes
THEMES = {
    "light": {
        "name": "light",
        "bg": "#F4F7FB",
        "surface": "#FFFFFF",
        "surface_alt": "#EDF3FA",
        "sidebar_bg": "#0B1F3A",
        "sidebar_surface": "#122B4E",
        "sidebar_text": "#F1F5F9",
        "sidebar_muted": "#9FB3C8",
        "sidebar_border": "#1E3A5F",
        "primary": "#0F3D75",
        "primary_light": "#2B7DE9",
        "accent": "#4DA3FF",
        "accent_soft": "#DCEBFF",
        "navy": "#0B1F3A",
        "text": "#0F172A",
        "text_muted": "#526580",
        "border": "#D9E4F1",
        "grid": "#E6EEF7",
        "success": "#0D9488",
        "warning": "#D97706",
        "danger": "#DC2626",
        "forecast": "#F59E0B",
        "forecast_band": "rgba(245, 158, 11, 0.16)",
        "chart_sequence": [
            "#0F3D75",
            "#2B7DE9",
            "#56B4E9",
            "#0D9488",
            "#6366F1",
            "#F59E0B",
            "#38BDF8",
            "#1E40AF",
        ],
        "heatmap_scale": [
            [0.0, "#EDF4FC"],
            [0.25, "#B7D5F6"],
            [0.5, "#5A9EE8"],
            [0.75, "#1E5AA8"],
            [1.0, "#0B1F3A"],
        ],
        "plotly_template": "plotly_white",
    },
    "dark": {
        "name": "dark",
        "bg": "#081426",
        "surface": "#0F223D",
        "surface_alt": "#152E50",
        "sidebar_bg": "#060F1D",
        "sidebar_surface": "#0D1E36",
        "sidebar_text": "#F1F5F9",
        "sidebar_muted": "#90A9C6",
        "sidebar_border": "#1A3354",
        "primary": "#4DA3FF",
        "primary_light": "#7CC0FF",
        "accent": "#38BDF8",
        "accent_soft": "rgba(77, 163, 255, 0.18)",
        "navy": "#0B1F3A",
        "text": "#EDF4FC",
        "text_muted": "#9AB0CB",
        "border": "#1F3B61",
        "grid": "#1B3354",
        "success": "#2DD4BF",
        "warning": "#FBBF24",
        "danger": "#F87171",
        "forecast": "#FBBF24",
        "forecast_band": "rgba(251, 191, 36, 0.18)",
        "chart_sequence": [
            "#4DA3FF",
            "#38BDF8",
            "#818CF8",
            "#2DD4BF",
            "#FBBF24",
            "#60A5FA",
            "#A78BFA",
            "#34D399",
        ],
        "heatmap_scale": [
            [0.0, "#0F223D"],
            [0.25, "#193D6B"],
            [0.5, "#2B6CB0"],
            [0.75, "#4DA3FF"],
            [1.0, "#BAE6FD"],
        ],
        "plotly_template": "plotly_dark",
    },
}

# Canonical column names expected by analytics engine
CANONICAL_COLUMNS = [
    "order_id",
    "order_date",
    "customer_id",
    "customer_name",
    "customer_segment",
    "product_name",
    "category",
    "sub_category",
    "region",
    "city",
    "payment_method",
    "quantity",
    "unit_price",
    "discount",
    "sales",
    "cost",
    "profit",
]

# Synonym dictionary used for automatic column detection on uploaded CSV/Excel files
COLUMN_SYNONYMS = {
    "order_id": ["order id", "order_id", "orderid", "invoice", "invoice_id", "invoice no", "transaction_id", "txn_id", "id"],
    "order_date": ["order date", "order_date", "orderdate", "date", "sale_date", "sales_date", "transaction_date", "invoice_date", "timestamp"],
    "customer_id": ["customer id", "customer_id", "customerid", "cust_id", "client_id", "user_id", "buyer_id"],
    "customer_name": ["customer name", "customer_name", "customer", "client_name", "client", "buyer_name", "buyer"],
    "customer_segment": ["customer segment", "customer_segment", "segment", "tier", "customer_type", "channel", "market"],
    "product_name": ["product name", "product_name", "product", "item_name", "item", "sku_name", "description", "title"],
    "category": ["category", "product_category", "prod_category", "cat", "department", "product_line", "line"],
    "sub_category": ["sub category", "sub_category", "sub-category", "subcategory", "sub_cat", "brand"],
    "region": ["region", "territory", "zone", "area", "country", "state", "market_region"],
    "city": ["city", "town", "location", "branch", "store_city", "metro"],
    "payment_method": ["payment method", "payment_method", "payment", "pay_method", "payment_type", "mode_of_payment", "tender"],
    "quantity": ["quantity", "qty", "units", "units_sold", "count", "order_qty", "volume"],
    "unit_price": ["unit price", "unit_price", "price", "item_price", "selling_price", "rate", "list_price"],
    "discount": ["discount", "discount_pct", "disc", "discount_rate", "promo_discount"],
    "sales": ["sales", "revenue", "total_sales", "total_revenue", "amount", "total_amount", "net_sales", "gross_sales", "order_total", "total"],
    "cost": ["cost", "cogs", "total_cost", "cost_of_goods", "unit_cost", "expense"],
    "profit": ["profit", "net_profit", "margin_amount", "gross_profit", "earnings", "income"],
}
