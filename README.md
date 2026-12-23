# Hirevia AI 🎯

**Smarter Resumes. Better Opportunities.**

A Streamlit application using Google Gemini to compare a resume with a job description, identify evidence-backed matches, suggest improvements, visualize skill coverage, and export reports.

## Features

- Upload PDF (Streamlit upload limit 100 MB) or paste resume text.
- Gemini-powered classification: matched, uncertain, not demonstrated.
- Evidence-backed skill cards and requirements-by-category charts.
- Career strengths, suggested edits and learning roadmap.
- Download PDF, Markdown or JSON report.
- Black / beige / crimson branding, branded sidebar and progress tracker.
- Privacy consent; uploads processed in memory without persistent resume storage.
- Proof Lab (optional): facts about a public GitHub repository, read through the GitHub REST API without a token. No code is cloned, run or sent to Gemini, and no skill is scored. It can also inspect up to five Python files (100 KB each) with the `ast` module to show which technologies are actually imported or used, with links to the exact lines. Unauthenticated limit: 60 requests per hour per IP address (four per new repository, plus one per analyzed file).
- Resume Claim Verification (optional, inside Proof Lab): compares the technologies named in your resume with that source evidence. No job description or AI analysis needed.

> **Important:** A 100 MB uploader setting is not a guarantee that a 100 MB PDF can be analyzed. This starter app supports text-based PDFs of at most 30 pages and 24,000 extracted resume characters, with a 12,000-character job description limit. Scanned PDFs need OCR. Coverage = matched requirements / all requirements, not an official ATS score or hiring probability. AI may be wrong; verify output.

## Start on Windows (PowerShell)

```powershell
cd D:\projects\Hirevia_AI
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Open `.streamlit/secrets.toml` and replace the placeholder with a **new private Gemini key** from [Google AI Studio](https://aistudio.google.com/app/apikey). Do not post it in chats or commit it to GitHub.

```powershell
python -m streamlit run app.py
```

App opens at http://localhost:8501 (local machine only).

## Resume Claim Verification

1. Upload a resume PDF or paste its text.
2. In Proof Lab, analyze a public GitHub repository.
3. Click **Analyze Source Code** on the files you want checked.

Each technology named in the resume is shown with an exact excerpt and one of five results:

| Result | Meaning |
| --- | --- |
| Implementation detected | A use was traced in the analyzed files. Links point to the commit and line. |
| Import only | Imported, but no use was traced. |
| No evidence in analyzed files | Neither imported nor used there. Files that were not selected might. |
| Unable to analyze | The selected files could not be read, or a local module shadows the library name. |
| Outside analyzer coverage | The analyzer has no rule for it (for example Docker, React, SQL or REST). This says nothing either way. |

Technologies detected in the code but not claimed in the resume are listed separately.

**What it does not tell you.** Code in a repository does not show who wrote it, how proficient or experienced someone is, or whether a resume is truthful. There are no scores or confidence percentages.

**Privacy.** The comparison runs inside the app. It makes no Gemini call and no extra GitHub request, and nothing derived from the resume is stored or cached.

**How skills are recognised.** Fixed text matching, not AI, against the names and aliases in `careerlens/skill_catalog.py`:

- Words that are also ordinary English, names or letters (Go, R, C, Spring, Excel, Swift and others) count only as an item in a skills list.
- Links and email addresses are ignored.
- Skills clearly ruled out or only planned ("no experience with Java", "want to learn Kubernetes") are listed as not counted. This is pattern-based, so unusual wording can be missed; check the excerpts.
- Only English wording is understood, and a skill not in the catalog is not reported at all.

## Interactive Evidence Graph

After **Analyze Source Code**, turn on **Show evidence graph** in Proof Lab. Technologies are on the left and analyzed files on the right.

- A solid green line means a use was traced in that file; a dashed amber line means it is only imported there.
- Choose a technology (from the list or by selecting its point) to focus on it, and filter by evidence type.
- **Connections as a list** gives the same information for keyboard and screen reader use, with paths, line numbers, explanations and commit-pinned links.
- A resume is optional. ◆ marks a technology your resume names; a resume mention never creates a line.

Lines come only from analyzer findings in the selected files. The graph says nothing about who wrote the code or how skilled anyone is. It makes no Gemini call and no extra GitHub request.

## Interview Defense

After **Analyze Source Code**, turn on **Show interview practice** in Proof Lab, pick a technology and a difficulty, and click **Generate questions**.

- Up to five questions, one each on concepts, implementation, design, debugging and optimization.
- Each shows why it was asked, a link to the line at the analyzed commit, and expandable discussion points.
- Only technologies with a traced use are offered; imports alone produce no questions. Ones your resume names are listed first. A resume is optional.
- Changing the repository, files, evidence, resume, technology or difficulty hides the questions.

Questions come from hand-written templates in `careerlens/question_bank.py`, not AI, so the same choices give the same questions. Generating them sends nothing anywhere, and nothing assumes you wrote the code.

### Answer evaluation (optional, uses Gemini)

Pick a question, write up to 2,000 characters, tick the consent box and click **Evaluate my answer**.

- Gemini marks technical accuracy, conceptual understanding, clarity and completeness from 0 to 10. The overall percentage is calculated in the app with equal weights.
- You also get feedback, strengths, missing concepts, corrections, a sample answer and a follow-up question.
- **Sent:** the technology, difficulty, question (with the file and line replaced), its guidance, your answer and fixed scoring instructions. The screen shows this text before you send it. Library call names found in the code are part of the question, and anything you type is sent as written.
- **Not added:** source code, file paths, repository address, resume or job description.
- One request per click, with no automatic retries, and an 8-second wait between requests. The request uses `store=False`; review Google's data-handling terms as well.
- Individual practice keeps the latest submission in this browser session. **Clear session** removes it.

### Mock interview

In Interview Defense, select **Mock interview**, choose an optional time target and click **Start mock interview**.
Work through five questions one at a time. The timer is a reminder. It never submits, skips or locks an answer.
**Save & next** keeps your answer in this session. Leave the answer blank to skip. You can review saved answers
after the last question. Skipped or unevaluated answers have no score.

The dashboard shows how many questions were evaluated out of the full interview. The practice score uses
all four raw marks from each evaluated answer, weighted equally, and rounds the final percentage once
(half up). With no evaluations, the score is **Unscored**. A measured zero is displayed as **0%**.
Practice tips use the marks and the first skipped or saved question. They describe this session only.

**Download interview report (PDF)** creates a one-page summary in memory with the topic, difficulty,
question categories, statuses, marks and suggested exercises. It omits answer text, free-form model feedback,
repository details and resume data. The dashboard and PDF use no extra API calls.

Each question starts with consent off. **Evaluate my answer** sends only that question's practice payload
as described above. Navigation, timing, review and restart make no GitHub or Gemini requests.
Changing modes, difficulty, technology, resume or evidence, hiding practice, discarding the mock or clearing
the session removes mock progress. This feature does not write answers to disk.

Scores are AI-generated practice feedback, not a hiring recommendation, and can be wrong.

## Tests

```powershell
python -m unittest discover -s tests -t .
```

Gemini and GitHub are mocked, so no key or network is needed.

## Upload to GitHub and share

`.gitignore` excludes `secrets.toml`, `.venv/`, and local private files. Check `git status` before every push. If a key was already committed, revoke/rotate the key; simply removing it from the latest commit is not enough.

Deploy using [Streamlit Community Cloud](https://share.streamlit.io/), choose `app.py` as main file, and add `GEMINI_API_KEY = "..."` to the app's private Secrets settings. Your deployed URL is publicly accessible (subject to platform limits). Don't include secrets in screenshots.

## Files

- `app.py`: Streamlit page and session lifecycle.
- `careerlens/ai.py`: Gemini integration and validated output.
- `careerlens/models.py`: Pydantic data model.
- `careerlens/inputs.py`: PDF extraction and input validation.
- `careerlens/metrics.py`, `charts.py`: coverage and charts.
- `careerlens/report.py`: PDF, Markdown, JSON reports.
- `careerlens/styles.py`, `sidebar.py`, `ui.py`, `progress.py`: interface.
- `careerlens/github_client.py`, `repo_analyzer.py`, `proof_models.py`, `proof_ui.py`, `proof_styles.py`: Proof Lab.
- `careerlens/source_fetcher.py`, `code_analyzer.py`, `evidence_rules.py`, `source_intelligence.py`, `evidence_models.py`, `evidence_ui.py`: source code evidence.
- `careerlens/skill_catalog.py`, `resume_skills.py`, `claim_verification.py`, `claim_models.py`, `claim_ui.py`: resume claim verification.
- `careerlens/graph_data.py`, `graph_ui.py`: interactive evidence graph.
- `careerlens/question_bank.py`, `interview_questions.py`, `interview_ui.py`: interview practice.
- `careerlens/answer_models.py`, `answer_evaluation.py`, `answer_ui.py`: AI feedback on an answer.
- `careerlens/session.py`: session state and reset.
- `tests/`: automated tests.
- `.streamlit/config.toml`: app theme + upload limit.

## Notes

Rebuilt from 8 PDF screenshots of a previous Hirevia AI version; this is a functional reconstruction rather than the recovered original source code. Requires internet and a functioning Gemini API key with model access. API usage/quota/cost depend on your Google account.
