import html

import streamlit as st

from adaption_brain import get_adaption_status
from i18n import t, update_language


_CANOPY_ART = """
<svg class="canopy-art" viewBox="0 0 1440 360" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
<defs>
<linearGradient id="canopyFade" x1="0" x2="1">
<stop offset="0" stop-color="#07110E" stop-opacity=".08"/>
<stop offset="1" stop-color="#07110E" stop-opacity=".72"/>
</linearGradient>
</defs>
<g fill="none" stroke="#B7E4C7" stroke-opacity=".3" stroke-width="2">
<path d="M720 210h70l14-22 14 42 18-70 18 92 17-50 15 8h140"/>
<path d="M880 145v-28m20 28v-42m20 42v-20m20 20v-52m20 52v-34m20 34v-18m20 18v-62m20 62v-27m20 27v-46m20 46v-17m20 17v-38m20 38v-25"/>
</g>
<path fill="#0D241A" fill-opacity=".82" d="M0 276 70 244l64 37 62-62 69 46 78-86 82 89 57-42 76 51 69-70 65 69 75-54 66 59 72-87 72 79 73-46 69 52 63-68 82 57 78-74 78 65v106H0Z"/>
<path fill="#07120F" fill-opacity=".82" d="M0 316 87 283l75 37 86-45 78 43 71-35 77 39 90-49 84 46 70-37 69 38 91-54 75 50 90-44 67 38 90-47 89 41 91-54 80 43v66H0Z"/>
<path fill="url(#canopyFade)" d="M0 0h1440v360H0z"/>
</svg>
"""


def render_sidebar_header():
    is_live, _ = get_adaption_status()
    status = t("status_live") if is_live else t("status_local")
    status_color = "#166534" if is_live else "#64748B"

    with st.container(key="canopy-sidebar-header", width="stretch"):
        brand_column, language_column = st.columns(
            [2.3, 1],
            gap="small",
            vertical_alignment="center",
            width="stretch",
        )
        with brand_column:
            st.markdown(
                f"""<div class="canopy-sidebar-brand">
<svg viewBox="0 0 40 40" role="img" aria-label="CanopyAI logo">
<path d="M20 3C10 7 5 15 8 25c2 7 8 11 14 11 1-8-1-15-7-20" fill="none" stroke="#86EFAC" stroke-width="2.4" stroke-linecap="round"/>
<path d="M12 27c5-6 11-10 19-13M18 24l-1-7m6 3 1-7" fill="none" stroke="#86EFAC" stroke-width="2" stroke-linecap="round"/>
<path d="M21 29h4l2-5 2 9 2-13 2 9h4" fill="none" stroke="#D1FAE5" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<span class="canopy-wordmark">CanopyAI</span>
<span class="canopy-live"><i style="background:{status_color}"></i>{html.escape(status)}</span>
</div>""",
                unsafe_allow_html=True,
            )
        with language_column:
            if st.session_state.get(
                "_canopy_language_selector"
            ) != st.session_state.get("lang", "EN"):
                st.session_state["_canopy_language_selector"] = st.session_state.get(
                    "lang",
                    "EN",
                )
            st.selectbox(
                t("language_label"),
                ["EN", "TA", "HI"],
                key="_canopy_language_selector",
                on_change=update_language,
                label_visibility="collapsed",
                width="stretch",
            )


def render_sidebar_navigation(page_groups):
    with st.container(key="canopy-sidebar-navigation"):
        for section, pages in page_groups.items():
            st.markdown(
                f'<div class="canopy-sidebar-section-label">{html.escape(section)}</div>',
                unsafe_allow_html=True,
            )
            for page in pages:
                st.page_link(
                    page,
                    label=page.title,
                    width="stretch",
                )


def render_sidebar_account(user, sign_out):
    with st.container(key="canopy-account-footer"):
        full_name = str(user.get("full_name") or "Researcher")
        st.markdown(
            f'<div class="canopy-account-name">{html.escape(full_name)}</div>',
            unsafe_allow_html=True,
        )
        account_context = " · ".join(
            str(value)
            for value in (user.get("role", ""), user.get("organization", ""))
            if value
        )
        if account_context:
            st.markdown(
                f'<div class="canopy-account-context">{html.escape(account_context)}</div>',
                unsafe_allow_html=True,
            )
        if st.button(
            "Sign Out",
            key="auth_sign_out_button",
            width="stretch",
        ):
            sign_out()


def render_page_banner(title, subtitle):
    st.markdown(
        f"""<section class="canopy-page-banner">
<div class="canopy-banner-mark"></div>
<div>
<div class="canopy-banner-eyebrow">CANOPYAI FIELD INTELLIGENCE</div>
<h1>{html.escape(title)}</h1>
<p>{html.escape(subtitle)}</p>
</div>
</section>""",
        unsafe_allow_html=True,
    )


def render_overview_hero():
    hero_markup = f"""<section class="canopy-hero">
<div class="canopy-hero-copy">
<div class="canopy-hero-eyebrow">CANOPYAI  /  FIELD INTELLIGENCE</div>
<h1>{html.escape(t("hero_title"))}</h1>
<p>{html.escape(t("hero_subtitle"))}</p>
</div>
</section>"""
    hero_markup = hero_markup.replace(
        '<div class="canopy-hero-copy">',
        f'{_CANOPY_ART.rstrip()}\n<div class="canopy-hero-copy">',
        1,
    )
    st.markdown(
        hero_markup,
        unsafe_allow_html=True,
    )
