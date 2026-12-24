from textwrap import dedent

import streamlit as st

_FEATURES = (
    (
        "Acoustic Signal Triage",
        "Separate known species, novel biological candidates, ambiguous signals, and environmental noise.",
        "https://images.unsplash.com/photo-1552728089-57bdde30beb3?auto=format&fit=crop&w=900&q=82",
    ),
    (
        "Camera-Trap Vision QA",
        "Review field imagery with practical blur and low-light quality checks before it informs a survey.",
        "https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=900&q=82",
    ),
    (
        "Open-Set Novelty Clustering",
        "Surface unfamiliar acoustic patterns without forcing every recording into a known species label.",
        "https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=900&q=82",
    ),
    (
        "Bias-Corrected Occupancy & 30-Unit Site Optimizer",
        "Compare observed detections with corrected occupancy and prioritize constrained field verification.",
        "https://images.unsplash.com/photo-1472396961693-142e6e269027?auto=format&fit=crop&w=900&q=82",
    ),
)

_WORKFLOW = (
    (
        "01",
        "Ingest field sensors",
        "Bring recordings, camera-trap imagery, and survey metadata into one review workspace.",
        "https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=1100&q=82",
    ),
    (
        "02",
        "Multimodal AI triage",
        "Combine acoustic features, image quality, and ecological context while preserving uncertainty.",
        "https://images.unsplash.com/photo-1472396961693-142e6e269027?auto=format&fit=crop&w=1100&q=82",
    ),
    (
        "03",
        "Act on evidence",
        "Prioritize candidate signals and field sites with transparent, reproducible analysis.",
        "https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=1100&q=82",
    ),
)


@st.cache_data(max_entries=1, show_spinner=False)
def _landing_style_markup():
    return dedent("""
        <style>
        .stApp {
            font-size: clamp(.92rem, calc(.88rem + .2vw), 1rem);
            margin-top: 0 !important;
            max-width: 100%;
            overflow-x: hidden;
            padding-top: 0 !important;
        }
        [data-testid="stAppViewContainer"] {
            margin-top: 0 !important;
            padding-top: 0 !important;
        }
        .block-container {
            box-sizing: border-box;
            max-width: 100% !important;
            margin-top: 0 !important;
            overflow-x: hidden;
            padding: 0 !important;
            padding-top: 0 !important;
            width: 100% !important;
        }
        .block-container [data-testid="stVerticalBlock"] {
            gap: .75rem !important;
            max-width: 100%;
        }
        .block-container > [data-testid="stVerticalBlock"] {
            gap: 0 !important;
        }
        a.header-anchor,
        [data-testid="stHeaderActionElements"] {
            display: none !important;
        }
        .landing-content {
            margin: 0 auto;
            padding-block: 0;
            width: 100%;
        }
        .landing-section-kicker {
            color: #166534;
            font-size: .72rem;
            font-weight: 750;
            letter-spacing: .14em;
            margin-bottom: .7rem;
            text-transform: uppercase;
        }
        .landing-section-title {
            color: #0F172A;
            font-size: clamp(1.8rem, 3.5vw, 2.8rem);
            font-weight: 740;
            letter-spacing: -.04em;
            line-height: 1.12;
            margin: 0;
        }
        .landing-section-lede {
            color: #475569;
            font-size: clamp(.95rem, 1.1vw, 1.05rem);
            line-height: 1.7;
            margin: .85rem 0 0;
            max-width: 760px;
        }
        .landing-feature-grid {
            display: grid;
            gap: clamp(1rem, 2vw, 1.5rem);
            grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr));
        }
        .st-key-landing-capabilities .landing-content { padding-bottom: 1rem; }
        .landing-feature-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
            min-height: clamp(17rem, 25vw, 19rem);
            overflow: hidden;
            padding: 1.25rem;
            position: relative;
        }
        .landing-feature-card::before {
            background-image: linear-gradient(180deg, rgba(9, 23, 17, .05) 8%, rgba(9, 23, 17, .9) 100%), var(--feature-image);
            background-position: center;
            background-size: cover;
            content: "";
            inset: 0;
            position: absolute;
            transition: transform .35s ease;
        }
        .landing-feature-card:hover::before { transform: scale(1.04); }
        .landing-feature-card > * { position: relative; z-index: 1; }
        .landing-feature-card h3 {
            color: #FFFFFF;
            font-size: 1.12rem;
            letter-spacing: -.02em;
            line-height: 1.25;
            margin: 0;
        }
        .landing-feature-card p {
            color: #E2E8F0;
            font-size: clamp(.84rem, .25vw + .8rem, .92rem);
            line-height: 1.55;
            margin: .6rem 0 0;
        }
        .st-key-landing-workflow {
            isolation: isolate;
            position: relative;
        }
        .st-key-landing-workflow::before {
            background: #FFFFFF;
            border-bottom: 1px solid #E2E8F0;
            border-top: 1px solid #E2E8F0;
            content: "";
            inset-block: 0;
            left: 50%;
            position: absolute;
            transform: translateX(-50%);
            width: 100vw;
            z-index: -1;
        }
        .landing-workflow-grid {
            display: grid;
            gap: clamp(1rem, 2vw, 1.5rem);
            grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr));
        }
        .st-key-landing-workflow .landing-content { padding-bottom: 1rem; }
        .landing-step {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            overflow: hidden;
        }
        .landing-step-image {
            background-color: #183328;
            background-position: center;
            background-size: cover;
            height: clamp(11rem, 18vw, 13rem);
        }
        .landing-step-copy { padding: 1.3rem; }
        .landing-step-number {
            color: #166534;
            font-size: .72rem;
            font-weight: 750;
            letter-spacing: .12em;
        }
        .landing-step h3 {
            color: #0F172A;
            font-size: 1.16rem;
            margin: .45rem 0;
        }
        .landing-step p {
            color: #475569;
            font-size: clamp(.86rem, .25vw + .82rem, .95rem);
            line-height: 1.6;
            margin: 0;
        }
        .landing-impact {
            isolation: isolate;
            padding-block: clamp(2rem, 4vw, 3.5rem);
            position: relative;
            width: 100%;
        }
        .landing-impact::before {
            background: #141A21;
            content: "";
            inset-block: 0;
            left: 50%;
            position: absolute;
            transform: translateX(-50%);
            width: 100vw;
            z-index: -1;
        }
        .landing-impact-grid {
            display: grid;
            color: #FFFFFF;
            gap: clamp(1rem, 2vw, 1.5rem);
            grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr));
        }
        .landing-impact-item {
            border-left: 1px solid #3A4652;
            min-height: 72px;
            padding: .25rem 1rem;
        }
        .landing-impact-item strong {
            color: #86EFAC;
            display: block;
            font-size: clamp(.98rem, .4vw + .9rem, 1.1rem);
            line-height: 1.35;
        }
        .landing-impact-item span {
            color: #CBD5E1;
            display: block;
            font-size: clamp(.8rem, .2vw + .75rem, .88rem);
            line-height: 1.5;
            margin-top: .35rem;
        }
        @media (max-width: 600px) {
            .landing-feature-card { min-height: 17rem; }
            .landing-step-image { height: 11rem; }
        }
        .lp-container {
            box-sizing: border-box;
            margin: 0 auto;
            max-width: 1200px;
            padding: 0 clamp(1.25rem, 4vw, 3rem);
            width: 100%;
        }
        .lp-nav {
            background: #111820;
            color: #F8FAFC;
            display: flex;
            align-items: center;
            min-height: 78px;
            margin-top: 0;
            overflow: visible;
            padding: 14px 0;
            width: 100%;
        }
        .lp-nav .lp-container {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 16px;
            justify-content: space-between;
        }
        .lp-brand {
            align-items: center;
            color: #F8FAFC !important;
            display: inline-flex;
            flex: 0 0 auto;
            gap: .55rem;
            text-decoration: none !important;
            white-space: nowrap;
        }
        .lp-brand svg { flex: 0 0 auto; height: 34px; width: 34px; }
        .lp-brand span {
            color: #F8FAFC;
            font-size: 1.15rem;
            font-weight: 750;
            letter-spacing: -.03em;
        }
        .lp-nav-links {
            align-items: center;
            display: flex;
            flex: 1 1 auto;
            flex-wrap: wrap;
            gap: clamp(.7rem, 1.6vw, 1.4rem);
            justify-content: center;
        }
        .lp-nav-links a,
        .lp-nav-actions a {
            color: #CBD5E1;
            font-size: .95rem;
            font-weight: 600;
            text-decoration: none;
            white-space: nowrap;
        }
        .lp-nav-links a:hover,
        .lp-nav-actions a:hover { color: #FFFFFF; }
        .lp-nav-actions {
            align-items: center;
            display: flex;
            flex: 0 0 auto;
            flex-wrap: wrap;
            gap: .6rem;
            justify-content: flex-end;
        }
        .lp-language-pills {
            align-items: center;
            display: flex;
            gap: .2rem;
        }
        .lp-nav-actions a.lp-language-pill {
            border-radius: 999px;
            color: #CBD5E1;
            font-size: .72rem;
            padding: .35rem .4rem;
        }
        .lp-nav-actions a.lp-language-pill.is-active {
            background: #26343E;
            color: #FFFFFF;
        }
        .lp-nav-actions a.lp-nav-signin,
        .lp-nav-actions a.lp-nav-cta,
        .lp-hero-actions a {
            align-items: center;
            border-radius: 999px;
            display: inline-flex;
            justify-content: center;
            padding: .6rem 1.5rem;
            text-decoration: none;
            white-space: nowrap;
        }
        .lp-nav-actions a.lp-nav-signin {
            border: 1px solid #52606A;
            color: #F8FAFC;
            line-height: 1.2;
            padding: .5rem 1.25rem;
        }
        .lp-nav-actions a.lp-nav-cta {
            line-height: 1.2;
            padding: .5rem 1.25rem;
        }
        .lp-nav-actions a.lp-nav-cta,
        .lp-hero-actions a.lp-btn-primary {
            background: #166534;
            border: 1px solid #166534;
            color: #FFFFFF;
        }
        .lp-hero {
            align-items: center;
            background-color: #102019;
            background-image:
                linear-gradient(90deg, rgba(8, 20, 15, .92) 0%, rgba(8, 20, 15, .68) 48%, rgba(8, 20, 15, .24) 100%),
                linear-gradient(0deg, rgba(8, 20, 15, .4), transparent 55%),
                url("https://images.unsplash.com/photo-1511497584788-876760111969?auto=format&fit=crop&w=2400&q=88");
            background-position: center;
            background-size: cover;
            display: flex;
            min-height: 78vh;
            width: 100%;
        }
        .lp-hero .lp-container {
            align-items: center;
            display: flex;
            min-height: inherit;
            padding-block: clamp(3rem, 8vw, 6rem);
        }
        .lp-hero-copy {
            margin-left: 0;
            max-width: 650px;
            text-align: left;
            width: 100%;
        }
        .lp-eyebrow {
            color: #A7D8B7;
            font-size: .72rem;
            font-weight: 750;
            letter-spacing: .16em;
            margin-bottom: 1.1rem;
            text-transform: uppercase;
        }
        .lp-hero-copy h1 {
            color: #FFFFFF;
            font-size: clamp(2.5rem, 5.7vw, 5rem);
            font-weight: 760;
            letter-spacing: -.055em;
            line-height: 1.02;
            margin: 0;
            max-width: 650px;
        }
        .lp-hero-copy p {
            color: #E2E8F0;
            font-size: clamp(1.03rem, 1.5vw, 1.2rem);
            line-height: 1.65;
            margin: 1.3rem 0 0;
            max-width: 650px;
        }
        .lp-hero-actions {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-top: 24px;
        }
        .lp-hero-actions a {
            font-size: .95rem;
            font-weight: 600;
        }
        .lp-hero-actions a.lp-btn-outline {
            background: rgba(20, 26, 33, .35);
            border: 1px solid rgba(255, 255, 255, .7);
            color: #FFFFFF;
        }
        .landing-content .lp-container { padding-block: clamp(2rem, 4vw, 3.5rem); }
        .landing-content .lp-container > .landing-section-lede { margin-bottom: 0; }
        #platform .lp-container { padding-bottom: 1.5rem; }
        #capabilities .lp-container {
            padding-bottom: 1.5rem;
            padding-top: 1.5rem;
        }
        #science .lp-container { padding-bottom: 1.5rem; }
        .lp-workflow-container { padding-bottom: 4rem !important; }
        .landing-feature-grid,
        .landing-workflow-grid,
        .landing-impact-grid {
            grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr));
        }
        .landing-feature-grid,
        .landing-workflow-grid { margin-top: 0; }
        .lp-footer {
            background: #0F172A;
            color: #CBD5E1;
            width: 100%;
        }
        .lp-footer .lp-container {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: .6rem 1rem;
            justify-content: space-between;
            padding-block: 1.4rem;
        }
        .lp-footer strong { color: #FFFFFF; }
        .lp-footer span { font-size: .82rem; }
        @media (max-width: 900px) {
            .lp-nav .lp-container {
                flex-wrap: wrap;
                padding-block: .75rem;
            }
            .lp-nav-links { flex: 1 1 100%; order: 3; }
            .lp-nav-actions { margin-left: auto; }
        }
        @media (max-width: 768px) {
            .lp-nav-links { justify-content: flex-start; }
            .lp-nav-actions { gap: .4rem; }
            .lp-hero-actions a { padding: .55rem 1.2rem; }
            .lp-hero { min-height: 70vh; }
            .lp-hero-copy h1 { font-size: clamp(2.2rem, 8vw, 3.4rem); }
        }
        @media (max-width: 520px) {
            .lp-nav-actions { flex-basis: 100%; justify-content: flex-start; margin-left: 0; }
            .lp-hero { min-height: 68vh; }
            .lp-hero-actions { gap: .65rem; }
        }
        </style>
        """)


def _style_landing_page():
    st.markdown(_landing_style_markup(), unsafe_allow_html=True)


def _render_navigation():
    language_links = []
    current_language = st.session_state.get("lang", "EN")
    for code in ("EN", "TA", "HI"):
        active_class = " is-active" if current_language == code else ""
        current = ' aria-current="page"' if current_language == code else ""
        language_links.append(
            f'<a class="lp-language-pill{active_class}" href="?lang={code}" target="_self"{current}>{code}</a>'
        )

    st.markdown(
        f"""<nav class="lp-nav" aria-label="Main navigation">
<div class="lp-container">
<a class="lp-brand" href="#top" aria-label="CanopyAI home">
<svg viewBox="0 0 40 40" role="img" aria-label="CanopyAI logo">
<path d="M20 3C10 7 5 15 8 25c2 7 8 11 14 11 1-8-1-15-7-20" fill="none" stroke="#86EFAC" stroke-width="2.4" stroke-linecap="round"/>
<path d="M12 27c5-6 11-10 19-13M18 24l-1-7m6 3 1-7" fill="none" stroke="#86EFAC" stroke-width="2" stroke-linecap="round"/>
<path d="M21 29h4l2-5 2 9 2-13 2 9h4" fill="none" stroke="#D1FAE5" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<span>CanopyAI</span>
</a>
<div class="lp-nav-links">
<a href="#platform">Platform</a>
<a href="#capabilities">Capabilities</a>
<a href="#science">Science</a>
<a href="#impact">Impact</a>
</div>
<div class="lp-nav-actions">
<div class="lp-language-pills" aria-label="Choose language">{''.join(language_links)}</div>
<a class="lp-nav-signin" href="?go=login" target="_self">Sign In</a>
<a class="lp-nav-cta" href="?go=signup" target="_self">Get Started</a>
</div>
</div>
</nav>""",
        unsafe_allow_html=True,
    )


def _render_feature_grid():
    cards = []
    for title, description, image_url in _FEATURES:
        cards.append(
            f'<article class="landing-feature-card" style="--feature-image:url({image_url})">'
            f"<h3>{title}</h3><p>{description}</p></article>"
        )
    st.markdown(
        '<div class="lp-container"><div class="landing-feature-grid">'
        + "".join(cards)
        + "</div></div>",
        unsafe_allow_html=True,
    )


def _render_workflow():
    cards = []
    for number, title, description, image_url in _WORKFLOW:
        cards.append(
            '<article class="landing-step">'
            f'<div class="landing-step-image" style="background-image:linear-gradient(180deg,rgba(15,23,42,.02),rgba(15,23,42,.25)),url({image_url})"></div>'
            '<div class="landing-step-copy">'
            f'<span class="landing-step-number">{number} / FIELD WORKFLOW</span>'
            f"<h3>{title}</h3><p>{description}</p>"
            "</div></article>"
        )
    st.markdown(
        '<div class="lp-container lp-workflow-container"><div class="landing-workflow-grid">'
        + "".join(cards)
        + "</div></div>",
        unsafe_allow_html=True,
    )


def render():
    _style_landing_page()
    _render_navigation()

    st.markdown(
        """<section class="lp-hero" id="top">
<div class="lp-container">
<div class="lp-hero-copy">
        <div class="lp-eyebrow">MULTIMODAL FIELD INTELLIGENCE</div>
<h1>The AI platform for conservation bioacoustics and wildlife discovery.</h1>
<p>Turn field recordings and ecological evidence into clearer conservation decisions. CanopyAI helps teams detect meaningful signals, understand uncertainty, and direct field effort where it matters.</p>
<div class="lp-hero-actions">
<a href="?go=signup" target="_self" class="lp-btn-primary">Get Started</a>
<a href="?go=login" target="_self" class="lp-btn-outline">Sign In</a>
</div>
</div>
</div>
</section>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        """<section class="landing-content" id="platform">
<div class="lp-container">
<div class="landing-section-kicker">A connected conservation workflow</div>
<h2 class="landing-section-title">From field signal to defensible action.</h2>
<p class="landing-section-lede">Bring acoustic, visual, and ecological evidence together without hiding uncertainty. CanopyAI supports the full path from sensor data review to field verification planning.</p>
</div>
</section>""",
        unsafe_allow_html=True,
    )

    with st.container(key="landing-capabilities"):
        st.markdown(
            """<section class="landing-content" id="capabilities">
<div class="lp-container">
<div class="landing-section-kicker">Core capabilities</div>
<h2 class="landing-section-title">One field platform. Four practical tools.</h2>
<p class="landing-section-lede">Designed for conservation teams working with incomplete observations, noisy recordings, and limited field resources.</p>
</div>
</section>""",
            unsafe_allow_html=True,
        )
        _render_feature_grid()

    with st.container(key="landing-workflow"):
        st.markdown(
            """<section class="landing-content" id="science">
<div class="lp-container">
<div class="landing-section-kicker">How CanopyAI works</div>
<h2 class="landing-section-title">A transparent route from sensors to science.</h2>
<p class="landing-section-lede">Keep evidence connected to the decisions it supports, from incoming field data through review and verification.</p>
</div>
</section>""",
            unsafe_allow_html=True,
        )
        _render_workflow()

    st.markdown(
        """<section class="landing-impact" id="impact">
<div class="lp-container">
<div class="landing-impact-grid">
<div class="landing-impact-item"><strong>4-way acoustic triage</strong><span>Separate known, novel, ambiguous, and environmental signals.</span></div>
<div class="landing-impact-item"><strong>Multimodal fusion</strong><span>Connect sound, image quality, and ecological context.</span></div>
<div class="landing-impact-item"><strong>Constrained site planning</strong><span>Prioritize field verification under explicit resource limits.</span></div>
<div class="landing-impact-item"><strong>Offline-ready analysis</strong><span>Run occupancy workflows locally, with optional cloud reasoning.</span></div>
</div>
</div>
</section>""",
        unsafe_allow_html=True,
    )

    st.markdown(
        """<footer class="lp-footer">
<div class="lp-container">
<strong>CanopyAI</strong>
<span>Multimodal biodiversity and acoustic intelligence.</span>
</div>
</footer>""",
        unsafe_allow_html=True,
    )
