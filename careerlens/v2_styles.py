"""Hirevia AI V2 — design tokens, status colors, responsive layout and motion.

Loaded after careerlens.styles.CSS, so rules here refine the V1 base theme.
"""

V2_CSS = """
<style>

/* ---------- 1. Design tokens ---------- */
:root {
    /* Black surfaces */
    --hv-bg: #111014;
    --hv-surface-1: #1c181a;
    --hv-surface-2: #231e20;
    --hv-border: #3d3034;
    --hv-border-strong: #a83a57;

    /* Beige text */
    --hv-text: #f4ebdd;
    --hv-text-muted: #c5b8b1;

    /* Crimson brand and actions */
    --hv-crimson-deep: #ba2944;
    --hv-crimson-end: #cf2f4a;
    --hv-focus: #ffb3c0;

    /* Requirement status (keep *-line in sync with charts.py) */
    --hv-matched-bg: #104b39;
    --hv-matched-text: #9eeacc;
    --hv-matched-line: #2fa37c;
    --hv-uncertain-bg: #4d3910;
    --hv-uncertain-text: #ffd88a;
    --hv-uncertain-line: #c98d1f;
    --hv-missing-bg: #2f384c;
    --hv-missing-text: #c6d3ee;
    --hv-missing-line: #6d8bd0;

    /* Spacing, shape, depth */
    --hv-space-4: 16px;
    --hv-space-5: 20px;
    --hv-space-6: 28px;
    --hv-space-7: 36px;
    --hv-radius-sm: 6px;
    --hv-radius-md: 10px;
    --hv-radius-lg: 14px;
    --hv-radius-xl: 24px;
    --hv-shadow-md: 0 10px 26px rgba(0, 0, 0, .28);
    --hv-shadow-lg: 0 20px 55px rgba(0, 0, 0, .3);

    /* Motion */
    --hv-fast: 160ms;
    --hv-base: 220ms;
    --hv-ease: cubic-bezier(.2, .7, .2, 1);
}

/* ---------- 2. Page and hero ---------- */
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(ellipse at 85% 5%, rgba(214, 46, 72, .13), transparent 45%),
        var(--hv-bg);
}

.hirevia-hero {
    position: relative;
    overflow: hidden;
    padding: var(--hv-space-7);
    background: linear-gradient(125deg, #20191f 0%, #46202e 65%, #6f2540 100%);
    border: 1px solid #773c50;
    border-radius: var(--hv-radius-xl);
    box-shadow: var(--hv-shadow-lg);
    animation: hvReveal .6s var(--hv-ease) both;
}

.hirevia-hero::before {
    content: "";
    position: absolute;
    width: 240px;
    height: 240px;
    right: -70px;
    top: -90px;
    border-radius: 50%;
    background: rgba(255, 110, 140, .16);
    filter: blur(55px);
    pointer-events: none;
    animation: hvGlow 5s ease-in-out infinite alternate;
}

.hirevia-hero > * { position: relative; }

.hirevia-hero h1 {
    font-size: clamp(2rem, 4vw, 3.6rem);
    font-weight: 800;
    letter-spacing: -.045em;
}

.hirevia-hero p { max-width: 68ch; line-height: 1.6; }

/* ---------- 3. Cards, KPIs and status colors ---------- */
.hirevia-card,
.hirevia-kpi {
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-lg);
    overflow-wrap: anywhere;
    transition:
        transform var(--hv-base) var(--hv-ease),
        box-shadow var(--hv-base) var(--hv-ease),
        border-color var(--hv-base) var(--hv-ease);
}

.hirevia-card p { color: var(--hv-text-muted); line-height: 1.55; }
.hirevia-kpi .label { color: var(--hv-text-muted); }
.hirevia-kpi .number { color: var(--hv-text); font-variant-numeric: tabular-nums; }

.hirevia-tag,
.hirevia-category,
.hirevia-status {
    border-radius: var(--hv-radius-sm);
    font-size: .74rem;
    margin: 6px 6px 0 0;
}

.is-matched {
    --hv-status-bg: var(--hv-matched-bg);
    --hv-status-text: var(--hv-matched-text);
    --hv-status-line: var(--hv-matched-line);
}

.is-uncertain {
    --hv-status-bg: var(--hv-uncertain-bg);
    --hv-status-text: var(--hv-uncertain-text);
    --hv-status-line: var(--hv-uncertain-line);
}

.is-missing {
    --hv-status-bg: var(--hv-missing-bg);
    --hv-status-text: var(--hv-missing-text);
    --hv-status-line: var(--hv-missing-line);
}

.hirevia-card[class*="is-"],
.hirevia-kpi[class*="is-"] { border-left: 3px solid var(--hv-status-line); }

[class*="is-"] > .hirevia-status {
    background: var(--hv-status-bg);
    color: var(--hv-status-text);
    font-weight: 600;
}

/* ---------- 4. Results dashboard ---------- */
[data-testid="stMarkdownContainer"] h4 { font-size: 1.05rem; }

.st-key-hv_overview {
    padding: var(--hv-space-6);
    background:
        radial-gradient(ellipse at 0% 0%, rgba(214, 46, 72, .16), transparent 55%),
        var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-xl);
    box-shadow: var(--hv-shadow-lg);
}

.st-key-hv_insights { padding: var(--hv-space-5) 0; }

.hv-headline {
    color: var(--hv-text);
    font-size: clamp(1.4rem, 2.4vw, 2rem);
    font-weight: 750;
    line-height: 1.2;
    letter-spacing: -.03em;
}

[data-testid="stMarkdownContainer"] .hv-lead {
    max-width: 68ch;
    margin: var(--hv-space-4) 0 var(--hv-space-5);
    color: var(--hv-text-muted);
    line-height: 1.65;
    overflow-wrap: anywhere;
}

.hv-stats {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--hv-space-4);
    margin-bottom: var(--hv-space-4);
}

.hv-stats .hirevia-kpi {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 0;
    padding: 14px var(--hv-space-4);
    background: var(--hv-surface-2);
}

[data-testid="stMarkdownContainer"] .hv-gaps {
    margin: 0 0 var(--hv-space-5);
    padding: 0;
    list-style: none;
}

[data-testid="stMarkdownContainer"] .hv-gaps li {
    margin: 0;
    padding: 14px 0 14px var(--hv-space-4);
    border-left: 3px solid var(--hv-status-line);
    overflow-wrap: anywhere;
}

[data-testid="stMarkdownContainer"] .hv-gaps li + li { margin-top: 10px; }

.hv-gaps .hirevia-status {
    margin-left: 0;
    background: var(--hv-status-bg);
    color: var(--hv-status-text);
    font-weight: 600;
}

.hv-gap-name { color: var(--hv-text); font-size: 1.05rem; font-weight: 650; }
[data-testid="stMarkdownContainer"] .hv-gaps p { margin: 10px 0 0; color: var(--hv-text-muted); font-size: .9rem; line-height: 1.55; }

/* ---------- 5. Buttons and navigation ---------- */
.stButton button,
.stDownloadButton button {
    min-height: 44px;
    transition:
        transform var(--hv-fast) var(--hv-ease),
        box-shadow var(--hv-fast) var(--hv-ease),
        border-color var(--hv-fast) var(--hv-ease);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(95deg, var(--hv-crimson-deep), var(--hv-crimson-end)) !important;
}

/* Disabled: neutral and readable, clearly not the crimson action */
.stButton > button[kind="primary"]:disabled {
    background: var(--hv-surface-2) !important;
    border-color: var(--hv-border) !important;
    color: var(--hv-text-muted) !important;
}

.hirevia-nav a,
.hirevia-nav .locked {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--hv-space-4);
    min-height: 44px;
    padding: 12px 15px;
    margin-bottom: 7px;
    border: 1px solid transparent;
    border-radius: var(--hv-radius-md);
}

.hirevia-nav small { color: var(--hv-text-muted); font-size: .72rem; }
.hirevia-nav a.current { background: #54202f; border-color: #812b40 !important; color: #fff !important; }
.hirevia-nav a.current small { color: #ffd5dc; }
.hirevia-nav .locked { color: #a99ea0; border: 1px dashed var(--hv-border); cursor: default; }

a.hv-jump {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    color: var(--hv-focus) !important;
    font-weight: 600;
}

.hirevia-nav a {
    transition:
        background-color var(--hv-fast) var(--hv-ease),
        border-color var(--hv-fast) var(--hv-ease);
}

/* Hover only where a real pointer exists, so it never sticks on touch */
@media (hover: hover) and (pointer: fine) {
    .hirevia-card:hover,
    .hirevia-kpi:hover {
        transform: translateY(-2px);
        border-color: var(--hv-border-strong);
        box-shadow: var(--hv-shadow-md);
    }

    .hirevia-card[class*="is-"]:hover,
    .hirevia-kpi[class*="is-"]:hover { border-color: var(--hv-status-line); }

    .stButton button:hover:not(:disabled),
    .stDownloadButton button:hover:not(:disabled) {
        transform: translateY(-1px);
        box-shadow: 0 8px 22px rgba(214, 46, 72, .22);
    }

    .hirevia-nav a:not(.current):hover {
        background: var(--hv-surface-2);
        border-color: var(--hv-border);
    }
}

.stButton button:active:not(:disabled),
.stDownloadButton button:active:not(:disabled) { transform: translateY(0); }

/* ---------- 6. Keyboard focus ---------- */
[data-testid="stAppViewContainer"] a:focus-visible,
[data-testid="stAppViewContainer"] button:focus-visible,
[data-testid="stAppViewContainer"] summary:focus-visible,
[data-testid="stAppViewContainer"] [role="tab"]:focus-visible,
[data-testid="stAppViewContainer"] textarea:focus-visible,
[data-testid="stAppViewContainer"] label:has(input:focus-visible) {
    outline: 3px solid var(--hv-focus) !important;
    outline-offset: 2px;
    border-radius: var(--hv-radius-sm);
}

/* These sit inside clipping containers, so draw the ring inward */
[data-testid="stAppViewContainer"] summary:focus-visible,
[data-testid="stAppViewContainer"] [role="tab"]:focus-visible,
[data-testid="stAppViewContainer"] textarea:focus-visible { outline-offset: -3px; }

/* ---------- 7. Responsive layout ---------- */

/* Tablet */
@media (max-width: 1024px) {
    .hirevia-hero { padding: var(--hv-space-6); }
    .st-key-hv_overview { padding: var(--hv-space-5); }
    .hv-stats { gap: 10px; }
    .hv-stats .hirevia-kpi { padding: 12px; }
}

/* Large phone / small tablet: inputs and charts stack */
@media (max-width: 768px) {
    .block-container {
        padding-left: var(--hv-space-4) !important;
        padding-right: var(--hv-space-4) !important;
    }

    [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }

    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 100% !important;
    }

    .hirevia-hero { padding: 24px 22px; border-radius: 18px; }
    .hirevia-card { min-height: 0; }
}

/* Phone */
@media (max-width: 480px) {
    .hirevia-hero { padding: var(--hv-space-5) 18px; }
    .hirevia-hero p { font-size: .92rem; }
    .hirevia-card { padding: 14px; }
}

/* Narrow screens: wrap the result tabs so none, including Export, sits off-screen */
@media (max-width: 768px) {
    .st-key-hv_details [role="tablist"] {
        flex-wrap: wrap;
        gap: var(--hv-space-4) 8px;
        height: auto;
        overflow: visible;
    }

    .st-key-hv_details [data-testid="stTab"] {
        height: auto;
        min-height: 44px;
        padding: 6px 14px;
        border: 1px solid var(--hv-border);
        border-radius: var(--hv-radius-md);
    }

    .st-key-hv_details [data-testid="stTab"][aria-selected="true"] {
        background: #54202f;
        border-color: #812b40;
    }

    .st-key-hv_details [data-testid="stTab"][aria-selected="true"] p { color: #fff; }
    .st-key-hv_details .react-aria-SelectionIndicator { display: none; }
}

/* Status tiles become rows (label left, number right) when their own panel is
   narrow, which depends on the sidebar as well as the window */
.hv-stats-wrap { container-type: inline-size; }

@container (max-width: 440px) {
    .hv-stats { grid-template-columns: 1fr; }
    .hv-stats .hirevia-kpi { flex-direction: row; align-items: center; }
    .hv-stats .hirevia-kpi .label { margin: 0; font-size: .92rem; }
    .hv-stats .hirevia-kpi .number { font-size: 1.5rem; line-height: 1.2; }
}

/* Touch screens: comfortable tap targets */
@media (pointer: coarse) {
    [data-testid="stTabs"] [role="tab"],
    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label,
    [data-testid="stExpander"] summary { min-height: 44px; }

    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label { align-items: center; }
}

/* ---------- 8. Motion ---------- */

/* Fill mode is backwards, not both: a leftover transform would trap
   Streamlit's fullscreen chart view inside the panel. */
.st-key-hv_overview,
.st-key-hv_insights,
.st-key-hv_details { animation: hvReveal .5s var(--hv-ease) backwards; }

.st-key-hv_insights { animation-delay: 120ms; }
.st-key-hv_details { animation-delay: 240ms; }

@keyframes hvReveal {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes hvGlow {
    from { transform: translate(0, 0); }
    to { transform: translate(-35px, 30px); }
}

@media (prefers-reduced-motion: reduce) {
    .hirevia-hero,
    .hirevia-hero::before,
    .st-key-hv_overview,
    .st-key-hv_insights,
    .st-key-hv_details { animation: none !important; }

    .hirevia-card,
    .hirevia-kpi,
    .hirevia-nav a,
    .stButton button,
    .stDownloadButton button {
        transition: none !important;
        transform: none !important;
    }
}

</style>
"""
