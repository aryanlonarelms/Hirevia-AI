import inspect
import time
import unittest

import pymupdf

from careerlens import evidence_rules, resume_skills, skill_catalog
from careerlens.inputs import pdf_to_text
from careerlens.resume_skills import MAX_EXCERPT_CHARS, extract_skills


def claimed(text):
    return {s.key for s in extract_skills(text).claimed}


def negated(text):
    return {s.key for s in extract_skills(text).negated}


def skill(text, key):
    return next(s for s in extract_skills(text).claimed if s.key == key)


class CatalogTests(unittest.TestCase):
    def test_every_analyzer_technology_has_resume_wording(self):
        ids = {t.id for t in evidence_rules.TECHNOLOGIES}
        self.assertEqual(ids - set(skill_catalog._REGISTRY_WORDING), set())
        self.assertEqual({s.key for s in skill_catalog.SKILLS if s.supported}, ids)

    def test_keys_and_names_are_unique(self):
        for attribute in ("key", "name"):
            values = [getattr(s, attribute) for s in skill_catalog.SKILLS]
            self.assertEqual(len(values), len(set(values)), attribute)

    def test_supported_and_unsupported_are_told_apart(self):
        found = {s.key: s.supported for s in extract_skills("Skills: Pandas, Docker, Pytest, React").claimed}
        self.assertEqual(found, {"pandas": True, "docker": False, "pytest": True, "react": False})


class MatchingTests(unittest.TestCase):
    def check(self, cases):
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(claimed(text), expected)

    def test_aliases(self):
        self.check({
            "sklearn": {"sklearn"}, "Scikit-Learn": {"sklearn"}, "scikit learn": {"sklearn"},
            "Fast API": {"fastapi"}, "tensor flow": {"tensorflow"}, "google-generativeai": {"gemini"},
            "Used the Google Gemini API": {"gemini"}, "K8s": {"kubernetes"}, "Postgres": {"postgresql"},
            "Node JS and React JS": {"nodejs", "react"}, "VB.NET": {"dotnet"}, "Sci-kit learn": {"sklearn"},
            "httpx and aiohttp": {"http"}, "SQL Alchemy": {"sqlalchemy"}, "Golang": {"go"},
            "Built RESTful services": {"rest-api"}, "Python3.11, HTML5, CSS3, C++17": {"python", "html", "css", "cpp"},
        })

    def test_capitalisation(self):
        self.check({
            "PYTHON and python and Python": {"python"},
            "SKILLS: PYTHON, FLASK, AWS": {"python", "flask", "aws"},
            "Tools: pandas, requests, flask": {"pandas", "http", "flask"},
            "aws the thing": set(),  # written as a name only in capitals
        })

    def test_names_inside_other_names(self):
        self.check({
            "Built a JavaScript front end": {"javascript"}, "Java Script": {"javascript"},
            "Java and JavaScript": {"java", "javascript"}, "MySQL and NoSQL": {"mysql", "nosql"}, "SQLite3": {"sqlite"},
            "PostgreSQL": {"postgresql"}, "React Native": {"react-native"}, "Ruby on Rails": {"rails"},
            "ASP.NET Core and Node.js": {"dotnet", "nodejs"}, "company.net and the internet": set(),
            "Reactive design; reacted quickly": set(), "scalable pythonic github-like": set(),
        })

    def test_ordinary_words_and_letters(self):
        self.check({
            "Led go-to-market strategy and R&D with C-level leaders.": set(),
            "John R. Smith": set(),
            "Grade: C": set(),
            "I go above and beyond. Excel at teamwork. Spring 2024 intern. Swift response.": set(),
            "Excel at explaining hard Python ideas": {"python"},
            "Go to market with Python tools": {"python"},
            "Expected Spring 2026, Python coursework": {"python"},
            "Software engineer at Gemini": set(),
            "Handled customer requests and complaints.": set(),
            "Erlenmeyer flask preparation in the laboratory.": set(),
            "Interested in distributed systems": set(),
        })

    def test_ambiguous_words_count_in_skill_lists(self):
        self.check({
            "Languages: C, C++, C#, Java": {"c", "cpp", "csharp", "java"},
            "Skills: C/C++, R, Go": {"c", "cpp", "r", "go"},
            "Services written in Go and Python": {"go", "python"},
            "LLMs: OpenAI, Gemini, LangChain": {"openai", "gemini", "langchain"},
            "Java, Spring, Hibernate": {"java", "spring", "hibernate"},
            "Technical Skills\nGo, Rust, Swift\nExperience\nWent to go, rust, swift.": {"go", "rust", "swift"},
            "Skills\n• Python\n• Go\n• R": {"python", "go", "r"},
        })

    def test_two_column_pdf_layouts(self):
        self.check({
            "TECHNICAL SKILLS            SOFT SKILLS\nPython                 Communication\n"
            "Go                     Teamwork\nR                      Leadership": {"python", "go", "r"},
            "Led the team.   Go to market planning": set(),
        })

    def test_long_unbroken_text_stays_quick(self):
        for text in ("a" * 24000, "a-" * 12000, "a." * 12000, "Go, " * 6000, "Skills:" + " " * 23000 + "Go"):
            with self.subTest(start=text[:8]):
                began = time.perf_counter()
                extract_skills(text)
                self.assertLess(time.perf_counter() - began, 1.5)

    def test_links_addresses_and_headers_are_not_skills(self):
        self.check({
            "asha@python.org | github.com/asha/flask-app | https://react.dev | www.docker.com": set(),
            "LinkedIn | GitHub | Portfolio": set(),
            "Tools: Git, GitHub, Docker": {"git", "github", "docker"},
        })

    def test_pdf_artifacts_do_not_hide_names(self):
        self.check({"Used \ufb02ask daily: Flask": {"flask"}, "Matplot\u00adlib and Py\u200bthon": {"matplotlib", "python"}})

    def test_duplicates_are_merged(self):
        found = extract_skills("Python, python3\nPython, python3\nsklearn and Scikit-learn").claimed
        self.assertEqual([(s.key, s.count) for s in found], [("python", 4), ("sklearn", 2)])
        self.assertEqual([e.text for e in found[0].excerpts], ["Python, python3"])

    def test_skills_keep_the_order_of_the_resume(self):
        self.assertEqual([s.key for s in extract_skills("Docker, then Pandas, then AWS").claimed],
                         ["docker", "pandas", "aws"])

    def test_nothing_to_find(self):
        for text in ("", "   \n  ", "I enjoy teamwork and hiking."):
            with self.subTest(text=text):
                self.assertEqual(extract_skills(text).model_dump(), {"claimed": [], "negated": []})


class ExcerptTests(unittest.TestCase):
    def test_excerpts_are_exact_pieces_of_the_resume(self):
        resume = ("Asha Rao\n  Built   dashboards with Pandas   and Streamlit.  \n"
                  + "Led a team that shipped many things over several years " * 5
                  + "and wrote the service in FastAPI for clients " + "across many regions and products " * 5)
        for mention in extract_skills(resume).claimed:
            for excerpt in mention.excerpts:
                with self.subTest(skill=mention.key):
                    self.assertIn(excerpt.text, resume)
                    self.assertIn(mention.name.lower(), excerpt.text.lower())
                    self.assertLessEqual(len(excerpt.text), MAX_EXCERPT_CHARS)

    def test_short_line_is_quoted_whole(self):
        excerpt = skill("Intro\n  Built dashboards with Pandas.  \nOutro", "pandas").excerpts[0]
        self.assertEqual((excerpt.text, excerpt.clipped_start, excerpt.clipped_end),
                         ("Built dashboards with Pandas.", False, False))

    def test_long_line_is_clipped_at_word_boundaries(self):
        resume = "alpha " * 40 + "Pandas " + "omega " * 40
        excerpt = skill(resume, "pandas").excerpts[0]
        self.assertTrue(excerpt.clipped_start and excerpt.clipped_end)
        self.assertEqual(set(excerpt.text.split()), {"alpha", "Pandas", "omega"})

    def test_excerpt_keeps_the_original_characters(self):
        self.assertEqual(skill("Skills: Py\u00adthon", "python").excerpts[0].text, "Skills: Py\u00adthon")


class NegationTests(unittest.TestCase):
    def test_explicit_denials_before_and_after_the_name(self):
        self.assertEqual(negated("Java and SQL are not part of my skill set."), {"java", "sql"})
        self.assertEqual(claimed("Python, Java is not something I know."), {"python"})
        for text in ("I do not know Java.", "I don’t know Java.", "Java is not something I know.",
                     "Java isn't a skill I have.", "Java is not familiar to me."):
            with self.subTest(text=text):
                self.assertEqual((claimed(text), negated(text)), (set(), {"java"}))

    def test_negation_stays_inside_its_list_item(self):
        cases = {
            "Skills: Python, Java (no experience), SQL, Power BI": {"python", "sql", "powerbi"},
            "Java: none, Python: advanced, SQL: intermediate": {"python", "sql"},
            "Python, no experience with Java, proficient in SQL": {"python", "sql"},
            "Built a dashboard in Python, not Java, using Streamlit.": {"python", "streamlit"},
            "Python (no Java), Pandas and NumPy": {"python", "pandas", "numpy"},
            "Skills: Python\n- No experience with Java": {"python"},
            "No experience with Java, SQL is my strongest skill.": {"sql"},
        }
        for text, positive in cases.items():
            with self.subTest(text=text):
                self.assertEqual((claimed(text), negated(text)), (positive, {"java"}))

    def test_keep_real_lists_and_positive_statements(self):
        self.assertEqual(negated("I do not know Java, Kotlin or Python."), {"java", "kotlin", "python"})
        self.assertEqual(claimed("Python is not my only skill. Java is not a problem."), {"python", "java"})
        self.assertEqual(claimed("Not only Python but also JavaScript."), {"python", "javascript"})
        self.assertEqual(claimed("I do not know Java.\nSkills: Java"), {"java"})

    def test_ruled_out_skills_are_not_claims(self):
        cases = {
            "No experience with Java, C++ or Rust.": {"java", "cpp", "rust"},
            "No experience with Java, Kotlin, Swift, Scala, Ruby or PHP": {"java", "kotlin", "swift", "scala", "ruby",
                                                                           "php"},
            "Not familiar with Docker or Kubernetes": {"docker", "kubernetes"},
            "I have no professional experience working with Kubernetes": {"kubernetes"},
            "I have no experience with\nKubernetes": {"kubernetes"},
            "I haven’t yet worked with React": {"react"},
            "I have never used AWS": {"aws"},
            "Never deployed to AWS": {"aws"},
            "Zero experience with Docker": {"docker"},
            "No exposure to Apache Spark": {"spark"},
            "I am not a Java developer": {"java"},
            "No knowledge of Salesforce or Java": {"java"},
            "Planning to learn Docker and Kubernetes": {"docker", "kubernetes"},
            "Neither Kotlin nor Scala": {"kotlin", "scala"},
            "Java (no experience)": {"java"},
            "Docker - none yet": {"docker"},
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual((claimed(text), negated(text)), (set(), expected))

    def test_an_unrelated_no_does_not_cancel_a_claim(self):
        cases = {
            "Not only Python but also Java": {"python", "java"},
            "Not just Python: Django too": {"python", "django"},
            "No-code tools and Django": {"django"},
            "Kept No. 1 rank in Python contests": {"python"},
            "Zero downtime deployments with Docker": {"docker"},
            "No bugs were reported after I rebuilt the whole billing service in Python": {"python"},
            "No prior internship, Python developer": {"python"},
            "No degree, but strong in Python": {"python"},
            "Never missed a deadline shipping Django": {"django"},
            "No certifications\nPython, Pandas": {"python", "pandas"},
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual((claimed(text), negated(text)), (expected, set()))

    def test_negation_applies_to_one_clause(self):
        text = "Without prior React experience I shipped a Django app. I have never used AWS. Python daily."
        self.assertEqual((claimed(text), negated(text)), ({"django", "python"}, {"react", "aws"}))

    def test_a_positive_mention_anywhere_wins(self):
        text = "No experience with Java.\nSkills: Java"
        self.assertEqual((claimed(text), negated(text)), ({"java"}, set()))


class InputTests(unittest.TestCase):
    def test_text_extracted_from_a_pdf(self):
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((72, 72), "Asha Rao, developer in Pune with five years of building web services.")
            page.insert_text((72, 92), "Skills: Python, Flask, SQLite, Docker, JavaScript")
            page.insert_text((72, 112), "I have no experience with Django.")
            data = document.tobytes()
        text, _ = pdf_to_text(data)
        self.assertEqual((claimed(text), negated(text)),
                         ({"python", "flask", "sqlite", "docker", "javascript"}, {"django"}))
        self.assertEqual(skill(text, "flask").excerpts[0].text, "Skills: Python, Flask, SQLite, Docker, JavaScript")

    def test_resume_text_is_never_cached(self):
        source = inspect.getsource(resume_skills)
        for forbidden in ("import streamlit", "cache_data", "cache_resource", "lru_cache", "functools"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
