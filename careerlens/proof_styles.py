"""Proof Lab styling. Uses the --hv-* design tokens from v2_styles."""

PROOF_CSS = """
<style>
.st-key-pl_report { animation: hvReveal .45s var(--hv-ease) backwards; }

[data-testid="stForm"] {
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-xl);
    padding: var(--hv-space-6);
}
[data-testid="stForm"]:focus-within { border-color: var(--hv-border-strong); }

.stFormSubmitButton button { min-height: 44px; }
.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: linear-gradient(95deg, var(--hv-crimson-deep), var(--hv-crimson-end)) !important;
    border: 1px solid #ef5269 !important;
    color: #fff !important;
    transition: transform var(--hv-fast) var(--hv-ease), box-shadow var(--hv-fast) var(--hv-ease);
}

.pl-card, .pl-facts > div, .pl-signal, .pl-empty, .pl-loading {
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-lg);
    overflow-wrap: anywhere;
}
.pl-head { padding: var(--hv-space-5); margin-bottom: var(--hv-space-4); }
.pl-title { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; font-size: 1.35rem; font-weight: 750; }
.pl-title a, .pl-facts a { color: var(--hv-text) !important; }
.pl-head p { margin: 8px 0 0; color: var(--hv-text-muted); line-height: 1.6; }
.pl-badge {
    border: 1px solid var(--hv-uncertain-line);
    color: var(--hv-uncertain-text);
    border-radius: var(--hv-radius-sm);
    padding: 2px 8px;
    font-size: .72rem;
}

.pl-facts { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 0 !important; padding: 0 !important; }
.pl-facts > div { padding: 12px var(--hv-space-4); }
.pl-facts dt { color: var(--hv-text-muted); font-size: .78rem; font-weight: 400; }
.pl-facts dd { margin: 4px 0 0 !important; padding: 0; color: var(--hv-text); font-size: 1.15rem; font-weight: 700; }
.pl-facts small { display: block; color: var(--hv-text-muted); font-size: .74rem; font-weight: 400; }

.pl-signals { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; }
.pl-signal { padding: 12px var(--hv-space-4); border-left: 3px solid var(--line); }
.pl-signal strong { display: block; color: var(--hv-text); }
.pl-signal span { color: var(--text); font-size: .82rem; font-weight: 600; }
.pl-signal p { margin: 4px 0 0; color: var(--hv-text-muted); font-size: .76rem; }
.is-found { --line: var(--hv-matched-line); --text: var(--hv-matched-text); }
.is-absent { --line: var(--hv-missing-line); --text: var(--hv-missing-text); }
.is-unknown { --line: var(--hv-uncertain-line); --text: var(--hv-uncertain-text); }

.pl-empty { padding: var(--hv-space-6); border-style: dashed; text-align: center; color: var(--hv-text-muted); }
.pl-empty strong { color: var(--hv-text); }
.pl-empty p { margin: 6px 0 0; }

.pl-loading { padding: var(--hv-space-5); color: var(--hv-text-muted); }
.pl-loading i {
    display: block;
    height: 10px;
    margin-top: 12px;
    border-radius: 6px;
    background: linear-gradient(90deg, var(--hv-surface-2), #4a2a34, var(--hv-surface-2)) 0 0 / 200% 100%;
    animation: plShimmer 1.4s linear infinite;
}
.pl-loading i:nth-of-type(2) { width: 80%; }
.pl-loading i:nth-of-type(3) { width: 55%; }
@keyframes plShimmer { to { background-position: -200% 0; } }

.st-key-pl_evidence { animation: hvReveal .45s var(--hv-ease) backwards; }

.pl-tech { margin-bottom: 2px; }
.pl-counters { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.pl-counters div, .pl-absent {
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-lg);
    padding: 12px var(--hv-space-4);
}
.pl-counters strong { display: block; font-size: 1.5rem; color: var(--hv-text); }
.pl-counters span, .pl-absent p { color: var(--hv-text-muted); font-size: .82rem; }
.pl-absent strong { color: var(--hv-text); }
.pl-absent p { margin: 4px 0 0; }

.pl-findings, .pl-skips { margin: 0 !important; padding: 0 !important; list-style: none; overflow-wrap: anywhere; }
.pl-skips li { color: var(--hv-text-muted); font-size: .84rem; margin: 0 !important; padding: 3px 0; }
.pl-findings li { margin: 0 !important; padding: 12px 0; border-top: 1px solid var(--hv-border); }
.pl-findings li:first-child { border-top: 0; }
.pl-op { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; }
.pl-op span, .pl-where { color: var(--hv-text-muted); font-size: .76rem; }
.pl-findings p { margin: 6px 0; color: var(--hv-text-muted); font-size: .86rem; }
a.pl-source {
    display: inline-flex;
    align-items: center;
    min-height: 44px;
    padding: 0 14px;
    border: 1px solid var(--hv-border-strong);
    border-radius: var(--hv-radius-md);
    color: var(--hv-text) !important;
    text-decoration: none !important;
    font-size: .84rem;
    font-weight: 600;
}
a.pl-source:focus-visible { outline: 3px solid var(--hv-focus); outline-offset: 2px; }

@media (hover: hover) and (pointer: fine) {
    a.pl-source:hover { background: #54202f; }
    .pl-facts > div, .pl-signal { transition: transform var(--hv-base) var(--hv-ease), background-color var(--hv-base); }
    .pl-facts > div:hover, .pl-signal:hover { transform: translateY(-2px); background: var(--hv-surface-2); }
    .stFormSubmitButton button:hover { transform: translateY(-1px); box-shadow: 0 8px 22px rgba(214, 46, 72, .22); }
}

@media (max-width: 1024px) {
    .pl-facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .pl-facts > div:last-child:nth-child(odd) { grid-column: 1 / -1; }
}

@media (max-width: 480px) {
    [data-testid="stForm"] { padding: var(--hv-space-4); }
    .pl-signals { grid-template-columns: 1fr; }
}

@media (prefers-reduced-motion: reduce) {
    .st-key-pl_report, .st-key-pl_evidence, .pl-loading i { animation: none !important; }
    .pl-facts > div, .pl-signal, .stFormSubmitButton button { transition: none !important; transform: none !important; }
}
</style>
"""
