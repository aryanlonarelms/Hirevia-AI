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

    /* Requirement status */
    --hv-matched-bg: #104b39;
    --hv-matched-text: #9eeacc;
    --hv-matched-line: #2fa37c;
    --hv-uncertain-bg: #4d3910;
    --hv-uncertain-text: #ffd88a;
    --hv-uncertain-line: #d39a2c;
    --hv-missing-bg: #2f384c;
    --hv-missing-text: #c6d3ee;
    --hv-missing-line: #7f90b5;

    /* Spacing, shape, depth */
    --hv-space-4: 16px;
    --hv-space-5: 20px;
    --hv-space-6: 28px;
    --hv-space-7: 36px;
    --hv-radius-sm: 6px;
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
.hirevia-kpi { margin-bottom: var(--hv-space-4); }
.hirevia-kpi .label { color: var(--hv-text-muted); }
.hirevia-kpi .number { color: var(--hv-text); font-variant-numeric: tabular-nums; }
.hirevia-summary { border-radius: var(--hv-radius-lg); overflow-wrap: anywhere; }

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

.hirevia-card[class*="is-"] .hirevia-status {
    background: var(--hv-status-bg);
    color: var(--hv-status-text);
    font-weight: 600;
}

/* ---------- 4. Buttons and navigation ---------- */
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

    .hirevia-nav a:not(.active):hover {
        background: var(--hv-surface-2);
        border-color: var(--hv-border);
    }
}

.stButton button:active:not(:disabled),
.stDownloadButton button:active:not(:disabled) { transform: translateY(0); }

/* ---------- 5. Keyboard focus ---------- */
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

/* ---------- 6. Responsive layout ---------- */

/* Tablet: KPI row becomes 2 x 2 */
@media (max-width: 1024px) {
    .hirevia-hero { padding: var(--hv-space-6); }

    [data-testid="stHorizontalBlock"]:has(.hirevia-kpi) { flex-wrap: wrap; }

    [data-testid="stHorizontalBlock"]:has(.hirevia-kpi) > [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 1rem) !important;
        width: calc(50% - 1rem) !important;
        min-width: calc(50% - 1rem) !important;
    }
}

/* Large phone / small tablet: inputs and charts stack */
@media (max-width: 768px) {
    .block-container {
        padding-left: var(--hv-space-4) !important;
        padding-right: var(--hv-space-4) !important;
    }

    [data-testid="stHorizontalBlock"]:not(:has(.hirevia-kpi)) { flex-wrap: wrap; }

    [data-testid="stHorizontalBlock"]:not(:has(.hirevia-kpi)) > [data-testid="stColumn"] {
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
    .hirevia-summary { padding: 14px var(--hv-space-4); }
    .hirevia-card { padding: 14px; }
    .hirevia-kpi { padding: 14px; min-height: 92px; }
    .hirevia-kpi .number { font-size: 1.65rem; }
}

/* ---------- 7. Motion ---------- */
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
    .hirevia-hero::before { animation: none !important; }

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
