"""Automated, fully data-driven Business Insights & Recommendation Engine."""

from __future__ import annotations

import pandas as pd

from src.analytics import (
    compute_kpis,
    format_currency,
    grouped_summary,
    monthly_sales_summary,
    top_products,
)


def generate_business_insights(
    df: pd.DataFrame,
    full_df: pd.DataFrame | None = None,
    currency: str = "$",
) -> dict:
    """Derive executive highlights and actionable recommendations directly from the dataset."""
    if df is None or df.empty:
        return {"highlights": [], "recommendations": [], "patterns": [], "summary_bullets": []}

    kpis = compute_kpis(df, full_df)
    monthly = monthly_sales_summary(df)
    reg_sum = grouped_summary(df, "region")
    cat_sum = grouped_summary(df, "category")
    seg_sum = grouped_summary(df, "customer_segment")
    pay_sum = grouped_summary(df, "payment_method")
    top_prof = top_products(df, metric="profit", n=3, ascending=False)
    low_rev = top_products(df, metric="sales", n=5, ascending=True)
    low_margin = top_products(df, metric="margin_pct", n=5, ascending=True)

    highlights: list[dict] = []
    recommendations: list[dict] = []
    patterns: list[dict] = []
    summary_bullets: list[str] = []

    # 1. Best-performing month
    if not monthly.empty:
        best_m = monthly.loc[monthly["sales"].idxmax()]
        worst_m = monthly.loc[monthly["sales"].idxmin()]
        highlights.append(
            {
                "title": f"Best-Performing Month: {best_m['month_label']}",
                "body": (
                    f"Generated {format_currency(best_m['sales'], currency)} in revenue and "
                    f"{format_currency(best_m['profit'], currency)} in profit across "
                    f"{int(best_m['orders']):,} orders ({best_m['margin_pct']:.1f}% margin). "
                    f"Lowest month was {worst_m['month_label']} at {format_currency(worst_m['sales'], currency)}."
                ),
                "metric": f"{format_currency(best_m['sales'], currency)} peak revenue",
                "tone": "positive",
            }
        )
        summary_bullets.append(
            f"Best month: {best_m['month_label']} ({format_currency(best_m['sales'], currency)} revenue)."
        )
        # Seasonality recommendation
        ratio = best_m["sales"] / max(worst_m["sales"], 1.0)
        if ratio >= 1.35:
            recommendations.append(
                {
                    "title": "Plan Inventory & Campaigns Around Peak Seasonality",
                    "body": (
                        f"Peak monthly revenue ({best_m['month_label']}) is {ratio:.2f}× higher than "
                        f"your trough ({worst_m['month_label']}). Pre-position inventory 4–6 weeks ahead of peak "
                        f"months and run targeted bundles during slower months to smooth cash flow."
                    ),
                    "metric": f"{ratio:.2f}× peak-to-trough ratio",
                    "tone": "info",
                }
            )

    # 2. Most profitable product
    if not top_prof.empty:
        p0 = top_prof.iloc[0]
        highlights.append(
            {
                "title": f"Most Profitable Product: {p0['product_name']}",
                "body": (
                    f"In the {p0['category']} category, this SKU produced "
                    f"{format_currency(p0['profit'], currency)} in profit from "
                    f"{format_currency(p0['sales'], currency)} in revenue "
                    f"({p0['margin_pct']:.1f}% profit margin across {int(p0['units']):,} units)."
                ),
                "metric": f"{p0['margin_pct']:.1f}% margin",
                "tone": "positive",
            }
        )
        summary_bullets.append(
            f"Top profit product: {p0['product_name']} ({format_currency(p0['profit'], currency)} profit)."
        )

    # 3. Highest revenue-generating region
    if not reg_sum.empty:
        r0 = reg_sum.iloc[0]
        r_last = reg_sum.iloc[-1]
        highlights.append(
            {
                "title": f"Leading Region: {r0['region']}",
                "body": (
                    f"Contributes {r0['sales_share_pct']:.1f}% of total sales "
                    f"({format_currency(r0['sales'], currency)}) with a {r0['margin_pct']:.1f}% profit margin. "
                    f"Smallest region is {r_last['region']} ({r_last['sales_share_pct']:.1f}% share)."
                ),
                "metric": f"{r0['sales_share_pct']:.1f}% revenue share",
                "tone": "info",
            }
        )
        summary_bullets.append(
            f"Leading region: {r0['region']} ({r0['sales_share_pct']:.1f}% share, {format_currency(r0['sales'], currency)})."
        )
        if len(reg_sum) > 1 and r0["sales"] > r_last["sales"] * 1.4:
            recommendations.append(
                {
                    "title": f"Replicate {r0['region']} Playbook in {r_last['region']}",
                    "body": (
                        f"{r0['region']} generates {format_currency(r0['sales'], currency)} vs "
                        f"{format_currency(r_last['sales'], currency)} in {r_last['region']}. "
                        f"Evaluate regional product mix, rep coverage, and localized promos to unlock upside in {r_last['region']}."
                    ),
                    "metric": f"{format_currency(r0['sales'] - r_last['sales'], currency)} gap",
                    "tone": "info",
                }
            )

    # 4. Sales growth or decline
    growth = kpis["sales_growth_pct"]
    if growth is not None:
        is_up = growth >= 0
        verb = "Growth" if is_up else "Decline"
        highlights.append(
            {
                "title": f"Sales {verb} Detected ({kpis['growth_label']})",
                "body": (
                    f"Total revenue moved {growth:+.1f}% compared with the comparison window, "
                    f"while order count shifted {(kpis['orders_growth_pct'] or 0):+.1f}% and "
                    f"profit shifted {(kpis['profit_growth_pct'] or 0):+.1f}%."
                ),
                "metric": f"{growth:+.1f}% sales delta",
                "tone": "positive" if is_up else "danger",
            }
        )
        summary_bullets.append(f"Sales trajectory ({kpis['growth_label']}): {growth:+.1f}%.")
        if not is_up:
            recommendations.append(
                {
                    "title": "Investigate Revenue Contraction Drivers",
                    "body": (
                        f"Sales declined {growth:.1f}% ({kpis['growth_label']}). "
                        f"Audit churned repeat customers, average discount depth, and underperforming SKUs "
                        f"to arrest decline before the next quarter."
                    ),
                    "metric": "Priority: High",
                    "tone": "danger",
                }
            )

    # 5. Low-performing / margin-erosion products
    if not low_margin.empty:
        lm0 = low_margin.iloc[0]
        is_loss = lm0["profit"] < 0
        highlights.append(
            {
                "title": f"Margin Watch: {lm0['product_name']}",
                "body": (
                    f"Lowest margin product at {lm0['margin_pct']:.1f}% margin "
                    f"(profit: {format_currency(lm0['profit'], currency)}, "
                    f"avg discount: {lm0['avg_discount'] * 100:.1f}%). "
                    + (
                        "This item is currently destroying net profit!"
                        if is_loss
                        else "Consider tightening discounts or renegotiating unit cost."
                    )
                ),
                "metric": f"{lm0['margin_pct']:.1f}% margin",
                "tone": "danger" if is_loss else "warning",
            }
        )
        recommendations.append(
            {
                "title": f"Optimize Pricing on Low-Margin SKUs ({lm0['category']})",
                "body": (
                    f"{lm0['product_name']} carries an average discount of {lm0['avg_discount'] * 100:.1f}% "
                    f"resulting in {lm0['margin_pct']:.1f}% margin. Cap promotional discounting below 10%, "
                    f"renegotiate supplier cost, or bundle it with higher-margin items."
                ),
                "metric": "Margin recovery opportunity",
                "tone": "warning",
            }
        )

    if not low_rev.empty:
        lr0 = low_rev.iloc[0]
        highlights.append(
            {
                "title": f"Lowest Revenue Product: {lr0['product_name']}",
                "body": (
                    f"Recorded only {format_currency(lr0['sales'], currency)} in sales across "
                    f"{int(lr0['units']):,} units ({int(lr0['orders']):,} orders). "
                    f"Review demand fit, merchandising placement, or discontinuation."
                ),
                "metric": f"{int(lr0['units']):,} units sold",
                "tone": "warning",
            }
        )

    # 6. High-margin category expansion recommendation
    if not cat_sum.empty:
        best_margin_cat = cat_sum.loc[cat_sum["margin_pct"].idxmax()]
        top_rev_cat = cat_sum.iloc[0]
        if best_margin_cat["category"] != top_rev_cat["category"]:
            recommendations.append(
                {
                    "title": f"Cross-Sell High-Margin {best_margin_cat['category']}",
                    "body": (
                        f"{best_margin_cat['category']} delivers a standout {best_margin_cat['margin_pct']:.1f}% "
                        f"margin (vs {top_rev_cat['margin_pct']:.1f}% in top-revenue {top_rev_cat['category']}). "
                        f"Bundling {best_margin_cat['category']} add-ons at checkout can materially lift overall profitability."
                    ),
                    "metric": f"{best_margin_cat['margin_pct']:.1f}% category margin",
                    "tone": "positive",
                }
            )

    # 7. Discount vs profit correlation check
    if "discount" in df.columns and df["discount"].nunique() > 1:
        disc_corr = float(df["discount"].corr(df["profit"]))
        if disc_corr < -0.15:
            recommendations.append(
                {
                    "title": "Tighten Discount Governance",
                    "body": (
                        f"Discount rate shows a negative correlation (r = {disc_corr:.2f}) with order profit. "
                        f"Replace blanket discounts with volume-tiered incentives or loyalty perks."
                    ),
                    "metric": f"r = {disc_corr:.2f} vs profit",
                    "tone": "warning",
                }
            )

    # 8. Customer purchasing patterns
    if "order_date" in df.columns and not df.empty:
        dow_sales = df.groupby(df["order_date"].dt.day_name())["sales"].sum().sort_values(ascending=False)
        peak_dow = dow_sales.index[0]
        low_dow = dow_sales.index[-1]
        patterns.append(
            {
                "title": f"Peak Shopping Day: {peak_dow}",
                "body": (
                    f"{peak_dow} drives the highest cumulative revenue "
                    f"({format_currency(dow_sales.iloc[0], currency)}), while {low_dow} is slowest "
                    f"({format_currency(dow_sales.iloc[-1], currency)}). Schedule email/ad drops before {peak_dow}."
                ),
                "metric": f"Top day: {peak_dow}",
                "tone": "info",
            }
        )

    cust_orders = df.groupby("customer_id")["order_id"].nunique()
    repeat_rate = float((cust_orders > 1).mean() * 100.0) if len(cust_orders) > 0 else 0.0
    patterns.append(
        {
            "title": f"Repeat Customer Rate: {repeat_rate:.1f}%",
            "body": (
                f"{int((cust_orders > 1).sum()):,} of {len(cust_orders):,} customers placed multiple orders "
                f"(average {cust_orders.mean():.1f} orders per customer). "
                + (
                    "Strong retention foundation — focus on expanding share of wallet."
                    if repeat_rate >= 55
                    else "Opportunity to grow retention via post-purchase follow-ups and loyalty rewards."
                )
            ),
            "metric": f"{cust_orders.mean():.1f} orders/customer",
            "tone": "positive" if repeat_rate >= 55 else "warning",
        }
    )

    if not seg_sum.empty:
        top_seg = seg_sum.iloc[0]
        patterns.append(
            {
                "title": f"Top Customer Segment: {top_seg['customer_segment']}",
                "body": (
                    f"Drives {top_seg['sales_share_pct']:.1f}% of revenue with an average order value of "
                    f"{format_currency(top_seg['aov'], currency)} and {top_seg['margin_pct']:.1f}% margin."
                ),
                "metric": f"{format_currency(top_seg['aov'], currency)} AOV",
                "tone": "info",
            }
        )

    if not pay_sum.empty:
        top_pay = pay_sum.iloc[0]
        patterns.append(
            {
                "title": f"Preferred Payment Method: {top_pay['payment_method']}",
                "body": (
                    f"Accounts for {top_pay['sales_share_pct']:.1f}% of total transaction value "
                    f"({int(top_pay['orders']):,} orders). Ensure frictionless checkout UX for this channel."
                ),
                "metric": f"{top_pay['sales_share_pct']:.1f}% share",
                "tone": "info",
            }
        )

    return {
        "highlights": highlights,
        "recommendations": recommendations,
        "patterns": patterns,
        "summary_bullets": summary_bullets,
        "kpis": kpis,
    }
