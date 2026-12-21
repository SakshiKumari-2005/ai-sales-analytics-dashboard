"""UI styling, theme-aware CSS injection, and reusable HTML components."""

from __future__ import annotations

import html
import streamlit as st
import plotly.graph_objects as go

from src.config import THEMES


def get_theme(mode: str = "light") -> dict:
    """Return the theme token dictionary for 'light' or 'dark' mode."""
    return THEMES["dark"] if mode == "dark" else THEMES["light"]


def inject_custom_css(mode: str = "light") -> dict:
    """Inject responsive, executive BI CSS matching the active Light/Dark theme."""
    t = get_theme(mode)
    css = f"""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        :root {{
            --bi-bg: {t['bg']};
            --bi-surface: {t['surface']};
            --bi-surface-alt: {t['surface_alt']};
            --bi-primary: {t['primary']};
            --bi-primary-light: {t['primary_light']};
            --bi-accent: {t['accent']};
            --bi-accent-soft: {t['accent_soft']};
            --bi-text: {t['text']};
            --bi-text-muted: {t['text_muted']};
            --bi-border: {t['border']};
            --bi-success: {t['success']};
            --bi-warning: {t['warning']};
            --bi-danger: {t['danger']};
        }}

        html, body, [class*="css"], .stApp {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
        }}

        /* Main container padding */
        .main .block-container {{
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1480px;
        }}

        /* Hide default Streamlit footer and adjust header */
        footer {{ visibility: hidden; }}
        header[data-testid="stHeader"] {{
            background-color: transparent !important;
        }}

        /* Sidebar executive navy styling */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {t['sidebar_bg']} 0%, {t['sidebar_surface']} 100%) !important;
            border-right: 1px solid {t['sidebar_border']} !important;
        }}
        section[data-testid="stSidebar"] > div {{
            padding-top: 1.1rem;
        }}
        section[data-testid="stSidebar"] * {{
            color: {t['sidebar_text']} !important;
        }}
        section[data-testid="stSidebar"] .stCaption,
        section[data-testid="stSidebar"] label p {{
            color: {t['sidebar_muted']} !important;
            font-size: 0.78rem !important;
            font-weight: 500 !important;
            letter-spacing: 0.02em;
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: {t['sidebar_border']} !important;
            margin: 0.85rem 0 !important;
        }}

        /* Sidebar nav radio buttons styled as sleek pill menu */
        section[data-testid="stSidebar"] div[role="radiogroup"] {{
            gap: 0.25rem;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label {{
            background: transparent;
            border: 1px solid transparent;
            border-radius: 10px;
            padding: 0.52rem 0.75rem !important;
            margin: 0 !important;
            transition: all 0.18s ease;
            cursor: pointer;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {{
            background: rgba(77, 163, 255, 0.14);
            border-color: rgba(77, 163, 255, 0.25);
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {{
            background: linear-gradient(90deg, rgba(43, 125, 233, 0.34) 0%, rgba(77, 163, 255, 0.16) 100%) !important;
            border-color: rgba(77, 163, 255, 0.55) !important;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {{
            display: none !important;
        }}
        section[data-testid="stSidebar"] div[role="radiogroup"] > label p {{
            font-size: 0.89rem !important;
            font-weight: 600 !important;
            color: {t['sidebar_text']} !important;
        }}

        /* Sidebar input overrides for readability */
        section[data-testid="stSidebar"] [data-baseweb="select"] > div,
        section[data-testid="stSidebar"] [data-baseweb="input"] > div {{
            background-color: rgba(255, 255, 255, 0.08) !important;
            border-color: {t['sidebar_border']} !important;
            border-radius: 8px !important;
        }}
        section[data-testid="stSidebar"] [data-baseweb="tag"] {{
            background-color: rgba(43, 125, 233, 0.45) !important;
            color: #FFFFFF !important;
        }}
        section[data-testid="stSidebar"] .stDateInput input {{
            color: {t['sidebar_text']} !important;
        }}

        /* Brand block in sidebar */
        .bi-brand {{
            display: flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.4rem 0.25rem 0.75rem 0.25rem;
        }}
        .bi-brand-icon {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #2B7DE9 0%, #56B4E9 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.15rem;
            font-weight: 800;
            color: #FFFFFF !important;
            box-shadow: 0 4px 14px rgba(43, 125, 233, 0.4);
            flex-shrink: 0;
        }}
        .bi-brand-title {{
            font-size: 1.05rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            color: #FFFFFF !important;
        }}
        .bi-brand-sub {{
            font-size: 0.68rem;
            font-weight: 500;
            color: #9FB3C8 !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }}
        .bi-sidebar-section {{
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #7FA2C9 !important;
            margin: 0.4rem 0 0.35rem 0.2rem;
        }}

        /* Top page hero banner */
        .bi-hero {{
            background: linear-gradient(135deg, #0B1F3A 0%, #123B6D 60%, #1E64B7 100%);
            border-radius: 16px;
            padding: 1.25rem 1.6rem;
            margin-bottom: 1.2rem;
            color: #FFFFFF;
            box-shadow: 0 8px 24px rgba(11, 31, 58, 0.16);
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.8rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
        }}
        .bi-hero h1 {{
            font-size: 1.48rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            margin: 0;
            color: #FFFFFF !important;
            line-height: 1.2;
        }}
        .bi-hero p {{
            margin: 0.28rem 0 0 0;
            font-size: 0.88rem;
            color: #D1E3F8 !important;
        }}
        .bi-hero-badge {{
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.24);
            color: #FFFFFF !important;
            padding: 0.36rem 0.8rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            backdrop-filter: blur(6px);
        }}

        /* KPI card grid */
        .bi-kpi-card {{
            background: {t['surface']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 1rem 1.15rem;
            box-shadow: 0 2px 10px rgba(11, 31, 58, 0.05);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
            position: relative;
            overflow: hidden;
            height: 100%;
            min-height: 118px;
        }}
        .bi-kpi-card::before {{
            content: "";
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, {t['primary']} 0%, {t['accent']} 100%);
        }}
        .bi-kpi-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 8px 22px rgba(11, 31, 58, 0.10);
            border-color: {t['accent']};
        }}
        .bi-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.45rem;
        }}
        .bi-kpi-label {{
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {t['text_muted']};
        }}
        .bi-kpi-icon {{
            width: 30px;
            height: 30px;
            border-radius: 8px;
            background: {t['accent_soft']};
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.95rem;
        }}
        .bi-kpi-value {{
            font-size: 1.55rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            color: {t['text']};
            line-height: 1.15;
            margin-bottom: 0.35rem;
        }}
        .bi-kpi-meta {{
            font-size: 0.77rem;
            color: {t['text_muted']};
            display: flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
        }}
        .bi-delta-pos {{
            color: {t['success']};
            font-weight: 700;
        }}
        .bi-delta-neg {{
            color: {t['danger']};
            font-weight: 700;
        }}
        .bi-delta-neutral {{
            color: {t['text_muted']};
            font-weight: 600;
        }}

        /* Section headers */
        .bi-section-title {{
            font-size: 1.05rem;
            font-weight: 700;
            color: {t['text']};
            letter-spacing: -0.01em;
            margin: 1.15rem 0 0.55rem 0;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }}
        .bi-section-sub {{
            font-size: 0.82rem;
            color: {t['text_muted']};
            margin: -0.35rem 0 0.7rem 0;
        }}

        /* Surface card container */
        .bi-card {{
            background: {t['surface']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 1.05rem 1.2rem;
            box-shadow: 0 2px 8px rgba(11, 31, 58, 0.04);
            margin-bottom: 0.85rem;
        }}

        /* Insight cards */
        .bi-insight-card {{
            background: {t['surface']};
            border: 1px solid {t['border']};
            border-left: 4px solid {t['primary_light']};
            border-radius: 12px;
            padding: 0.95rem 1.1rem;
            margin-bottom: 0.75rem;
            box-shadow: 0 2px 8px rgba(11, 31, 58, 0.04);
        }}
        .bi-insight-card.positive {{ border-left-color: {t['success']}; }}
        .bi-insight-card.warning {{ border-left-color: {t['warning']}; }}
        .bi-insight-card.danger {{ border-left-color: {t['danger']}; }}
        .bi-insight-title {{
            font-size: 0.92rem;
            font-weight: 700;
            color: {t['text']};
            margin-bottom: 0.25rem;
        }}
        .bi-insight-body {{
            font-size: 0.84rem;
            color: {t['text_muted']};
            line-height: 1.48;
        }}
        .bi-insight-metric {{
            display: inline-block;
            background: {t['accent_soft']};
            color: {t['primary']};
            padding: 0.14rem 0.55rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 700;
            margin-top: 0.45rem;
        }}

        /* Tabs styling */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.35rem;
            border-bottom: 1px solid {t['border']};
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 8px 8px 0 0;
            padding: 0.5rem 1rem;
            font-weight: 600;
            font-size: 0.86rem;
            color: {t['text_muted']};
        }}
        .stTabs [aria-selected="true"] {{
            color: {t['primary']} !important;
            border-bottom-color: {t['primary']} !important;
        }}

        /* Buttons */
        .stButton > button, .stDownloadButton > button {{
            border-radius: 9px !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            border: 1px solid {t['border']} !important;
            transition: all 0.16s ease !important;
        }}
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
            background: linear-gradient(135deg, #0F3D75 0%, #2B7DE9 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            border-color: {t['accent']} !important;
            transform: translateY(-1px);
        }}

        /* Dataframes */
        [data-testid="stDataFrame"] {{
            border: 1px solid {t['border']};
            border-radius: 12px;
            overflow: hidden;
        }}

        /* Metric / expander polish */
        [data-testid="stExpander"] {{
            background: {t['surface']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 12px !important;
        }}

        /* Responsive tweaks */
        @media (max-width: 900px) {{
            .main .block-container {{
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }}
            .bi-kpi-value {{
                font-size: 1.28rem;
            }}
            .bi-hero h1 {{
                font-size: 1.2rem;
            }}
        }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
    return t


def render_page_hero(title: str, subtitle: str, badge_text: str = "") -> None:
    """Render the executive navy gradient page banner."""
    badge_html = (
        f'<span class="bi-hero-badge">{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="bi-hero">
            <div>
                <h1>{html.escape(title)}</h1>
                <p>{html.escape(subtitle)}</p>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    icon: str,
    subtext: str = "",
    delta_text: str = "",
    delta_positive: bool | None = None,
) -> None:
    """Render a styled KPI metric card."""
    delta_html = ""
    if delta_text:
        cls = (
            "bi-delta-pos"
            if delta_positive is True
            else ("bi-delta-neg" if delta_positive is False else "bi-delta-neutral")
        )
        arrow = "▲ " if delta_positive is True else ("▼ " if delta_positive is False else "")
        delta_html = f'<span class="{cls}">{arrow}{html.escape(delta_text)}</span>'

    sub_html = f"<span>{html.escape(subtext)}</span>" if subtext else ""
    st.markdown(
        f"""
        <div class="bi-kpi-card">
            <div class="bi-kpi-top">
                <span class="bi-kpi-label">{html.escape(label)}</span>
                <span class="bi-kpi-icon">{icon}</span>
            </div>
            <div class="bi-kpi-value">{html.escape(value)}</div>
            <div class="bi-kpi-meta">{delta_html}{sub_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render a clean section title and optional subtitle."""
    st.markdown(f'<div class="bi-section-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="bi-section-sub">{html.escape(subtitle)}</div>', unsafe_allow_html=True)


def render_insight_card(
    title: str,
    body: str,
    metric: str = "",
    tone: str = "info",
) -> None:
    """Render a color-accented insight or recommendation card."""
    tone_cls = tone if tone in ("positive", "warning", "danger", "info") else "info"
    metric_html = f'<div class="bi-insight-metric">{html.escape(metric)}</div>' if metric else ""
    st.markdown(
        f"""
        <div class="bi-insight-card {tone_cls}">
            <div class="bi-insight-title">{html.escape(title)}</div>
            <div class="bi-insight-body">{html.escape(body)}</div>
            {metric_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure, mode: str = "light", height: int = 380, title: str = "") -> go.Figure:
    """Apply consistent navy/blue BI styling to any Plotly figure."""
    t = get_theme(mode)
    fig.update_layout(
        template=t["plotly_template"],
        height=height,
        title=dict(
            text=title,
            font=dict(size=14, color=t["text"], family="Inter, sans-serif"),
            x=0.01,
            y=0.96,
        ) if title else None,
        paper_bgcolor=t["surface"],
        plot_bgcolor=t["surface"],
        font=dict(family="Inter, sans-serif", color=t["text"], size=12),
        margin=dict(l=16, r=16, t=48 if title else 22, b=16),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color=t["text_muted"]),
        ),
        hoverlabel=dict(
            bgcolor=t["navy"],
            font_size=12,
            font_family="Inter, sans-serif",
            font_color="#FFFFFF",
            bordercolor=t["accent"],
        ),
        xaxis=dict(
            gridcolor=t["grid"],
            zerolinecolor=t["border"],
            linecolor=t["border"],
            tickfont=dict(color=t["text_muted"], size=11),
            title_font=dict(color=t["text_muted"], size=11),
        ),
        yaxis=dict(
            gridcolor=t["grid"],
            zerolinecolor=t["border"],
            linecolor=t["border"],
            tickfont=dict(color=t["text_muted"], size=11),
            title_font=dict(color=t["text_muted"], size=11),
        ),
    )
    return fig
