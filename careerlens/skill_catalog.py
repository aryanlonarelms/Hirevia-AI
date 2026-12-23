"""How resumes name technologies. Standard library only.

Technologies the source analyzer can check come from evidence_rules.TECHNOLOGIES; this module only adds the
wording a resume might use for them. Everything in OUTSIDE is reported as outside analyzer coverage.

any_case  counts wherever it appears, in any capitalisation.
exact     counts wherever it appears, only as written (the ALL CAPS form counts inside a skills list).
weak      is also an ordinary word, a name or a single letter, so it counts only as an item in a skills list.

To add a skill, add one row. A technology added to the analyzer also needs its wording in _REGISTRY_WORDING.
"""
from typing import NamedTuple

from careerlens import evidence_rules


class SkillSpec(NamedTuple):
    key: str
    name: str
    supported: bool = False
    any_case: tuple = ()
    exact: tuple = ()
    weak: tuple = ()
    unless_followed_by: str = ""  # regex that cancels a weak match


def _wording(any_case="", exact="", weak="", unless_followed_by=""):
    """Aliases are separated by "|"."""
    split = lambda text: tuple(text.split("|")) if text else ()  # noqa: E731
    return dict(any_case=split(any_case), exact=split(exact), weak=split(weak), unless_followed_by=unless_followed_by)


# Keys are ids in evidence_rules.TECHNOLOGIES.
_REGISTRY_WORDING = {
    "python": _wording("python"),
    "pandas": _wording("pandas"),
    "numpy": _wording("numpy"),
    "matplotlib": _wording("matplotlib"),
    "plotly": _wording("plotly"),
    "streamlit": _wording("streamlit"),
    "flask": _wording(exact="Flask", weak="flask"),
    "fastapi": _wording("fastapi|fast api"),
    "django": _wording("django"),
    "sklearn": _wording("scikit-learn|scikit learn|sci-kit learn|sklearn"),
    "tensorflow": _wording("tensorflow|tensor flow"),
    "pytorch": _wording("pytorch"),
    "gemini": _wording("google gemini|gemini api|gemini pro|gemini flash|google-genai|google-generativeai|"
                       "google.generativeai|google generative ai", weak="Gemini"),
    "openai": _wording("openai|openai api"),
    "pydantic": _wording("pydantic"),
    "sqlite": _wording("sqlite"),
    "sqlalchemy": _wording("sqlalchemy|sql alchemy"),
    "http": _wording("http requests|requests library|requests module|http client|http clients|httpx|aiohttp",
                     weak="Requests|requests"),
    "unittest": _wording("unittest"),
    "pytest": _wording("pytest"),
    "pymupdf": _wording("pymupdf"),
}


def _other(key, name, any_case="", **wording):
    return SkillSpec(key, name, False, **_wording(any_case, **wording))


_SEASON = r"\s*(?:['’]?\d{2,4}\b|(?i:semester|term|quarter|session|break|intern(?:ship)?)\b)"

OUTSIDE = (
    # Languages
    _other("java", "Java", "java"),
    _other("javascript", "JavaScript", "javascript|java script|ecmascript", weak="JS"),
    _other("typescript", "TypeScript", "typescript"),
    _other("c", "C", "c programming|c language|embedded c", weak="C"),
    _other("cpp", "C++", "c++|cpp"),
    _other("csharp", "C#", "c#|c sharp"),
    _other("go", "Go", "golang", weak="Go"),
    _other("rust", "Rust", "rustlang|rust programming", weak="Rust"),
    _other("kotlin", "Kotlin", "kotlin"),
    _other("swift", "Swift", "swiftui", weak="Swift"),
    _other("php", "PHP", "php"),
    _other("ruby", "Ruby", weak="Ruby"),
    _other("rails", "Ruby on Rails", "ruby on rails"),
    _other("r", "R", "rstudio|r programming|r language", weak="R"),
    _other("scala", "Scala", "scala"),
    _other("matlab", "MATLAB", "matlab"),
    _other("dart", "Dart", weak="Dart"),
    _other("flutter", "Flutter", exact="Flutter"),
    _other("solidity", "Solidity", exact="Solidity"),
    _other("bash", "Bash", "bash scripting|shell scripting", exact="Bash"),
    _other("powershell", "PowerShell", "powershell"),
    _other("sql", "SQL", "sql"),
    _other("html", "HTML", "html"),
    _other("css", "CSS", "css"),
    _other("sass", "Sass", "scss", weak="Sass"),
    # Web and APIs
    _other("react", "React", "react.js|reactjs|react js", exact="React"),
    _other("react-native", "React Native", "react native"),
    _other("nextjs", "Next.js", "next.js|nextjs|next js"),
    _other("angular", "Angular", "angularjs", exact="Angular"),
    _other("vue", "Vue.js", "vue.js|vuejs|vue js", exact="Vue"),
    _other("svelte", "Svelte", "svelte"),
    _other("nodejs", "Node.js", "node.js|nodejs|node js", weak="Node"),
    _other("express", "Express", "express.js|expressjs|express js", weak="Express"),
    _other("spring", "Spring", "spring boot|springboot|spring framework|spring mvc", weak="Spring",
           unless_followed_by=_SEASON),
    _other("dotnet", ".NET", ".net|.net core|asp.net|vb.net|dotnet"),
    _other("laravel", "Laravel", "laravel"),
    _other("jquery", "jQuery", "jquery"),
    _other("bootstrap", "Bootstrap", weak="Bootstrap"),
    _other("tailwind", "Tailwind CSS", "tailwind|tailwind css|tailwindcss"),
    _other("rest-api", "REST APIs", "rest api|rest apis|restful|restful api|restful apis|rest services|"
                                    "restful services"),
    _other("graphql", "GraphQL", "graphql"),
    _other("redux", "Redux", "redux"),
    _other("hibernate", "Hibernate", weak="Hibernate"),
    _other("android", "Android", "android"),
    _other("ios", "iOS", exact="iOS"),
    # Data stores and pipelines
    _other("mysql", "MySQL", "mysql"),
    _other("postgresql", "PostgreSQL", "postgresql|postgres"),
    _other("sql-server", "SQL Server", "sql server|mssql"),
    _other("oracle", "Oracle Database", "oracle database|oracle db|pl/sql", weak="Oracle"),
    _other("mongodb", "MongoDB", "mongodb", weak="Mongo"),
    _other("redis", "Redis", "redis"),
    _other("cassandra", "Cassandra", "apache cassandra", weak="Cassandra"),
    _other("elasticsearch", "Elasticsearch", "elasticsearch|elastic search"),
    _other("firebase", "Firebase", "firebase"),
    _other("snowflake", "Snowflake", weak="Snowflake"),
    _other("bigquery", "BigQuery", "bigquery"),
    _other("nosql", "NoSQL", "nosql"),
    _other("supabase", "Supabase", "supabase"),
    _other("databricks", "Databricks", "databricks"),
    _other("spark", "Apache Spark", "apache spark|pyspark|spark sql", weak="Spark"),
    _other("hadoop", "Hadoop", "hadoop"),
    _other("kafka", "Apache Kafka", "apache kafka", weak="Kafka"),
    _other("airflow", "Apache Airflow", "apache airflow", exact="Airflow"),
    # Machine learning
    _other("keras", "Keras", "keras"),
    _other("seaborn", "Seaborn", "seaborn"),
    _other("scipy", "SciPy", "scipy"),
    _other("xgboost", "XGBoost", "xgboost"),
    _other("lightgbm", "LightGBM", "lightgbm"),
    _other("opencv", "OpenCV", "opencv"),
    _other("nltk", "NLTK", "nltk"),
    _other("spacy", "spaCy", "spacy"),
    _other("huggingface", "Hugging Face", "hugging face|huggingface"),
    _other("langchain", "LangChain", "langchain"),
    _other("llamaindex", "LlamaIndex", "llamaindex"),
    _other("faiss", "FAISS", "faiss"),
    _other("mlflow", "MLflow", "mlflow"),
    _other("jupyter", "Jupyter", "jupyter|jupyter notebook|jupyter notebooks"),
    # Cloud, delivery and tools
    _other("docker", "Docker", "docker"),
    _other("kubernetes", "Kubernetes", "kubernetes|k8s"),
    _other("aws", "AWS", "amazon web services", exact="AWS"),
    _other("azure", "Azure", "microsoft azure", exact="Azure"),
    _other("gcp", "Google Cloud", "google cloud|google cloud platform", exact="GCP"),
    _other("terraform", "Terraform", "terraform"),
    _other("ansible", "Ansible", "ansible"),
    _other("jenkins", "Jenkins", weak="Jenkins"),
    _other("github-actions", "GitHub Actions", "github actions"),
    _other("ci-cd", "CI/CD", "ci/cd|ci-cd|cicd"),
    _other("git", "Git", exact="Git", weak="git"),
    _other("github", "GitHub", weak="GitHub"),  # weak: resume headers carry a "GitHub" link
    _other("gitlab", "GitLab", weak="GitLab"),
    _other("linux", "Linux", "linux"),
    _other("nginx", "Nginx", "nginx"),
    _other("rabbitmq", "RabbitMQ", "rabbitmq"),
    _other("celery", "Celery", weak="Celery"),
    _other("selenium", "Selenium", "selenium"),
    _other("beautifulsoup", "BeautifulSoup", "beautifulsoup|beautiful soup"),
    _other("postman", "Postman", exact="Postman"),
    _other("figma", "Figma", "figma"),
    _other("tableau", "Tableau", exact="Tableau"),
    _other("powerbi", "Power BI", "power bi|power-bi|powerbi"),
    _other("excel", "Microsoft Excel", "microsoft excel|ms excel|ms-excel|advanced excel", weak="Excel"),
    _other("jira", "Jira", "jira"),
    _other("heroku", "Heroku", "heroku"),
    _other("vercel", "Vercel", "vercel"),
    _other("unity", "Unity", weak="Unity"),
    _other("arduino", "Arduino", "arduino"),
    _other("verilog", "Verilog", "verilog"),
)

SKILLS = tuple(SkillSpec(t.id, t.name, True, **_REGISTRY_WORDING.get(t.id, _wording(exact=t.name)))
               for t in evidence_rules.TECHNOLOGIES) + OUTSIDE
