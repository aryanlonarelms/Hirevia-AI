# Hirevia AI

**Compare a resume with a job description, inspect the Python code behind a skill claim, and practise explaining it in an interview.**

[Open Hirevia AI](https://hirevia-ai.streamlit.app/) · [Run locally](#run-locally) · [Data and privacy](#data-and-privacy)

## Sample walkthrough

A fictional junior analyst built a dashboard in Streamlit. The job asks for Power BI. Hirevia matches four of six requirements and flags Power BI as a gap. The 67% measures how many requirements the resume covers.

![Resume report showing four matches, no uncertain results and two gaps, Power BI and Azure.](docs/screenshots/hirevia-match.jpg)

<details>
<summary>Trace the Streamlit claim to a Python file</summary>

In Proof Lab, we used [Hirevia's own repository](https://github.com/aryanlonarelms/Hirevia-AI) as a public example. The solid line from Streamlit to `app.py` shows where the analyzer found Streamlit in use. The graph cannot establish who wrote the code.

![Evidence graph connecting Streamlit to app.py, Python to four files and Unittest to a test file.](docs/screenshots/hirevia-evidence.jpg)

</details>

<details>
<summary>Practise explaining the code in a mock interview</summary>

The first question links to `app.py`, line 7. It asks how `streamlit.set_page_config()` affects the browser tab and page layout. Expand **Answer guidance** to see what to check in the code.

![First of five Streamlit questions with guidance on the page title, icon, layout and sidebar.](docs/screenshots/hirevia-interview.jpg)

</details>

## Try the workflow

| Step | What to do | What to look for |
| --- | --- | --- |
| Analyze | Upload a text-based resume PDF or paste resume text, then add a job description. | Review matched skills, uncertain evidence, gaps and suggested improvements. |
| Proof Lab | Enter a public GitHub repository URL and analyze selected Python files. | Follow a finding to its file and line. Check whether the code imports a library or uses it. |
| Interview practice | Choose a technology and difficulty. Try an individual question or a five-question mock interview. | Explain the implementation, design choices, debugging and performance tradeoffs. |
| Review | Save, skip or request feedback before saving an answer. | Review the results and download a PDF with scores and practice tips. |

Proof Lab is optional. You can explore a public repository without uploading a resume.

## How the interview score works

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
