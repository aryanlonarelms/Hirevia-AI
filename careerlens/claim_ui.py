"""Resume Claim Verification section of Proof Lab. Resume and repository text is escaped.

Nothing here is stored: the comparison is rebuilt from the current resume and the evidence on screen,
so it cannot go stale and there is no resume-derived data to clear.
"""
from html import escape

import streamlit as st

from careerlens import session
from careerlens.claim_models import ClaimResult, ClaimStatus, Excerpt, ResumeSkills, Verification
from careerlens.claim_verification import verify
from careerlens.evidence_models import SourceAnalysis
from careerlens.evidence_ui import finding_rows
from careerlens.proof_models import RepoReport
from careerlens.repo_analyzer import clean
from careerlens.resume_skills import extract_skills
from careerlens.source_fetcher import eligible_files

MAX_SHOWN_FINDINGS = 8
STYLE = {ClaimStatus.IMPLEMENTATION: "is-found", ClaimStatus.IMPORT_ONLY: "is-unknown",
         ClaimStatus.NONE: "is-absent", ClaimStatus.UNABLE: "is-absent is-unable", ClaimStatus.OUTSIDE: "is-outside"}

# Why there is no current evidence to compare with. The keys come from proof_ui and evidence_ui.
_WAITING = {
    "no_repo": "Analyze a public GitHub repository above.",
    "empty_repo": "This repository has no commits, so there is no code to compare.",
    "no_listing": "This repository's file list is too large to process, so no files can be analyzed.",
    "no_python": "This repository has no Python files the analyzer can read. Try one that does.",
    "missing": "Choose files above and click Analyze Source Code.",
    "changed": "The file selection changed. Analyze again, or restore the previous selection, to compare.",
    "error": "Source analysis did not finish, so there is nothing to compare yet.",
}


def _count(number: int, one: str, many: str = "") -> str:
    return f"{number} {one if number == 1 else many or one + 's'}"


def _quote(excerpt: Excerpt) -> str:
    start, end = ("…" if excerpt.clipped_start else ""), ("…" if excerpt.clipped_end else "")
    return f"<blockquote>{start}{escape(excerpt.text)}{end}</blockquote>"


def _claim_card(claim: ClaimResult) -> str:
    skill, findings = claim.skill, claim.findings
    first, *others = skill.excerpts
    label = "What this means and next step"
    if findings:
        files = len({f.path for f in findings})
        label = f"Evidence and next step · {_count(len(findings), 'finding')} in {_count(files, 'file')}"
    more = f'<div class="pl-claim-label">Also in your resume</div>{"".join(map(_quote, others))}' if others else ""
    shown = finding_rows(findings[:MAX_SHOWN_FINDINGS]) if findings else ""
    if len(findings) > MAX_SHOWN_FINDINGS:
        shown += f"<p>{len(findings) - MAX_SHOWN_FINDINGS} more are listed with the source evidence above.</p>"
    return (f'<li class="pl-claim {STYLE[claim.status]}" data-skill="{escape(skill.key)}">'
            f'<div class="pl-claim-head"><strong>{escape(skill.name)}</strong>'
            f'<span class="pl-chip">{escape(claim.status.value)}</span></div>'
            f'<div class="pl-claim-label">From your resume'
            f'{f" · named {skill.count} times" if skill.count > 1 else ""}</div>{_quote(first)}'
            f'<details><summary>{escape(label)}</summary>'
            f'<p>{escape(claim.explanation)}</p>{shown}{more}'
            f'<p class="pl-next"><b>Next step:</b> {escape(claim.next_step)}</p></details></li>')


def _render_waiting(resume: str, skills: ResumeSkills, report, analysis, waiting: str):
    named = ", ".join(s.name for s in skills.claimed)
    if not resume.strip():
        found = "Upload a PDF or paste text at the top of the page."
        message = "Add your resume to compare it with code evidence. No job description or AI analysis is needed."
    else:
        found = f"{_count(len(skills.claimed), 'technology', 'technologies')} recognised: {named}." if named \
            else "No technology names recognised yet."
        message = _WAITING.get(waiting, _WAITING["missing"])
    steps = [("Add your resume", bool(resume.strip()), found),
             ("Analyze a public GitHub repository", report is not None, report.full_name if report else ""),
             ("Run Analyze Source Code", analysis is not None, "")]
    items = "".join(
        f'<li class="{"done" if done else "todo"}"><span aria-hidden="true">{"✓" if done else number}</span>'
        f'<div><strong>{label}</strong><em>{"Done" if done else "Needed"}</em>'
        f'{f"<p>{escape(detail)}</p>" if detail else ""}</div></li>'
        for number, (label, done, detail) in enumerate(steps, 1))
    st.html(f'<div class="pl-empty pl-steps"><p class="pl-waiting">{escape(message)}</p><ol>{items}</ol></div>')


def _render_tiles(verification: Verification):
    tiles = "".join(f'<li class="{STYLE[s]}"><strong>{verification.count(s)}</strong><span>{s.value}</span></li>'
                    for s in ClaimStatus)
    st.html(f'<div class="pl-claim-stats-wrap"><ul class="pl-claim-stats">{tiles}</ul></div>')


def _render_claims(verification: Verification):
    counts = {"All": len(verification.claims), **{s.value: verification.count(s) for s in ClaimStatus}}
    choice = st.radio("Show resume skills by evidence", list(counts), horizontal=True,
                      format_func=lambda v: f"{v} ({counts[v]})", key=session.widget_key("claim_filter"))
    shown = [c for c in verification.claims if choice in ("All", c.status.value)]
    if shown:
        st.html(f'<ul class="pl-claims">{"".join(map(_claim_card, shown))}</ul>')
    else:
        st.caption("No skill from your resume is in this category.")


def _render_unclaimed(verification: Verification):
    st.markdown("#### Detected in the code, not claimed in your resume")
    if not verification.unclaimed:
        st.caption("Nothing else was detected in the analyzed files.")
        return
    items = ""
    for technology in verification.unclaimed:
        first = technology.findings[0]  # sorted so that implementation comes before imports
        style = STYLE[ClaimStatus(technology.category.value)]
        items += (f'<li class="{style}" data-skill="{escape(technology.id)}"><strong>{escape(technology.name)}</strong>'
                  f'<span>{escape(technology.category.value)}</span>'
                  f'<a class="pl-source" href="{escape(first.url)}" target="_blank" rel="noopener noreferrer">'
                  f'{escape(clean(first.path, 300))} · line {first.line} ↗</a></li>')
    st.html(f'<ul class="pl-unclaimed">{items}</ul>')
    st.caption("If you can explain how you used any of these, consider naming them in your resume.")


def _render_negated(skills: ResumeSkills):
    if not skills.negated:
        return
    items = "".join(f"<li><strong>{escape(s.name)}</strong>{_quote(s.excerpts[0])}</li>" for s in skills.negated)
    st.html(f'<div class="pl-negated"><p>Not counted as claims, going by how your resume words them:</p><ul>{items}</ul></div>')


def render_claim_verification(report: RepoReport | None, analysis: SourceAnalysis | None,
                              waiting: str) -> ResumeSkills | None:
    """Called inside the Proof Lab fragment. `analysis` is only the evidence currently on screen.

    Returns the skills read from the current resume, or None when there is no resume.
    """
    with st.container(key="pl_claims"):
        st.subheader("Resume Claim Verification", anchor="claim-verification")
        st.caption("Compares technologies named in your resume with evidence in the analyzed code. It runs inside "
                   "this app: no Gemini call and no extra GitHub request.")
        resume = session.active_resume()  # read from state, so a fragment rerun sees the current text
        skills = extract_skills(resume) if resume.strip() else ResumeSkills()
        current = skills if resume.strip() else None
        if analysis is None or report is None or not resume.strip():
            _render_waiting(resume, skills, report, analysis, waiting)
            return current

        eligible = len(eligible_files(report.tree.python_files))
        named = _count(len(skills.claimed), "technology", "technologies")
        st.html(f'<p class="pl-context">{named} named in your resume, compared with '
                f'<strong>{escape(report.full_name)}</strong> at <code>{analysis.commit_sha[:10]}</code>. '
                f'{analysis.analyzed_count} of {eligible:,} eligible Python file(s) analyzed.</p>')
        if analysis.stopped_early:
            st.warning(f"Partial analysis. {analysis.stopped_early}")
        elif analysis.analyzed_count == 0:
            st.warning("None of the selected files could be analyzed, so no code evidence is available.")
        elif analysis.skipped_count:
            st.warning(f"Partial analysis: {analysis.skipped_count} selected file(s) could not be analyzed.")

        verification = verify(skills, analysis)
        if verification.claims:
            _render_tiles(verification)
            _render_claims(verification)
        else:
            st.html('<div class="pl-empty"><strong>No technology names recognised in your resume</strong>'
                    '<p>Name the languages, libraries and tools you use, for example in a Skills section.</p></div>')
        _render_unclaimed(verification)
        _render_negated(skills)
        st.caption("This compares names in your resume with code in the files you chose. It does not show who wrote "
                   "the code, how skilled or experienced anyone is, or whether a statement is true or false.")
        return current
