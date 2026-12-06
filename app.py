"""Main Streamlit entry point for Nirnay."""

import html

import streamlit as st

from src.models import (
    NAV_SECTIONS,
    PIPELINE_STEPS,
    CaseSummary,
    completed_pipeline_steps,
    init_case_summary,
)
from views import render_page

WORKSPACE_NAV: tuple[tuple[str, str, str], ...] = (
    ("Home Dashboard", "Overview", "🏠"),
    ("Document Upload", "Document Upload", "☁️"),
    ("Evidence Analysis", "Evidence Analysis", "🔍"),
    ("Conflict Detection", "Conflict Detection", "⚠️"),
    ("Decision Report", "Decision Report", "📄"),
)

MONITORING_NAV: tuple[tuple[str, str, str], ...] = (
    ("Evidence Relationship Graph", "Evidence Graph", "🕸️"),
    ("Audit History", "Audit History", "🕒"),
    ("Outcome Feedback", "Outcome Feedback", "📊"),
)

JUSTICE_SCALE_SVG = """
<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="36" height="36" rx="10" fill="#EDE9FE"/>
  <path d="M18 8V27M12 27H24M10 13H26" stroke="#6D28D9" stroke-width="2" stroke-linecap="round"/>
  <path d="M10 13L7 20H13L10 13Z" stroke="#6D28D9" stroke-width="1.8" stroke-linejoin="round" fill="#DDD6FE"/>
  <path d="M26 13L23 20H29L26 13Z" stroke="#6D28D9" stroke-width="1.8" stroke-linejoin="round" fill="#DDD6FE"/>
  <circle cx="18" cy="10" r="1.5" fill="#6D28D9"/>
</svg>
"""


def inject_saas_styles(theme_mode: str = "light") -> None:
    """Apply clean lavender/white SaaS dashboard styling (with optional dark mode)."""
    is_dark = theme_mode == "dark"
    app_bg = "#0F1021" if is_dark else "#FFFFFF"
    sidebar_bg = "#17162E" if is_dark else "#F7F5FC"
    card_bg = "#1F1D3A" if is_dark else "#FFFFFF"
    text_primary = "#F8FAFC" if is_dark else "#1E1B4B"
    text_muted = "#CBD5E1" if is_dark else "#64748B"
    border_color = "#2E2B52" if is_dark else "#E5E7EB"
    lavender_soft = "#2A2450" if is_dark else "#EDE9FE"
    lavender_hover = "#241F45" if is_dark else "#F3F0FF"
    primary_purple = "#8B5CF6" if is_dark else "#6D28D9"
    primary_hover = "#7C3AED" if is_dark else "#5B21B6"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {app_bg};
            color: {text_primary};
        }}
        header[data-testid="stHeader"] {{
            background-color: {app_bg};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {sidebar_bg};
            border-right: 1px solid {border_color};
        }}
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
            padding-top: 0.75rem;
            padding-bottom: 0.75rem;
        }}
        .block-container {{
            max-width: 1120px;
            padding-top: 3.75rem;
            padding-bottom: 2rem;
        }}
        h1, h2, h3, h4, p, span, label, div {{
            color: {text_primary};
        }}
        .nirnay-muted {{
            color: {text_muted};
        }}
        .nirnay-sidebar-section {{
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: {text_muted};
            margin: 0.28rem 0 0.08rem 0.25rem;
            text-transform: uppercase;
        }}
        section[data-testid="stSidebar"] .stElementContainer:has(button) {{
            margin-bottom: -0.45rem;
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            justify-content: flex-start;
            text-align: left;
            border-radius: 9px;
            border: 1px solid transparent;
            padding: 0.24rem 0.65rem;
            min-height: 2rem;
            font-weight: 500;
            font-size: 0.84rem;
            background-color: transparent;
            color: {text_primary};
            box-shadow: none;
        }}
        section[data-testid="stSidebar"] .stButton > button p {{
            color: {text_primary};
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background-color: {lavender_hover};
            color: {primary_purple};
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background-color: {lavender_soft};
            color: {primary_purple};
            border-left: 3px solid {primary_purple};
            font-weight: 600;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] p {{
            color: {primary_purple};
        }}
        .nirnay-case-card {{
            background-color: {card_bg};
            border: 1px solid {border_color};
            border-radius: 14px;
            padding: 0.75rem 0.85rem;
            margin-top: 0.65rem;
        }}
        .nirnay-status-pill {{
            display: inline-block;
            padding: 0.15rem 0.55rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
        }}
        .nirnay-card {{
            background-color: {card_bg};
            border: 1px solid {border_color};
            border-radius: 14px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
            line-height: 1.6;
        }}
        .nirnay-option-card {{
            background-color: {card_bg};
            border: 1px solid {border_color};
            border-radius: 12px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.5rem;
        }}
        .nirnay-option-selected {{
            background-color: {lavender_soft};
            border: 2px solid {primary_purple};
        }}
        .nirnay-hero-approve {{
            background-color: #F0FDF4;
            border: 1px solid #BBF7D0;
            border-left: 5px solid #16A34A;
            border-radius: 14px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }}
        .nirnay-hero-review {{
            background-color: #FFFBEB;
            border: 1px solid #FDE68A;
            border-left: 5px solid #F59E0B;
            border-radius: 14px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }}
        .nirnay-hero-insufficient {{
            background-color: #FEF2F2;
            border: 1px solid #FECACA;
            border-left: 5px solid #EF4444;
            border-radius: 14px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }}
        .nirnay-step-counter {{
            text-align: right;
            font-size: 0.85rem;
            font-weight: 600;
            color: {text_muted};
        }}
        .stButton > button[kind="primary"] {{
            background-color: {primary_purple};
            border-color: {primary_purple};
            color: #FFFFFF;
            border-radius: 10px;
            font-weight: 600;
        }}
        .stButton > button[kind="primary"] p {{
            color: #FFFFFF;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: {primary_hover};
            border-color: {primary_hover};
        }}
        .stButton > button[kind="secondary"], .stDownloadButton > button {{
            background-color: {card_bg};
            color: {text_primary};
            border: 1px solid {border_color};
        }}
        .stButton > button[kind="secondary"] p, .stDownloadButton > button p {{
            color: {text_primary};
        }}
        .stButton > button, .stDownloadButton > button {{
            border-radius: 10px;
        }}
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {card_bg};
            border: 1px solid {border_color};
            border-radius: 14px;
        }}
        .nirnay-avatar {{
            width: 34px;
            height: 34px;
            border-radius: 999px;
            background-color: {primary_purple};
            color: #FFFFFF;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.88rem;
        }}
        @media (max-width: 640px) {{
            [data-testid="stPlotlyChart"] {{
                overflow-x: auto;
            }}
            [data-testid="stPlotlyChart"] > div {{
                min-width: 560px;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> CaseSummary:
    """Initialize active case summary and workflow state in session_state."""
    if "nav_section" not in st.session_state:
        st.session_state["nav_section"] = NAV_SECTIONS[0]
    if "theme_mode" not in st.session_state:
        st.session_state["theme_mode"] = "light"
    if "case_summary" not in st.session_state:
        st.session_state["case_summary"] = init_case_summary()
    if "documents" not in st.session_state:
        st.session_state["documents"] = []
    if "evidence_items" not in st.session_state:
        st.session_state["evidence_items"] = []
    if "extraction_mode" not in st.session_state:
        st.session_state["extraction_mode"] = ""
    if "analysis_result" not in st.session_state:
        st.session_state["analysis_result"] = None
    if "decision_result" not in st.session_state:
        st.session_state["decision_result"] = None
    if "last_audit_id" not in st.session_state:
        st.session_state["last_audit_id"] = None
    if "selected_sample_key" not in st.session_state:
        st.session_state["selected_sample_key"] = None
    return st.session_state["case_summary"]


def _set_nav_section(page_key: str) -> None:
    """Update active navigation section from sidebar button clicks."""
    if page_key in NAV_SECTIONS:
        st.session_state["nav_section"] = page_key


def _toggle_theme() -> None:
    """Switch between light and dark SaaS themes."""
    current = st.session_state.get("theme_mode", "light")
    st.session_state["theme_mode"] = "dark" if current == "light" else "light"


def render_top_header() -> None:
    """Render minimal top-right header with theme toggle and user avatar."""
    spacer, theme_col, avatar_col = st.columns([9.5, 1.4, 0.7], vertical_alignment="center")
    with spacer:
        st.empty()
    is_dark = st.session_state.get("theme_mode", "light") == "dark"
    theme_col.button(
        "Light" if is_dark else "Dark",
        key="top_theme_toggle",
        help="Toggle light/dark theme",
        on_click=_toggle_theme,
        width="stretch",
    )
    avatar_col.markdown(
        '<div style="display:flex; justify-content:flex-end;">'
        '<div class="nirnay-avatar" title="Nirnay Auditor">S</div></div>',
        unsafe_allow_html=True,
    )


def render_sidebar(case_summary: CaseSummary) -> str:
    """Render branded left sidebar with WORKSPACE/MONITORING nav and Case Overview card."""
    current_page = st.session_state.get("nav_section", NAV_SECTIONS[0])

    with st.sidebar:
        brand_html = (
            f'<div style="display:flex; align-items:center; gap:0.6rem; padding:0.1rem 0 0.45rem 0;">'
            f"{JUSTICE_SCALE_SVG}"
            f"<div>"
            f'<div style="font-size:1.1rem; font-weight:700; line-height:1.2;">Nirnay</div>'
            f'<div class="nirnay-muted" style="font-size:0.74rem; line-height:1.2;">'
            f"Evidence Intelligence Platform</div>"
            f"</div></div>"
        )
        st.markdown(brand_html, unsafe_allow_html=True)

        st.markdown('<div class="nirnay-sidebar-section">WORKSPACE</div>', unsafe_allow_html=True)
        for page_key, label, icon in WORKSPACE_NAV:
            st.button(
                f"{icon}  {label}",
                key=f"nav_btn_{page_key}",
                type="primary" if current_page == page_key else "secondary",
                on_click=_set_nav_section,
                args=(page_key,),
                width="stretch",
            )

        st.markdown('<div class="nirnay-sidebar-section">MONITORING</div>', unsafe_allow_html=True)
        for page_key, label, icon in MONITORING_NAV:
            st.button(
                f"{icon}  {label}",
                key=f"nav_btn_{page_key}",
                type="primary" if current_page == page_key else "secondary",
                on_click=_set_nav_section,
                args=(page_key,),
                width="stretch",
            )

        completed_count = completed_pipeline_steps(case_summary)
        total_stages = len(PIPELINE_STEPS)
        pct = int((completed_count / total_stages) * 100) if total_stages else 0

        if case_summary.decision_status == "APPROVE":
            pill_bg, pill_fg = "#ECFDF5", "#059669"
        elif case_summary.decision_status == "NEEDS REVIEW":
            pill_bg, pill_fg = "#FFFBEB", "#D97706"
        elif case_summary.decision_status == "INSUFFICIENT EVIDENCE":
            pill_bg, pill_fg = "#FEF2F2", "#DC2626"
        else:
            pill_bg, pill_fg = "#FEF3C7", "#D97706"

        case_card_html = (
            '<div class="nirnay-case-card">'
            '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.35rem;">'
            '<span style="font-weight:700; font-size:0.86rem; color:#6D28D9;">Case Overview</span>'
            f'<span class="nirnay-status-pill" style="background:{pill_bg}; color:{pill_fg};">'
            f"● {html.escape(case_summary.decision_status)}</span></div>"
            '<div style="font-size:0.78rem; line-height:1.4;">'
            f"<strong>Scenario:</strong> {html.escape(case_summary.scenario_name)}<br>"
            f"<strong>Case ID:</strong> <code>{html.escape(case_summary.case_id)}</code></div>"
            '<div style="display:flex; justify-content:space-between; font-size:0.74rem; margin-top:0.45rem;">'
            '<span class="nirnay-muted">Pipeline Progress</span>'
            f"<strong>{completed_count} / {total_stages} stages</strong></div>"
            '<div style="background:#E5E7EB; border-radius:999px; height:6px; margin:0.3rem 0 0.5rem 0; overflow:hidden;">'
            f'<div style="background:#6D28D9; width:{pct}%; height:100%; border-radius:999px;"></div></div>'
            '<div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:0.35rem; text-align:center; border-top:1px solid #E5E7EB; padding-top:0.45rem;">'
            f'<div><div class="nirnay-muted" style="font-size:0.68rem;">Docs</div><div style="font-weight:700; font-size:0.86rem;">{case_summary.documents_count}</div></div>'
            f'<div><div class="nirnay-muted" style="font-size:0.68rem;">Evidence</div><div style="font-weight:700; font-size:0.86rem;">{case_summary.evidence_count}</div></div>'
            f'<div><div class="nirnay-muted" style="font-size:0.68rem;">Conflicts</div><div style="font-weight:700; font-size:0.86rem;">{case_summary.conflicts_count}</div></div>'
            "</div></div>"
        )
        st.markdown(case_card_html, unsafe_allow_html=True)

    return st.session_state.get("nav_section", NAV_SECTIONS[0])


def main() -> None:
    """Configure page layout, initialize state, and render the selected Nirnay screen."""
    st.set_page_config(
        page_title="Nirnay",
        page_icon="⚖️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    case_summary = init_session_state()
    inject_saas_styles(st.session_state.get("theme_mode", "light"))
    selected_page = render_sidebar(case_summary)
    render_top_header()
    render_page(selected_page, case_summary)


if __name__ == "__main__":
    main()
