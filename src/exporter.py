"""Export utilities: CSV, Excel, KPI summary, standalone HTML charts, and executive PDF report."""

from __future__ import annotations

from datetime import datetime
import io
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
from fpdf import FPDF

from src.analytics import (
    compute_kpis,
    format_currency,
    grouped_summary,
    monthly_sales_summary,
    top_products,
)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Sales Data") -> bytes:
    """Serialize a DataFrame to an Excel (.xlsx) byte buffer."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return buf.getvalue()


def kpis_to_csv_bytes(kpis: dict) -> bytes:
    """Export KPI dictionary as a clean two-column CSV."""
    rows = [
        ("Total Sales Revenue", round(kpis["total_sales"], 2)),
        ("Total Profit", round(kpis["total_profit"], 2)),
        ("Total Orders", int(kpis["total_orders"])),
        ("Total Customers", int(kpis["total_customers"])),
        ("Total Units Sold", int(kpis["total_units"])),
        ("Average Order Value", round(kpis["avg_order_value"], 2)),
        ("Profit Margin (%)", round(kpis["profit_margin"], 2)),
        ("Sales Growth (%)", round(kpis["sales_growth_pct"], 2) if kpis["sales_growth_pct"] is not None else "N/A"),
        ("Profit Growth (%)", round(kpis["profit_growth_pct"], 2) if kpis["profit_growth_pct"] is not None else "N/A"),
        ("Comparison Period", kpis["growth_label"]),
        ("Generated At", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    ]
    return pd.DataFrame(rows, columns=["Metric", "Value"]).to_csv(index=False).encode("utf-8")


def kpis_to_json_bytes(kpis: dict) -> bytes:
    """Export KPI dictionary as formatted JSON."""
    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "metrics": {
            k: (round(v, 4) if isinstance(v, float) else v)
            for k, v in kpis.items()
        },
    }
    return json.dumps(payload, indent=2).encode("utf-8")


def plotly_fig_to_html_bytes(fig: go.Figure) -> bytes:
    """Export any interactive Plotly chart as a standalone HTML file."""
    return fig.to_html(include_plotlyjs="cdn", full_html=True).encode("utf-8")


def _safe_pdf_text(text: str) -> str:
    """Sanitize Unicode strings for standard Latin-1 PDF fonts."""
    replacements = {
        "—": "-",
        "–": "-",
        "×": "x",
        "→": "->",
        "▲": "+",
        "▼": "-",
        "·": "|",
        "’": "'",
        "‘": "'",
        "“": '"',
        "”": '"',
        "₹": "INR ",
        "€": "EUR ",
        "£": "GBP ",
        "²": "2",
        "•": "-",
    }
    out = str(text)
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("latin-1", errors="replace").decode("latin-1")


def _render_monthly_trend_png(monthly_df: pd.DataFrame, currency_label: str) -> io.BytesIO:
    """Render a crisp high-DPI monthly revenue/profit Matplotlib chart for the PDF report."""
    fig, ax = plt.subplots(figsize=(7.6, 3.0), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFD")

    labels = monthly_df["month_label"].tail(18).tolist()
    sales = (monthly_df["sales"].tail(18) / 1000.0).tolist()
    profit = (monthly_df["profit"].tail(18) / 1000.0).tolist()
    x = range(len(labels))

    ax.bar(x, sales, color="#0F3D75", alpha=0.88, width=0.62, label="Revenue")
    ax.plot(x, profit, color="#2B7DE9", marker="o", linewidth=2.2, markersize=4, label="Profit")
    ax.set_title("Monthly Revenue vs Profit Trend (K)", fontsize=11, fontweight="bold", color="#0B1F3A", pad=10)
    ax.set_ylabel(f"Amount ({currency_label}K)", fontsize=8.5, color="#334155")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=38, ha="right", fontsize=7.2, color="#334155")
    ax.tick_params(axis="y", labelsize=8, colors="#334155")
    ax.grid(axis="y", color="#DCE5F0", linestyle="--", linewidth=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_category_region_png(cat_df: pd.DataFrame, reg_df: pd.DataFrame, currency_label: str) -> io.BytesIO:
    """Render side-by-side Category and Region horizontal bar charts for PDF."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    for ax, data, col, title, color in [
        (ax1, cat_df.head(6), "category", "Revenue by Category (K)", "#0F3D75"),
        (ax2, reg_df.head(6), "region", "Revenue by Region (K)", "#2B7DE9"),
    ]:
        ax.set_facecolor("#F8FAFD")
        d = data.iloc[::-1]
        ax.barh(d[col].astype(str), d["sales"] / 1000.0, color=color, alpha=0.9, height=0.6)
        ax.set_title(title, fontsize=10, fontweight="bold", color="#0B1F3A", pad=8)
        ax.set_xlabel(f"{currency_label}K", fontsize=8, color="#334155")
        ax.tick_params(labelsize=7.5, colors="#334155")
        ax.grid(axis="x", color="#DCE5F0", linestyle="--", linewidth=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_color("#CBD5E1")

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


class _SalesReportPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(11, 31, 58)
        self.rect(0, 0, 210, 12, "F")
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(255, 255, 255)
        self.set_xy(12, 3)
        self.cell(120, 6, "PulseBI - AI-Powered Sales Analytics Report")
        self.set_xy(145, 3)
        self.cell(53, 6, datetime.now().strftime("%Y-%m-%d"), align="R")
        self.ln(14)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, f"Generated by PulseBI Analytics Dashboard  |  Page {self.page_no()}", align="C")


def generate_pdf_report(
    df: pd.DataFrame,
    full_df: pd.DataFrame | None = None,
    insights: dict | None = None,
    forecast_res: dict | None = None,
    currency: str = "$",
    report_title: str = "Executive Sales Analytics Report",
    filter_summary: str = "All records (no filters applied)",
) -> bytes:
    """Build a polished, multi-page executive PDF sales report entirely from live data."""
    kpis = compute_kpis(df, full_df)
    monthly = monthly_sales_summary(df)
    cat_sum = grouped_summary(df, "category")
    reg_sum = grouped_summary(df, "region")
    top_p = top_products(df, metric="profit", n=8, ascending=False)
    cur_label = _safe_pdf_text(currency)

    pdf = _SalesReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Navy executive banner header
    pdf.set_fill_color(11, 31, 58)
    pdf.rect(0, 0, 210, 42, "F")
    pdf.set_fill_color(43, 125, 233)
    pdf.rect(0, 42, 210, 2.5, "F")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(14, 10)
    pdf.cell(0, 10, _safe_pdf_text(report_title))

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(209, 227, 248)
    pdf.set_xy(14, 21)
    date_span = "N/A"
    if not df.empty and "order_date" in df.columns:
        date_span = f"{df['order_date'].min().strftime('%Y-%m-%d')} to {df['order_date'].max().strftime('%Y-%m-%d')}"
    pdf.cell(0, 6, f"Period: {date_span}   |   Records Analyzed: {len(df):,}   |   Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    pdf.set_xy(14, 29)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.cell(0, 6, _safe_pdf_text(f"Scope: {filter_summary}"))

    # KPI Summary Cards (2 rows x 3 cards + Growth banner)
    pdf.set_y(51)
    pdf.set_text_color(11, 31, 58)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Executive KPI Summary", ln=True)

    kpi_cards = [
        ("TOTAL REVENUE", format_currency(kpis["total_sales"], currency)),
        ("TOTAL PROFIT", format_currency(kpis["total_profit"], currency)),
        ("PROFIT MARGIN", f"{kpis['profit_margin']:.1f}%"),
        ("TOTAL ORDERS", f"{kpis['total_orders']:,}"),
        ("UNIQUE CUSTOMERS", f"{kpis['total_customers']:,}"),
        ("AVG ORDER VALUE", format_currency(kpis["avg_order_value"], currency)),
    ]
    start_x = 14
    card_w = 58
    card_h = 20
    gap = 4
    y_pos = pdf.get_y() + 2
    for idx, (label, val) in enumerate(kpi_cards):
        row = idx // 3
        col = idx % 3
        cx = start_x + col * (card_w + gap)
        cy = y_pos + row * (card_h + gap)
        pdf.set_fill_color(244, 247, 251)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(cx, cy, card_w, card_h, "DF")
        pdf.set_fill_color(43, 125, 233)
        pdf.rect(cx, cy, card_w, 1.5, "F")
        pdf.set_xy(cx + 3, cy + 4)
        pdf.set_font("Helvetica", "B", 7.2)
        pdf.set_text_color(82, 101, 128)
        pdf.cell(card_w - 6, 4, _safe_pdf_text(label))
        pdf.set_xy(cx + 3, cy + 9.5)
        pdf.set_font("Helvetica", "B", 13.5)
        pdf.set_text_color(11, 31, 58)
        pdf.cell(card_w - 6, 7, _safe_pdf_text(val))

    pdf.set_y(y_pos + 2 * (card_h + gap) + 1)
    growth_str = f"{kpis['sales_growth_pct']:+.1f}%" if kpis["sales_growth_pct"] is not None else "N/A"
    pdf.set_fill_color(220, 235, 255)
    pdf.set_draw_color(15, 61, 117)
    pdf.rect(14, pdf.get_y(), 182, 9, "DF")
    pdf.set_xy(18, pdf.get_y() + 2)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(15, 61, 117)
    pdf.cell(0, 5, _safe_pdf_text(f"Sales Growth Rate ({kpis['growth_label']}): {growth_str}    |    Total Units Sold: {kpis['total_units']:,}"))
    pdf.ln(12)

    # Embedded Trend Chart
    if not monthly.empty:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(11, 31, 58)
        pdf.cell(0, 8, "2. Revenue & Profit Performance Trend", ln=True)
        trend_buf = _render_monthly_trend_png(monthly, cur_label)
        pdf.image(trend_buf, x=14, y=pdf.get_y() + 1, w=182)
        pdf.ln(74)

    # Category & Region chart
    if not cat_sum.empty and not reg_sum.empty:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(11, 31, 58)
        pdf.cell(0, 8, "3. Category & Regional Breakdown", ln=True)
        cr_buf = _render_category_region_png(cat_sum, reg_sum, cur_label)
        pdf.image(cr_buf, x=14, y=pdf.get_y() + 1, w=182)
        pdf.ln(68)

    # Page 2: Tables, ML Forecast & Insights
    pdf.add_page()
    pdf.set_y(18)

    # Top Profitable Products Table
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(11, 31, 58)
    pdf.cell(0, 8, "4. Top Performing Products by Profit", ln=True)

    col_widths = [72, 34, 28, 28, 20]
    headers = ["Product Name", "Category", "Revenue", "Profit", "Margin"]
    pdf.set_fill_color(15, 61, 117)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.5)
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, fill=True, align="C" if h != "Product Name" else "L")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(15, 23, 42)
    for i, row in top_p.iterrows():
        fill = i % 2 == 1
        pdf.set_fill_color(244, 247, 251)
        pdf.cell(col_widths[0], 6.5, _safe_pdf_text(str(row["product_name"])[:38]), border=1, fill=fill)
        pdf.cell(col_widths[1], 6.5, _safe_pdf_text(str(row["category"])[:18]), border=1, fill=fill)
        pdf.cell(col_widths[2], 6.5, _safe_pdf_text(format_currency(row["sales"], currency)), border=1, fill=fill, align="R")
        pdf.cell(col_widths[3], 6.5, _safe_pdf_text(format_currency(row["profit"], currency)), border=1, fill=fill, align="R")
        pdf.cell(col_widths[4], 6.5, f"{row['margin_pct']:.1f}%", border=1, fill=fill, align="R")
        pdf.ln()
    pdf.ln(6)

    # Regional Summary Table
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(11, 31, 58)
    pdf.cell(0, 8, "5. Regional Performance Summary", ln=True)
    r_widths = [40, 34, 34, 24, 24, 26]
    r_headers = ["Region", "Revenue", "Profit", "Margin", "Orders", "Share"]
    pdf.set_fill_color(15, 61, 117)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8.5)
    for w, h in zip(r_widths, r_headers):
        pdf.cell(w, 7, h, border=1, fill=True, align="C" if h != "Region" else "L")
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(15, 23, 42)
    for i, row in reg_sum.iterrows():
        fill = i % 2 == 1
        pdf.set_fill_color(244, 247, 251)
        pdf.cell(r_widths[0], 6.5, _safe_pdf_text(str(row["region"])), border=1, fill=fill)
        pdf.cell(r_widths[1], 6.5, _safe_pdf_text(format_currency(row["sales"], currency)), border=1, fill=fill, align="R")
        pdf.cell(r_widths[2], 6.5, _safe_pdf_text(format_currency(row["profit"], currency)), border=1, fill=fill, align="R")
        pdf.cell(r_widths[3], 6.5, f"{row['margin_pct']:.1f}%", border=1, fill=fill, align="R")
        pdf.cell(r_widths[4], 6.5, f"{int(row['orders']):,}", border=1, fill=fill, align="R")
        pdf.cell(r_widths[5], 6.5, f"{row['sales_share_pct']:.1f}%", border=1, fill=fill, align="R")
        pdf.ln()
    pdf.ln(6)

    # ML Forecast Summary (if available)
    if forecast_res and not forecast_res.get("error"):
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(11, 31, 58)
        pdf.cell(0, 8, f"6. ML Sales Forecast ({forecast_res['horizon_days']}-Day Projection)", ln=True)
        m = forecast_res["metrics"]
        pdf.set_fill_color(244, 247, 251)
        pdf.set_draw_color(203, 213, 225)
        box_y = pdf.get_y()
        pdf.rect(14, box_y, 182, 18, "DF")
        pdf.set_xy(18, box_y + 3)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(15, 61, 117)
        pdf.cell(
            0, 5,
            _safe_pdf_text(
                f"Model: {forecast_res['selected_model']}   |   "
                f"Projected Next {forecast_res['horizon_days']}d Revenue: "
                f"{format_currency(forecast_res['predicted_total'], currency)} "
                f"({forecast_res['projected_change_pct']:+.1f}% vs recent {forecast_res['horizon_days']}d)"
            ),
            ln=True,
        )
        pdf.set_xy(18, box_y + 10)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(51, 65, 85)
        pdf.cell(
            0, 5,
            _safe_pdf_text(
                f"Holdout Evaluation -> MAE: {format_currency(m['MAE'], currency)}   |   "
                f"RMSE: {format_currency(m['RMSE'], currency)}   |   "
                f"R2: {m['R²']:.3f}   |   MAPE: {m['MAPE %']:.1f}%"
            ),
        )
        pdf.set_y(box_y + 23)

    # Automated Business Insights & Recommendations
    if insights:
        section_num = "7" if (forecast_res and not forecast_res.get("error")) else "6"
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(11, 31, 58)
        pdf.cell(0, 8, f"{section_num}. Automated Business Insights & Recommendations", ln=True)

        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(15, 61, 117)
        pdf.cell(0, 6, "Key Highlights:", ln=True)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(51, 65, 85)
        for item in insights.get("highlights", [])[:5]:
            txt = f"- {item['title']}: {item['body']}"
            pdf.multi_cell(0, 4.8, _safe_pdf_text(txt))
            pdf.ln(1)

        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(15, 61, 117)
        pdf.cell(0, 6, "Recommended Actions:", ln=True)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(51, 65, 85)
        for item in insights.get("recommendations", [])[:5]:
            txt = f"- {item['title']}: {item['body']}"
            pdf.multi_cell(0, 4.8, _safe_pdf_text(txt))
            pdf.ln(1)

    return bytes(pdf.output())
