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

/* Resume claim verification */
.st-key-pl_claims {
    margin-top: var(--hv-space-5);
    padding: var(--hv-space-6);
    background:
        radial-gradient(ellipse at 100% 0%, rgba(214, 46, 72, .14), transparent 55%),
        var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-xl);
    animation: hvReveal .45s var(--hv-ease) backwards;
}
.is-outside { --line: #968b89; --text: var(--hv-text-muted); }

.pl-claim-stats-wrap { container-type: inline-size; }
.pl-claim-stats, .pl-claims, .pl-unclaimed, .pl-steps ol, .pl-negated ul { list-style: none; margin: 0 !important; padding: 0 !important; }
.pl-claim-stats li, .pl-claim, .pl-unclaimed li {
    margin: 0 !important;
    min-width: 0;
    background: var(--hv-surface-2);
    border: 1px solid var(--hv-border);
    border-left: 3px solid var(--line, var(--hv-border-strong));
    border-radius: var(--hv-radius-lg);
    overflow-wrap: anywhere;
}
.pl-claim-stats li.is-unable, .pl-claim.is-unable { border-left-style: dashed; }

.pl-claim-stats { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.pl-claim-stats li { display: flex; flex-direction: column; justify-content: space-between; gap: 6px; padding: 12px var(--hv-space-4); }
.pl-claim-stats strong { color: var(--hv-text); font-size: 1.7rem; line-height: 1.1; font-variant-numeric: tabular-nums; }
.pl-claim-stats span { color: var(--hv-text-muted); font-size: .8rem; line-height: 1.35; overflow-wrap: normal; }
@container (max-width: 760px) {
    .pl-claim-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .pl-claim-stats li:last-child { grid-column: 1 / -1; }
}
@container (max-width: 440px) {
    .pl-claim-stats { grid-template-columns: 1fr; }
    .pl-claim-stats li { flex-direction: row; align-items: center; }
    .pl-claim-stats strong { order: 2; font-size: 1.4rem; }
}

.pl-context { margin: 0; color: var(--hv-text-muted); font-size: .88rem; overflow-wrap: anywhere; }
.pl-context strong { color: var(--hv-text); }

.pl-claims { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(320px, 100%), 1fr)); gap: 12px; align-items: start; }
.pl-claim { padding: 14px var(--hv-space-4) 4px; }
.pl-claim-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }
.pl-claim-head strong { color: var(--hv-text); font-size: 1.05rem; }
.pl-chip { padding: 2px 10px; border: 1px solid var(--line); border-radius: 999px; color: var(--text); font-size: .74rem; font-weight: 600; }
.pl-claim-label { margin-top: 10px; color: var(--hv-text-muted); font-size: .74rem; }
.pl-claim blockquote, .pl-negated blockquote {
    margin: 4px 0 0 !important;
    padding: 6px 12px !important;
    border-left: 2px solid var(--hv-border-strong) !important;
    color: var(--hv-text) !important;
    font-size: .86rem;
    line-height: 1.5;
}
.pl-claim summary {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 44px;
    margin-top: 4px;
    cursor: pointer;
    list-style: none;
    color: var(--hv-text);
    font-size: .86rem;
    font-weight: 600;
}
.pl-claim summary::-webkit-details-marker { display: none; }
.pl-claim summary::before { content: "▸"; color: var(--hv-text-muted); transition: transform var(--hv-fast) var(--hv-ease); }
.pl-claim details[open] > summary::before { transform: rotate(90deg); }
.pl-claim details p { margin: 4px 0 10px; color: var(--hv-text-muted); font-size: .86rem; line-height: 1.55; }
.pl-claim details p b { color: var(--hv-text); }

.pl-unclaimed { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(240px, 100%), 1fr)); gap: 10px; }
.pl-unclaimed li { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; padding: 12px var(--hv-space-4); }
.pl-unclaimed strong { color: var(--hv-text); }
.pl-unclaimed span { color: var(--hv-text-muted); font-size: .8rem; }

.pl-negated p { margin: 0 0 6px; color: var(--hv-text-muted); font-size: .86rem; }
.pl-negated li { margin: 0 0 8px !important; overflow-wrap: anywhere; }
.pl-negated strong { color: var(--hv-text); font-size: .9rem; }

.pl-steps { text-align: left; }
.pl-empty .pl-waiting { margin: 0 0 14px; color: var(--hv-text); }
.pl-steps li { display: flex; gap: 12px; margin: 0 !important; padding: 8px 0; overflow-wrap: anywhere; }
.pl-steps li > span {
    flex: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: var(--hv-surface-2);
    color: var(--hv-text);
    font-size: .74rem;
    font-weight: 700;
}
.pl-steps li.done > span { background: var(--hv-matched-bg); color: var(--hv-matched-text); }
.pl-steps strong { color: var(--hv-text); }
.pl-steps em { margin-left: 8px; color: var(--hv-text-muted); font-size: .76rem; font-style: normal; }
.pl-empty.pl-steps li p { margin: 2px 0 0; font-size: .82rem; }

@media (max-width: 480px) {
    .st-key-pl_claims { padding: var(--hv-space-4); }
}

/* Evidence graph */
.st-key-pl_graph {
    margin-top: var(--hv-space-5);
    padding: var(--hv-space-6);
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-xl);
    animation: hvReveal .45s var(--hv-ease) backwards;
}
.st-key-pl_graph [data-testid="stPlotlyChart"] { animation: hvReveal .35s var(--hv-ease) backwards; }
.pl-legend, .pl-graph-list { list-style: none; margin: 0 !important; padding: 0 !important; }
.pl-legend { display: flex; flex-wrap: wrap; gap: 6px 18px; color: var(--hv-text-muted); font-size: .8rem; }
.pl-legend li { display: flex; align-items: center; gap: 7px; margin: 0 !important; }
.pl-legend span { color: var(--hv-text); }
.pl-key-line { width: 22px; border-top: 3px solid var(--line); }
.pl-key-dashed { border-top-style: dashed; }
.pl-key-dot, .pl-key-square { width: 11px; height: 11px; background: #c5b8b1; }
.pl-key-dot { border-radius: 50%; }
.pl-graph-list { display: grid; gap: 8px; }
.pl-graph-tech {
    margin: 0 !important;
    min-width: 0;
    padding: 0 var(--hv-space-4);
    background: var(--hv-surface-2);
    border: 1px solid var(--hv-border);
    border-left: 3px solid var(--line);
    border-radius: var(--hv-radius-lg);
    overflow-wrap: anywhere;
}
.pl-graph-tech summary {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 10px;
    min-height: 48px;
    padding: 6px 0;
    cursor: pointer;
    list-style: none;
}
.pl-graph-tech summary::-webkit-details-marker { display: none; }
.pl-graph-tech summary::before { content: "▸"; color: var(--hv-text-muted); transition: transform var(--hv-fast) var(--hv-ease); }
.pl-graph-tech details[open] > summary::before { transform: rotate(90deg); }
.pl-graph-tech summary strong { color: var(--hv-text); }
.pl-sum, .pl-resume, .pl-file { color: var(--hv-text-muted); font-size: .82rem; }
.pl-resume b { color: var(--hv-text); }
.pl-file { margin: 10px 0 0; padding-top: 8px; border-top: 1px solid var(--hv-border-strong); }
@media (max-width: 480px) {
    .st-key-pl_graph { padding: var(--hv-space-4) 12px; }
}
@media (pointer: coarse) {
    .st-key-pl_graph [data-testid="stRadio"] [role="radiogroup"] { row-gap: 0; }
}

/* Interview defense */
.st-key-pl_interview {
    margin-top: var(--hv-space-5);
    padding: var(--hv-space-6);
    background: var(--hv-surface-1);
    border: 1px solid var(--hv-border);
    border-radius: var(--hv-radius-xl);
    animation: hvReveal .45s var(--hv-ease) backwards;
}
.pl-questions { display: grid; gap: 12px; list-style: none; margin: 0 !important; padding: 0 !important; }
.pl-q {
    margin: 0 !important;
    min-width: 0;
    padding: var(--hv-space-4) var(--hv-space-4) 4px;
    background: var(--hv-surface-2);
    border: 1px solid var(--hv-border);
    border-left: 3px solid var(--line);
    border-radius: var(--hv-radius-lg);
    overflow-wrap: anywhere;
}
.pl-q-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; color: var(--hv-text-muted); font-size: .8rem; }
.pl-q-text { margin: 10px 0 6px; color: var(--hv-text); font-size: 1rem; line-height: 1.55; }
.pl-q-why { margin: 0 0 10px; color: var(--hv-text-muted); font-size: .84rem; line-height: 1.55; }
.pl-q-why b { color: var(--hv-text); }
.pl-q a.pl-source { max-width: 100%; }
.pl-q summary {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 44px;
    margin-top: 4px;
    cursor: pointer;
    list-style: none;
    color: var(--hv-text);
    font-size: .86rem;
    font-weight: 600;
}
.pl-q summary::-webkit-details-marker { display: none; }
.pl-q summary::before { content: "▸"; color: var(--hv-text-muted); transition: transform var(--hv-fast) var(--hv-ease); }
.pl-q details[open] > summary::before { transform: rotate(90deg); }
.pl-q details ul { margin: 0 0 10px; color: var(--hv-text-muted); font-size: .86rem; line-height: 1.55; }
@media (max-width: 480px) {
    .st-key-pl_interview { padding: var(--hv-space-4) 12px; }
}

/* Answer practice */
.pl-picked { padding: var(--hv-space-4); background: var(--hv-surface-2); border: 1px solid var(--hv-border-strong); border-radius: var(--hv-radius-lg); overflow-wrap: anywhere; }
.pl-picked .pl-chip { --line: var(--hv-border-strong); --text: var(--hv-text); }
.pl-picked p { margin: 10px 0 0; color: var(--hv-text); line-height: 1.55; }
.pl-feedback { display: grid; gap: 10px; min-width: 0; overflow-wrap: anywhere; animation: hvReveal .45s var(--hv-ease) backwards; }
.pl-ai-note { margin: 0; padding: 8px 12px; border: 1px solid var(--hv-uncertain-line); border-radius: var(--hv-radius-md); color: var(--hv-uncertain-text); font-size: .84rem; }
.pl-overall, .pl-scores li, .pl-fb { background: var(--hv-surface-2); border: 1px solid var(--hv-border); border-radius: var(--hv-radius-lg); }
.pl-overall { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px 14px; padding: 14px var(--hv-space-4); }
.pl-overall strong { color: var(--hv-text); font-size: 2.6rem; line-height: 1; font-variant-numeric: tabular-nums; }
.pl-overall span { color: var(--hv-text-muted); font-size: .86rem; }
.pl-scores { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr)); gap: 10px; list-style: none; margin: 0 !important; padding: 0 !important; }
.pl-scores li { display: grid; grid-template-columns: 1fr auto; gap: 8px; margin: 0 !important; padding: 12px var(--hv-space-4); }
.pl-scores span { color: var(--hv-text-muted); font-size: .84rem; }
.pl-scores strong { color: var(--hv-text); font-variant-numeric: tabular-nums; }
.pl-bar { grid-column: 1 / -1; height: 8px; border-radius: 999px; background: #3a3236; overflow: hidden; }
.pl-bar i { display: block; height: 100%; background: linear-gradient(90deg, var(--hv-crimson-deep), #ef5269); }
.pl-fb { padding: 10px var(--hv-space-4); }
.pl-fb h5 { margin: 0; padding: 0; color: var(--hv-text); font-size: .9rem; }
.pl-fb p, .pl-fb ul { margin: 6px 0 0; color: var(--hv-text-muted); font-size: .9rem; line-height: 1.55; }
.pl-fb summary { display: flex; align-items: center; min-height: 44px; cursor: pointer; color: var(--hv-text); font-size: .9rem; font-weight: 600; }
.pl-sample { white-space: pre-line; }

/* The six filter options keep their 44px touch height without extra space between rows */
@media (pointer: coarse) {
    .st-key-pl_claims [data-testid="stRadio"] [role="radiogroup"] { row-gap: 0; }
}

@media (prefers-reduced-motion: reduce) {
    .pl-claim summary::before, .pl-graph-tech summary::before, .pl-q summary::before { transition: none !important; }
    .st-key-pl_graph, .st-key-pl_graph [data-testid="stPlotlyChart"], .st-key-pl_interview, .pl-feedback { animation: none !important; }
    .st-key-pl_report, .st-key-pl_evidence, .st-key-pl_claims, .pl-loading i { animation: none !important; }
    .pl-facts > div, .pl-signal, .stFormSubmitButton button { transition: none !important; transform: none !important; }
}
</style>
"""
