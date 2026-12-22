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
- `careerlens/session.py`: session state and reset.
- `tests/`: automated tests.
- `.streamlit/config.toml`: app theme + upload limit.

## Notes

Rebuilt from 8 PDF screenshots of a previous Hirevia AI version; this is a functional reconstruction rather than the recovered original source code. Requires internet and a functioning Gemini API key with model access. API usage/quota/cost depend on your Google account.
