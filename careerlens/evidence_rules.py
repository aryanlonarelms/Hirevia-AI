"""Technology detection rules. Standard library only: the isolated parser imports this.

To add a technology, add one row to TECHNOLOGIES.

imports: module names that count as "importing" the technology.
calls:   fully qualified call names that count as "using" it. "x.*" matches anything under x.
         Names are compared after aliases are resolved, so `pd.read_csv` is `pandas.read_csv`.
"""
from typing import NamedTuple


class Technology(NamedTuple):
    id: str
    name: str
    imports: tuple
    calls: tuple


def _same(tech_id, name, *modules):
    """A library where any call into its namespace is a call to its API."""
    return Technology(tech_id, name, modules, tuple(f"{m}.*" for m in modules))


_VERBS = "get post put patch delete head options request"


def _verbs(prefix, verbs=_VERBS):
    """Calls that send an HTTP request. Building a client is deliberately not one of them."""
    return tuple(f"{prefix}.{verb}" for verb in verbs.split())


TECHNOLOGIES = (
    Technology("python", "Python", (), ()),  # detected from language constructs
    _same("pandas", "Pandas", "pandas"),
    _same("numpy", "NumPy", "numpy"),
    _same("matplotlib", "Matplotlib", "matplotlib"),
    _same("plotly", "Plotly", "plotly"),
    _same("streamlit", "Streamlit", "streamlit"),
    _same("flask", "Flask", "flask"),
    _same("fastapi", "FastAPI", "fastapi"),
    _same("django", "Django", "django"),
    _same("sklearn", "Scikit-learn", "sklearn"),
    _same("tensorflow", "TensorFlow", "tensorflow"),
    _same("pytorch", "PyTorch", "torch"),
    _same("gemini", "Google Gemini API", "google.genai", "google.generativeai"),
    _same("openai", "OpenAI API", "openai"),
    _same("pydantic", "Pydantic", "pydantic"),
    _same("sqlite", "SQLite", "sqlite3"),
    _same("sqlalchemy", "SQLAlchemy", "sqlalchemy"),
    # Named for what can be verified: static analysis cannot tell whether an endpoint is RESTful.
    Technology("http", "HTTP requests", ("requests", "httpx", "aiohttp", "urllib.request"),
               _verbs("requests") + _verbs("requests.Session", f"{_VERBS} send") + _verbs("httpx", f"{_VERBS} stream")
               + _verbs("httpx.Client", f"{_VERBS} stream send") + _verbs("httpx.AsyncClient", f"{_VERBS} stream send")
               + _verbs("aiohttp.ClientSession") + ("urllib.request.urlopen",)),
    _same("unittest", "Unittest", "unittest"),
    _same("pytest", "Pytest", "pytest"),
    _same("pymupdf", "PyMuPDF", "fitz", "pymupdf"),
)

# Calls whose result is an object we can follow (classes, recognised by a capital letter, need no entry).
RETURN_TYPES = {
    **{f"pandas.{f}": "pandas.DataFrame" for f in ("read_csv", "read_excel", "read_json", "read_sql",
                                                   "read_parquet", "concat", "merge")},
    "sqlite3.connect": "sqlite3.Connection",
    "sqlite3.Connection.cursor": "sqlite3.Cursor",
    "sqlalchemy.create_engine": "sqlalchemy.Engine",
    "sqlalchemy.orm.sessionmaker": "sqlalchemy.orm.sessionmaker",
    "fitz.open": "fitz.Document",
    "pymupdf.open": "pymupdf.Document",
    # HTTP clients, so that requests made through an instance are followed.
    "requests.Session": "requests.Session",
    "requests.session": "requests.Session",
    "requests.sessions.Session": "requests.Session",
    "httpx.Client": "httpx.Client",
    "httpx.AsyncClient": "httpx.AsyncClient",
    "aiohttp.ClientSession": "aiohttp.ClientSession",
}


def matches(qualified: str, patterns: tuple) -> bool:
    return any(qualified.startswith(p[:-1]) if p.endswith(".*") else qualified == p for p in patterns)


def imported_technologies(module: str):
    """Technologies that importing `module` refers to."""
    return [t for t in TECHNOLOGIES if any(module == m or module.startswith(m + ".") for m in t.imports)]


def used_technologies(qualified: str):
    return [t for t in TECHNOLOGIES if matches(qualified, t.calls)]
