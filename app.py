import logging
from textwrap import dedent

import streamlit as st

from i18n import initialize_language, t


st.set_page_config(page_title="CanopyAI", layout="wide")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@st.cache_data(max_entries=1, show_spinner=False)
def _primary_button_contrast_markup():
    return dedent("""
        <style>
        :is(
            .stButton > button[kind="primary"],
            button[data-testid="baseButton-primary"],
            .stFormSubmitButton > button,
            .btn-primary,
            .lp-btn-primary,
            a.btn-primary,
            a.lp-btn-primary,
            .lp-nav-actions a.lp-nav-cta
        ),
        :is(
            .stButton > button[kind="primary"],
            button[data-testid="baseButton-primary"],
            .stFormSubmitButton > button,
            .btn-primary,
            .lp-btn-primary,
            a.btn-primary,
            a.lp-btn-primary,
            .lp-nav-actions a.lp-nav-cta
        ):is(:hover, :active, :focus, :focus-visible, :disabled, [aria-disabled="true"]) {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        :is(
            .stButton > button[kind="primary"],
            button[data-testid="baseButton-primary"],
            .stFormSubmitButton > button,
            .btn-primary,
            .lp-btn-primary,
            a.btn-primary,
            a.lp-btn-primary,
            .lp-nav-actions a.lp-nav-cta
        ) :is(p, span, div),
        :is(
            .stButton > button[kind="primary"],
            button[data-testid="baseButton-primary"],
            .stFormSubmitButton > button,
            .btn-primary,
            .lp-btn-primary,
            a.btn-primary,
            a.lp-btn-primary,
            .lp-nav-actions a.lp-nav-cta
        ):is(:hover, :active, :focus, :focus-visible, :disabled, [aria-disabled="true"]) :is(p, span, div) {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        :is(
            .stButton > button[kind="primary"],
            button[data-testid="baseButton-primary"],
            .stFormSubmitButton > button,
            .btn-primary,
            .lp-btn-primary,
            a.btn-primary,
            a.lp-btn-primary,
            .lp-nav-actions a.lp-nav-cta
        ):is(:disabled, [aria-disabled="true"]) {
            color: #FFFFFF !important;
            opacity: .65 !important;
        }
        </style>
        """)


def _apply_primary_button_contrast_styles():
    st.markdown(_primary_button_contrast_markup(), unsafe_allow_html=True)


@st.cache_data(max_entries=1, show_spinner=False)
def _enterprise_style_markup():
    return dedent("""
        <style>
        #MainMenu, footer, [data-testid="stDeployButton"] { visibility: hidden; }
        .stApp {
            background: #F8FAFC;
            color: #0F172A;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            font-size: clamp(.92rem, calc(.88rem + .2vw), 1rem);
            max-width: 100%;
            overflow-x: hidden;
        }
        header[data-testid="stHeader"] { background: transparent; }
        .block-container {
            box-sizing: border-box;
            max-width: 100%;
            padding: 1rem 3rem 10rem !important;
            width: 100%;
        }
        [data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #CBD5E1;
        }
        [data-testid="stSidebarContent"] {
            display: flex;
            flex-direction: column;
            min-height: 100vh;
        }
        [data-testid="stSidebarHeader"] {
            box-sizing: border-box;
            height: 2rem !important;
            min-height: 0 !important;
            margin: 0 !important;
            padding: 0.25rem 0.75rem 0 0.75rem !important;
        }
        [data-testid="stSidebarUserContent"],
        [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {
            display: flex;
            flex-direction: column;
            flex: 1 1 auto;
            min-height: calc(100vh - 2.5rem);
        }
        [data-testid="stSidebarUserContent"] {
            margin-top: 0 !important;
            padding-top: 0.25rem !important;
        }
        [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] > div:last-child {
            margin-top: auto !important;
            padding-top: 12px;
            padding-bottom: 8px;
        }
        [data-testid="stSidebar"] * { color: #0F172A; }
        h1, h2, h3, h4, h5, h6 { color: #0F172A; }
        h1 { font-size: clamp(1.7rem, 3vw, 2.5rem); overflow-wrap: anywhere; }
        h2 { font-size: clamp(1.35rem, 2.2vw, 2rem); }
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p { color: #334155; }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 14px 16px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
        }
        [data-testid="stMetricLabel"] { color: #64748B !important; }
        [data-testid="stMetricValue"] { color: #0F172A !important; }
        .kpi-card {
            min-height: 92px;
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 16px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
        }
        .kpi-label {
            color: #64748B;
            font-size: .72rem;
            font-weight: 600;
            letter-spacing: .055em;
            line-height: 1.4;
            text-transform: uppercase;
        }
        .kpi-value {
            color: #0F172A;
            font-size: 1.7rem;
            font-weight: 700;
            line-height: 1.25;
            margin-top: 8px;
        }
        input, textarea, [data-baseweb="select"] > div {
            color: #0F172A !important;
            background: #FFFFFF !important;
            border-color: #CBD5E1 !important;
        }
        [data-testid="stFileUploader"] section {
            background: #FFFFFF;
            border-color: #CBD5E1;
        }
        [data-testid="stFileUploader"] small,
        [data-testid="stFileUploader"] span { color: #334155 !important; }
        [data-testid="stChatMessage"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
        }
        .stButton > button {
            color: #0F172A;
            background: #FFFFFF;
            border-color: #94A3B8;
            border-radius: 999px;
            font-weight: 600;
        }
        .stButton > button[kind="primary"] {
            color: #FFFFFF;
            background: #166534;
            border-color: #166534;
        }
        [data-testid="stDataFrame"],
        [data-testid="stTable"] { border: 1px solid #E2E8F0; }
        .st-key-canopy-sidebar-header {
            box-sizing: border-box;
            border-bottom: 1px solid #E2E8F0;
            margin: 0 0 8px !important;
            max-width: 100%;
            padding: 0 !important;
            padding-top: 0 !important;
            padding-bottom: 10px !important;
            width: 100%;
        }
        .st-key-canopy-sidebar-header [data-testid="stHorizontalBlock"] {
            align-items: center;
            flex-wrap: nowrap !important;
            gap: .25rem;
            width: 100%;
        }
        .st-key-canopy-sidebar-header [data-testid="stColumn"] {
            box-sizing: border-box;
            min-width: 0 !important;
        }
        .canopy-sidebar-brand {
            box-sizing: border-box;
            display: flex;
            align-items: center;
            flex-wrap: nowrap;
            gap: 6px;
            height: 26px !important;
            margin: 0 !important;
            max-height: 26px;
            min-height: 26px !important;
            min-width: 0;
            padding: 0 !important;
            white-space: nowrap;
            width: 100%;
        }
        .canopy-sidebar-brand svg {
            width: 26px;
            height: 26px;
            flex: 0 0 auto;
        }
        .canopy-wordmark {
            color: #0F172A;
            font-size: .95rem;
            font-weight: 750;
            letter-spacing: -.025em;
            line-height: 26px;
            white-space: nowrap;
        }
        .canopy-live {
            align-items: center;
            background: #F0FDF4;
            border: 1px solid #BBF7D0;
            border-radius: 999px;
            color: #166534;
            display: inline-flex;
            flex: 0 0 auto;
            font-size: .62rem;
            font-weight: 650;
            gap: .2rem;
            line-height: 1;
            margin-left: 0;
            padding: .15rem .3rem;
            white-space: nowrap;
        }
        .canopy-live i {
            border-radius: 50%;
            display: inline-block;
            height: 5px;
            width: 5px;
        }
        .st-key-canopy-sidebar-header [data-testid="stMarkdownContainer"],
        .st-key-canopy-sidebar-header [data-testid="stMarkdownContainer"] p {
            margin: 0 !important;
            padding: 0 !important;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] {
            box-sizing: border-box;
            height: 26px !important;
            margin: 0 !important;
            max-height: 26px !important;
            min-height: 26px !important;
            padding: 0 !important;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] {
            box-sizing: border-box;
            height: 26px !important;
            margin: 0 !important;
            max-width: 100%;
            max-height: 26px !important;
            min-height: 26px !important;
            padding: 0 !important;
            width: 100%;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] [role="group"] {
            align-items: center;
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 6px;
            box-sizing: border-box;
            display: flex;
            font-size: .75rem !important;
            height: 26px !important;
            max-height: 26px !important;
            min-height: 26px !important;
            overflow: hidden;
            padding-bottom: 0 !important;
            padding-top: 0 !important;
            transition: background-color .15s ease, border-color .15s ease, box-shadow .15s ease;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="select"] > div > div {
            align-items: center;
            display: flex;
            font-size: .75rem !important;
            height: 26px !important;
            line-height: 24px !important;
            max-height: 26px !important;
            min-height: 26px !important;
            padding: 0 6px !important;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] [role="group"]:hover {
            background: #F8FAFC;
            border-color: #94A3B8;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] [role="group"]:focus-within {
            border-color: #166534;
            box-shadow: 0 0 0 1px #166534;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] [role="combobox"] {
            appearance: none;
            background: transparent !important;
            border: 0 !important;
            box-sizing: border-box;
            color: #0F172A !important;
            flex: 1 1 auto;
            font-size: .75rem !important;
            height: 24px;
            line-height: 24px;
            min-width: 0;
            outline: none;
            padding: 0 6px;
        }
        .st-key-canopy-sidebar-header [data-testid="stSelectbox"] [role="group"] button {
            align-items: center;
            background: transparent;
            border: 0;
            border-radius: 0;
            box-shadow: none;
            color: #64748B;
            display: flex;
            flex: 0 0 24px;
            height: 24px;
            justify-content: center;
            line-height: 24px;
            margin: 0;
            padding: 0;
        }
        .st-key-canopy-account-footer {
            background: #FFFFFF;
            border-top: 1px solid #E2E8F0;
            padding: .8rem 0 .25rem;
            z-index: 2;
        }
        .canopy-account-name {
            color: #0F172A;
            font-size: .9rem;
            font-weight: 700;
            line-height: 1.35;
            overflow-wrap: anywhere;
        }
        .canopy-account-context {
            color: #64748B;
            font-size: .75rem;
            line-height: 1.45;
            margin-top: .2rem;
            overflow-wrap: anywhere;
        }
        .st-key-canopy-account-footer [data-testid="stMarkdownContainer"] p {
            margin: 0;
        }
        .canopy-sidebar-section-label {
            color: #64748B;
            font-size: .72rem;
            font-weight: 650;
            letter-spacing: .06em;
            line-height: 1.25;
            margin: 12px 0 4px;
            text-transform: uppercase;
        }
        .st-key-canopy-sidebar-navigation a {
            align-items: center;
            background: transparent;
            border-radius: 6px;
            color: #334155;
            display: flex;
            font-weight: 550;
            margin: 1px 0;
            min-height: 32px;
            padding: 4px 10px;
            transition: background-color .15s ease, color .15s ease;
        }
        .st-key-canopy-sidebar-navigation a:hover {
            background: #F1F5F9;
            color: #0F172A;
        }
        .st-key-canopy-sidebar-navigation a[aria-current="page"] {
            background: #ECFDF5;
            box-shadow: inset 3px 0 #166534;
            color: #0F172A;
            font-weight: 700;
        }
        .canopy-page-banner {
            align-items: center;
            background: linear-gradient(112deg, #14251D 0%, #1C3028 52%, #283640 100%);
            border: 1px solid #34463F;
            border-radius: 12px;
            box-shadow: 0 5px 18px rgba(15, 23, 42, .11);
            color: #F8FAFC;
            display: flex;
            gap: 1rem;
            margin: 0 0 1.1rem;
            min-height: 110px;
            overflow: hidden;
            padding: 1.1rem 1.4rem;
            position: relative;
        }
        .canopy-page-banner::after {
            background: radial-gradient(ellipse at 85% 25%, rgba(134,239,172,.14), transparent 48%);
            content: "";
            inset: 0;
            pointer-events: none;
            position: absolute;
        }
        .canopy-banner-mark {
            background: linear-gradient(180deg, #86EFAC, #14532D);
            border-radius: 4px;
            height: 54px;
            width: 4px;
        }
        .canopy-banner-eyebrow {
            color: #A7C8B0;
            font-size: .65rem;
            font-weight: 700;
            letter-spacing: .14em;
            margin-bottom: .18rem;
        }
        .canopy-page-banner h1 {
            color: #F8FAFC;
            font-size: 1.55rem;
            line-height: 1.2;
            margin: 0;
        }
        .canopy-page-banner p {
            color: #C7D2DA;
            font-size: .9rem;
            margin: .3rem 0 0;
        }
        .canopy-hero {
            background:
              radial-gradient(ellipse at 75% 0%, rgba(42,105,74,.58), transparent 44%),
              linear-gradient(116deg, #102019 0%, #183328 48%, #24363B 100%);
            border: 1px solid #29483A;
            border-radius: 16px;
            box-shadow: 0 12px 32px rgba(15, 23, 42, .18);
            isolation: isolate;
            margin: .2rem 0 .3rem;
            min-height: 245px;
            overflow: hidden;
            position: relative;
        }
        .canopy-art {
            height: 100%;
            inset: 0;
            opacity: .95;
            position: absolute;
            width: 100%;
            z-index: 0;
        }
        .canopy-hero-copy {
            max-width: 740px;
            padding: 2.25rem 2.5rem 2rem;
            position: relative;
            z-index: 1;
        }
        .canopy-hero-eyebrow {
            color: #A7D8B7;
            font-size: .68rem;
            font-weight: 700;
            letter-spacing: .15em;
            margin-bottom: .7rem;
        }
        .canopy-hero h1 {
            color: #F8FAFC;
            font-size: clamp(2rem, 3.5vw, 3.1rem);
            font-weight: 750;
            letter-spacing: -.035em;
            line-height: 1.05;
            margin: 0;
            max-width: 700px;
        }
        .canopy-hero p {
            color: #D4E0D9;
            font-size: 1.02rem;
            line-height: 1.55;
            margin: .85rem 0 0;
            max-width: 620px;
        }
        @media (max-width: 900px) {
            .block-container {
                padding: 1rem 1rem 10rem !important;
            }
            .st-key-canopy-sidebar-header {
                width: 100%;
                max-width: 100%;
            }
            .st-key-canopy-sidebar-header [data-testid="stHorizontalBlock"] {
                flex-wrap: nowrap !important;
            }
            .st-key-canopy-sidebar-header [data-testid="stColumn"] {
                min-width: 0 !important;
            }
            .canopy-page-banner {
                min-height: 96px;
                padding: 1rem 1.15rem;
            }
            .canopy-page-banner h1 {
                font-size: 1.35rem;
            }
            .canopy-hero {
                min-height: 220px;
            }
            .canopy-hero-copy {
                padding: 1.65rem 1.4rem;
            }
            .canopy-hero h1 {
                font-size: clamp(1.7rem, 5vw, 2.5rem);
                overflow-wrap: anywhere;
            }
            .canopy-hero p {
                font-size: .95rem;
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap;
                gap: .75rem;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                flex: 1 1 calc(50% - .75rem) !important;
                min-width: 0 !important;
            }
            .kpi-card {
                min-height: 82px;
                padding: 12px;
            }
            .kpi-label {
                font-size: .66rem;
                overflow-wrap: anywhere;
            }
            .kpi-value {
                font-size: 1.45rem;
            }
        }
        @media (max-width: 560px) {
            .block-container {
                padding: 1rem .75rem 10rem !important;
            }
            .canopy-hero-copy {
                padding: 1.35rem 1rem;
            }
            .canopy-hero h1 {
                font-size: 1.65rem;
            }
            .canopy-hero p {
                font-size: .88rem;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                flex-basis: 100% !important;
                min-width: 100% !important;
            }
        }
        </style>
        """)


def _apply_enterprise_styles():
    st.markdown(_enterprise_style_markup(), unsafe_allow_html=True)
    _apply_primary_button_contrast_styles()


@st.cache_data(max_entries=1, show_spinner=False)
def _public_style_markup():
    return dedent("""
        <style>
        #MainMenu, footer, [data-testid="stDeployButton"] { display: none !important; }
        header[data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"] { display: none !important; }
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        .stApp {
            background: #F8FAFC;
            color: #0F172A;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            max-width: 100%;
            margin-top: 0 !important;
            overflow-x: hidden;
            padding-top: 0 !important;
        }
        [data-testid="stAppViewContainer"] {
            margin-top: 0 !important;
            padding-top: 0 !important;
        }
        .block-container {
            box-sizing: border-box;
            margin: 0 !important;
            max-width: none !important;
            overflow-x: hidden;
            padding: 0 !important;
            padding-top: 0 !important;
            width: 100% !important;
        }
        .block-container > [data-testid="stVerticalBlock"] {
            gap: 0 !important;
        }
        .stButton > button {
            border-radius: 8px;
            font-weight: 650;
            min-height: 40px;
        }
        </style>
        """)


def _apply_public_styles():
    st.markdown(_public_style_markup(), unsafe_allow_html=True)
    _apply_primary_button_contrast_styles()


def _initialize_app_state():
    initialize_language()
    st.session_state.setdefault("authenticated", False)
    st.session_state.setdefault("auth_view", "landing")
    st.session_state.setdefault("auth_tab", "login")
    st.session_state.setdefault("user", None)
    if st.session_state["auth_view"] not in {"landing", "auth"}:
        st.session_state["auth_view"] = "landing"


def _handle_public_query_params():
    destination = st.query_params.get("go")
    if destination in {"signup", "login"}:
        st.session_state["auth_view"] = "auth"
        st.session_state["auth_tab"] = destination
        st.session_state["canopy_auth_tabs"] = (
            "Create Account" if destination == "signup" else "Sign In"
        )
        st.query_params.clear()
        st.rerun()

    language = st.query_params.get("lang")
    if language in {"EN", "TA", "HI"}:
        st.session_state["lang"] = language
        st.query_params.clear()
        st.rerun()


def _sign_out():
    user_data_prefixes = (
        "canopy_",
        "ghost_",
        "live_",
        "initial_",
        "ingestion_",
        "occupancy_",
    )
    for key in list(st.session_state.keys()):
        if key.startswith(user_data_prefixes) or key == "last_synced_at":
            st.session_state.pop(key, None)
    st.session_state["user"] = None
    st.session_state["authenticated"] = False
    st.session_state["auth_view"] = "landing"
    st.rerun()


def _initialize_dashboard(page_groups):
    from ui_components import (
        render_sidebar_account,
        render_sidebar_header,
        render_sidebar_navigation,
    )
    from views.common import initialize_session

    initialize_session()
    with st.sidebar:
        render_sidebar_header()
        render_sidebar_navigation(page_groups)
        for warning in st.session_state.get("initialization_warnings", []):
            st.warning(warning)
        render_sidebar_account(st.session_state.get("user") or {}, _sign_out)


def main():
    _initialize_app_state()
    if not st.session_state["authenticated"]:
        _handle_public_query_params()
        _apply_public_styles()
        if st.session_state["auth_view"] == "auth":
            from views.auth import render
        else:
            from views.landing import render
        render()
        return

    _apply_enterprise_styles()

    page_groups = {
        t("nav_overview"): [
            st.Page(
                "views/overview.py",
                title=t("page_overview"),
                default=True,
            ),
            st.Page("views/ingestion.py", title=t("page_ingestion")),
        ],
        t("nav_analytics"): [
            st.Page("views/inspector.py", title=t("page_inspector")),
            st.Page("views/clusters.py", title=t("page_clusters")),
            st.Page("views/occupancy.py", title=t("page_occupancy")),
        ],
        t("nav_intelligence"): [
            st.Page("views/assistant.py", title=t("page_assistant")),
        ],
    }
    pg = st.navigation(page_groups, position="hidden")
    _initialize_dashboard(page_groups)
    pg.run()


if __name__ == "__main__":
    main()
