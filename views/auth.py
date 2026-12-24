import logging
import sqlite3
from textwrap import dedent

import streamlit as st

from auth_store import (
    ROLE_OPTIONS,
    authenticate_user,
    initialize_auth_store,
    register_user,
)


logger = logging.getLogger(__name__)
_DEMO_EMAIL = "researcher@canopyai.org"
_DEMO_PASSWORD = "canopy2026"


@st.cache_data(max_entries=1, show_spinner=False)
def _auth_style_markup():
    return dedent("""
        <style>
        .stApp {
            font-size: clamp(.92rem, calc(.88rem + .2vw), 1rem);
            max-width: 100%;
            overflow-x: hidden;
        }
        .block-container {
            box-sizing: border-box;
            max-width: 100% !important;
            overflow-x: hidden;
            padding: 0 !important;
            width: 100% !important;
        }
        .st-key-auth-layout {
            box-sizing: border-box;
            margin: 0 auto;
            max-width: 1200px;
            padding-block: clamp(1rem, 3vw, 2.5rem);
            width: 100%;
        }
        .st-key-auth-layout [data-testid="stHorizontalBlock"] {
            align-items: stretch !important;
            box-sizing: border-box;
            margin: 0 auto;
            max-width: 1200px;
            padding-inline: clamp(1.25rem, 4vw, 3rem);
            width: 100%;
        }
        .st-key-auth-layout [data-testid="stColumn"] {
            align-self: stretch;
            display: flex;
            flex-direction: column;
        }
        .st-key-auth-layout [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {
            flex: 1 1 auto;
        }
        .st-key-auth-visual-panel {
            background-color: #14251D;
            background-image:
                linear-gradient(180deg, rgba(9, 23, 17, .35), rgba(9, 23, 17, .88)),
                url("https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=1500&q=85");
            background-position: center;
            background-size: cover;
            border-radius: 16px;
            box-sizing: border-box;
            color: #FFFFFF;
            display: flex;
            flex-direction: column;
            height: 100%;
            justify-content: center;
            min-height: 540px;
            padding: clamp(1.5rem, 4vw, 3.5rem);
            position: relative;
        }
        .auth-visual-brand {
            align-items: center;
            color: #FFFFFF;
            display: flex;
            gap: .7rem;
        }
        .auth-visual-brand svg { height: 38px; width: 38px; }
        .auth-visual-brand strong {
            color: #FFFFFF;
            font-size: 1.25rem;
            font-weight: 750;
        }
        .auth-visual-copy { margin-top: 2rem; max-width: 560px; }
        .auth-visual-eyebrow {
            color: #A7D8B7;
            font-size: .7rem;
            font-weight: 750;
            letter-spacing: .15em;
            text-transform: uppercase;
        }
        .auth-visual-copy h1 {
            color: #FFFFFF;
            font-size: clamp(2rem, 4vw, 3.5rem);
            letter-spacing: -.045em;
            line-height: 1.08;
            margin: .9rem 0;
        }
        .auth-visual-copy blockquote {
            border-left: 2px solid #86EFAC;
            color: #E2E8F0;
            font-size: 1rem;
            line-height: 1.7;
            margin: 1.5rem 0 0;
            padding-left: 1rem;
        }
        .st-key-auth-visual-panel .stButton > button {
            background: rgba(15, 23, 42, .24);
            border-color: rgba(255, 255, 255, .55);
            border-radius: 999px;
            color: #FFFFFF;
            margin-top: 2rem;
        }
        .st-key-auth-form-panel {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            box-shadow: 0 12px 32px rgba(15, 23, 42, .08);
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            height: 100%;
            justify-content: center;
            margin-inline: auto;
            max-width: 560px;
            min-height: 540px;
            padding: clamp(1.25rem, 3vw, 2.5rem);
            width: 100%;
        }
        .auth-form-heading h2 {
            color: #0F172A;
            font-size: clamp(1.45rem, 2.6vw, 1.7rem);
            letter-spacing: -.035em;
            margin: 0;
        }
        .auth-form-heading p {
            color: #64748B;
            line-height: 1.55;
            margin: .45rem 0 1.25rem;
        }
        .st-key-auth-form-panel [data-testid="stForm"] {
            border: 0;
            padding: 0;
        }
        .st-key-auth-form-panel .stButton > button {
            border-radius: 8px;
        }
        .st-key-auth-form-panel [data-testid="stTabs"] button {
            font-weight: 650;
        }
        @media (max-width: 900px) {
            .st-key-auth-layout [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap;
                gap: 1rem;
            }
            .st-key-auth-layout [data-testid="stColumn"] {
                flex: 1 1 100% !important;
                min-width: 0 !important;
            }
            .auth-visual-copy { margin-top: 3rem; }
            .st-key-auth-form-panel { max-width: none; }
        }
        </style>
        """)


def _style_auth_page():
    st.markdown(_auth_style_markup(), unsafe_allow_html=True)


def _back_to_landing():
    st.session_state["auth_view"] = "landing"
    st.rerun()


def _start_session(user):
    st.session_state["user"] = user
    st.session_state["authenticated"] = True
    st.session_state["auth_view"] = "landing"
    st.rerun()


def _sign_in(email, password):
    try:
        user = authenticate_user(email, password)
    except (OSError, sqlite3.Error):
        logger.exception("Authentication store is unavailable")
        st.error("Sign-in is temporarily unavailable. Please try again.")
        return
    if user is None:
        st.error("Email or password is incorrect.")
        return
    _start_session(user)


def _register(full_name, organization, role, email, password, confirmation):
    if password != confirmation:
        st.error("Passwords do not match.")
        return
    try:
        user = register_user(full_name, organization, email, password, role)
    except ValueError as error:
        st.error(str(error))
        return
    except (OSError, sqlite3.Error):
        logger.exception("Could not create a local CanopyAI account")
        st.error("Account creation is temporarily unavailable. Please try again.")
        return
    _start_session(user)


def _remember_auth_tab():
    selected_tab = st.session_state.get("canopy_auth_tabs", "Sign In")
    st.session_state["auth_tab"] = (
        "signup" if selected_tab == "Create Account" else "login"
    )


def _render_sign_in():
    with st.form("canopy_sign_in_form"):
        email = st.text_input("Email", autocomplete="email")
        password = st.text_input(
            "Password",
            type="password",
            autocomplete="current-password",
        )
        submitted = st.form_submit_button(
            "Sign In",
            type="primary",
            width="stretch",
        )
    if submitted:
        _sign_in(email, password)

    if st.button(
        "Continue with Demo Researcher Account",
        key="demo_researcher_sign_in",
        width="stretch",
    ):
        _sign_in(_DEMO_EMAIL, _DEMO_PASSWORD)


def _render_registration():
    with st.form("canopy_registration_form"):
        full_name = st.text_input("Full Name", max_chars=120)
        organization = st.text_input(
            "Organization / Forest Reserve",
            max_chars=160,
        )
        role = st.selectbox("Role", ROLE_OPTIONS)
        email = st.text_input("Email", autocomplete="email")
        password = st.text_input(
            "Password",
            type="password",
            autocomplete="new-password",
            help="Use at least 8 characters.",
        )
        confirmation = st.text_input(
            "Confirm Password",
            type="password",
            autocomplete="new-password",
        )
        submitted = st.form_submit_button(
            "Create Account & Launch Dashboard",
            type="primary",
            width="stretch",
        )
    if submitted:
        _register(full_name, organization, role, email, password, confirmation)


def render():
    try:
        initialize_auth_store()
    except (OSError, sqlite3.Error):
        logger.exception("Could not initialize the CanopyAI account store")
        st.error("The local account store is unavailable. Please try again later.")
        return

    _style_auth_page()
    with st.container(key="auth-layout"):
        visual, form = st.columns([1.05, .95], gap="large")
        with visual:
            with st.container(key="auth-visual-panel"):
                st.markdown(
                    """<div class="auth-visual-brand">
<svg viewBox="0 0 40 40" role="img" aria-label="CanopyAI logo">
<path d="M20 3C10 7 5 15 8 25c2 7 8 11 14 11 1-8-1-15-7-20" fill="none" stroke="#86EFAC" stroke-width="2.4" stroke-linecap="round"/>
<path d="M12 27c5-6 11-10 19-13M18 24l-1-7m6 3 1-7" fill="none" stroke="#86EFAC" stroke-width="2" stroke-linecap="round"/>
<path d="M21 29h4l2-5 2 9 2-13 2 9h4" fill="none" stroke="#D1FAE5" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<strong>CanopyAI</strong>
</div>
<div class="auth-visual-copy">
<div class="auth-visual-eyebrow">FIELD INTELLIGENCE FOR A LIVING PLANET</div>
<h1>Listen closely. Let evidence lead.</h1>
<blockquote>“The most useful discovery is the one that helps protect a place, a species, or a future we can still change.”</blockquote>
</div>""",
                    unsafe_allow_html=True,
                )
                if st.button(
                    "← Back to Home",
                    key="auth_back_to_home",
                    width="content",
                ):
                    _back_to_landing()

        with form:
            with st.container(key="auth-form-panel"):
                st.markdown(
                    """<div class="auth-form-heading">
<h2>Welcome to CanopyAI</h2>
<p>Sign in to your workspace or create an account to begin.</p>
</div>""",
                    unsafe_allow_html=True,
                )
                default_tab = (
                    "Create Account"
                    if st.session_state.get("auth_tab") == "signup"
                    else "Sign In"
                )
                sign_in_tab, register_tab = st.tabs(
                    ["Sign In", "Create Account"],
                    default=default_tab,
                    key="canopy_auth_tabs",
                    on_change=_remember_auth_tab,
                )
                with sign_in_tab:
                    _render_sign_in()
                with register_tab:
                    _render_registration()
