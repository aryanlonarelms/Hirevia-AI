# Hirevia AI

**Compare a resume with a job description, inspect the Python code behind a skill claim, and practise explaining it in an interview.**

A resume might say “integrated the Gemini API.” Proof Lab can locate a call to `google.genai.Client()` in a public repository. Hirevia then asks what the call returns and when the app sends its prompt. A candidate can follow the code, practise an answer and decide whether to request feedback.

## Try the workflow

| Step | What to do | What to look for |
| --- | --- | --- |
| Analyze | Upload a text-based resume PDF and paste a job description. | Review matched skills, uncertain evidence, gaps and suggested improvements. |
| Proof Lab | Enter a public GitHub repository URL and analyze selected Python files. | Follow a finding to its file and line. Check whether the code imports a library or uses it. |
| Interview practice | Choose a technology and difficulty. Try an individual question or a five-question mock interview. | Explain the implementation, design choices, debugging and performance tradeoffs. |
| Review | Save, skip or request feedback before saving an answer. | Review the results and download a PDF with scores and practice tips. |

Proof Lab is optional. You can explore a public repository without uploading a resume.

## How the score works

Gemini evaluates each submitted practice answer on technical accuracy, conceptual understanding, clarity and completeness. Each dimension carries up to 10 points. The app adds the marks and divides by the maximum available for the evaluated answers, then rounds the percentage once.

For example, marks of **9, 9, 10 and 7** give 35 out of 40, displayed as **88%**. If the other four questions were skipped, the dashboard shows **1 of 5 evaluated**. Saved answers without feedback and skipped questions carry no marks. A session with no evaluations shows **Unscored**.

Use the score to pick a topic to revisit. AI feedback can be wrong, and the score cannot predict a hiring decision.

## How it works

- **Resume analysis** uses PyMuPDF to extract text. The app sends resume text and job requirements to Gemini and validates the structured response with Pydantic.
- **Repository analysis** reads public GitHub metadata and selected Python files. Static analysis traces supported operations without running the repository's code. The evidence graph links findings to the files reviewed.
- **Question generation** uses local templates tied to detected operations and difficulty. A file reference lets the candidate inspect the evidence.
- **Mock interviews** keep answers in Streamlit session state. The optional browser timer resets for each question. Expiry leaves the answer editable.

The source review covers up to five selected Python files, with a 100,000-byte limit per file and 500,000 bytes in total. An absent finding can reflect limited coverage. Code alone cannot establish who wrote it or how well someone understands it.

## Run locally

The commands below use Python 3.12 and Windows PowerShell. Run them from the repository root in a fresh checkout.

```powershell
py -3.12 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

For AI features, create a local `.streamlit/secrets.toml` file. Replace the placeholder locally and keep this file out of Git.

```toml
GEMINI_API_KEY = "PASTE_YOUR_GEMINI_KEY_HERE"
# Optional: set GEMINI_MODEL to a model available to your account.
```

Start the app and open the local URL shown in the terminal.

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
```

### Run the tests

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -t .
```

### Deploy on Streamlit Community Cloud

Choose the repository, the branch you want to deploy and `app.py` as the entry point. Select the Python version used in your tests. Add the Gemini configuration in **Advanced settings → Secrets**. Check the app's visibility and API usage limits before sharing it.

[Deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

## Data and privacy

| Action | Data sent |
| --- | --- |
| Analyze a resume | Extracted resume text and the job description go to Google Gemini with the analysis instructions. |
| Inspect a repository | The app requests public data from GitHub, including the selected file contents. |
| Evaluate an answer | After consent, Gemini receives the technology, difficulty, question with the location removed, guidance, answer and scoring instructions. |

The evaluation request omits repository details, source files and resume text unless you include them in your own answer. Use fictional inputs for demos and keep credentials out of answers. The mock interview PDF omits answer text and repository details. Use **Clear session** to reset the app. This does not delete downloaded files or change third-party data policies.
