"""Present the same session summary on screen and in a local PDF download."""
from html import escape

import streamlit as st

from careerlens.interview_pdf import interview_pdf
from careerlens.interview_summary import Summary

STYLE = """
<style>
.hv-mock {color:var(--hv-text,#f8f4f6); background:var(--hv-surface-2,#242023);
  border:1px solid var(--hv-border,#41373b); border-radius:16px; padding:clamp(16px,3vw,26px);
  overflow-wrap:anywhere; line-height:1.45}
.hv-mock .hm-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));
  gap:22px 32px; align-items:center}
.hv-mock .hm-label {font-weight:650; font-size:.77rem; letter-spacing:.08em; text-transform:uppercase;
  color:var(--hv-text-muted,#d6ccd2)}
.hv-mock .hm-value {display:flex; align-items:center; flex-wrap:wrap; gap:8px 16px; margin:5px 0}
.hv-mock .hm-value strong {font-size:2.35rem; line-height:1.2; letter-spacing:-.035em}
.hv-mock .hm-value span {border:1px solid var(--hv-border-strong,#736468); padding:4px 10px;
  border-radius:30px; font-size:.85rem}
.hv-mock .hm-note {font-size:.9rem; color:var(--hv-text-muted,#d6ccd2)}
.hv-mock .hm-row {display:flex; justify-content:space-between; gap:8px; font-size:.9rem; margin:6px 0 4px}
.hv-mock .hm-row b {white-space:nowrap; font-variant-numeric:tabular-nums}
.hv-mock .hm-track {height:6px; border-radius:6px; background:#50454a; overflow:hidden}
.hv-mock .hm-track i {display:block; height:100%; background:#f05872; border-radius:6px}
.hv-mock .hm-coach {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));
  margin-top:20px; padding-top:18px; gap:18px; border-top:1px solid var(--hv-border,#4b4046)}
.hv-mock .hm-coach b {font-size:.94rem; display:block; margin-bottom:5px}
</style>
"""


def dashboard_html(summary: Summary) -> str:
    bars = "".join(
        f'<div class="hm-row"><span>{escape(label)}</span><b>{value:.1f} / 10</b></div>'
        f'<div class="hm-track" aria-hidden="true"><i style="width:{value * 10:.2f}%"></i></div>'
        for label, value in summary.averages)
    tips = "".join(
        f'<div><b>{escape(title)}</b><div class="hm-note">{escape(detail)}</div></div>'
        for title, detail in summary.highlights)
    return (
        STYLE + '<section class="hv-mock" aria-label="Mock interview performance">'
        '<div class="hm-grid"><div><div class="hm-label">Practice score</div>'
        f'<div class="hm-value"><strong>{summary.score_text}</strong><span>{summary.coverage}</span></div>'
        f'<div class="hm-note">{escape(summary.note)}</div></div>'
        + (f'<div>{bars}</div>' if bars else "") +
        f'</div><div class="hm-coach">{tips}</div></section>')


def render_dashboard(summary: Summary, run_id: str):
    st.html(dashboard_html(summary))
    st.caption("AI feedback can be wrong. The PDF includes scores and practice tips. "
               "Your answer text and repository details stay out of the report.")
    try:
        data = interview_pdf(summary)
    except Exception:
        st.warning("The PDF could not be generated. You can still review the interview below.")
        return
    st.download_button("Download interview report (PDF)", data=data, mime="application/pdf",
                       file_name="Hirevia-Interview-Report.pdf", key=f"mock_pdf_{run_id}",
                       on_click="ignore", width="stretch")
