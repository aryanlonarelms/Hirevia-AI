"""Interview Defense: question generation on its own, then inside the real app with GitHub mocked."""
import re
import unittest

from careerlens import evidence_rules, question_bank
from careerlens.evidence_models import Category, Finding, SourceAnalysis, TechnologyResult
from careerlens.interview_questions import generate_questions, practice_technologies
from careerlens.resume_skills import extract_skills
from tests.app_case import AppCase
from tests.fakes import SHA, source_routes

IMPL, IMPORT = Category.IMPLEMENTATION, Category.IMPORT_ONLY


def finding(operation, line=1, category=IMPL, rule="PANDAS.CALL", path="app.py"):
    return Finding(technology="x", category=category, path=path, line=line, operation=operation, explanation="e",
                   url=f"https://github.com/o/r/blob/{SHA}/{path}#L{line}", rule_id=rule)


def technology(tech_id, *findings):
    return TechnologyResult(id=tech_id, name=tech_id.title(), findings=list(findings),
                            category=IMPL if any(f.category is IMPL for f in findings) else IMPORT)


PANDAS = technology("pandas", finding("import pandas", 1, IMPORT), finding("pandas.read_csv()", 3),
                    finding("pandas.merge()", 9))
NUMPY = technology("numpy", finding("import numpy", 2, IMPORT))
PYTHON = technology("python", finding("Function call", 1, rule="PY.CALL"),
                    finding("Exception handling", 5, rule="PY.EXCEPT"))


class GenerationTests(unittest.TestCase):
    def test_every_supported_technology_has_material(self):
        self.assertEqual(set(question_bank.TOPICS), {t.id for t in evidence_rules.TECHNOLOGIES} - {"python"})

    def test_five_distinct_questions_one_per_category(self):
        for level in question_bank.LEVELS:
            with self.subTest(level=level):
                questions = generate_questions(PANDAS, level)
                self.assertEqual([q.category for q in questions], list(question_bank.CATEGORIES))
                self.assertEqual(len({q.text for q in questions}), 5)
                self.assertEqual({q.level for q in questions}, {level})
                self.assertTrue(all("{" not in q.text + q.why for q in questions))
        texts = [tuple(q.text for q in generate_questions(PANDAS, level)) for level in question_bank.LEVELS]
        self.assertEqual(len(set(texts)), 3)
        self.assertEqual(generate_questions(PANDAS, "Advanced"), generate_questions(PANDAS, "Advanced"))

    def test_questions_point_only_at_implementation_lines(self):
        questions = generate_questions(PANDAS, "Beginner")
        self.assertEqual({q.line for q in questions}, {3, 9})
        for q in questions:
            self.assertEqual(q.url, f"https://github.com/o/r/blob/{SHA}/app.py#L{q.line}")
            self.assertNotIn("import pandas", q.text + q.why)
        self.assertIn("calls pandas.read_csv()", questions[0].text)
        self.assertIn("Delimiter", questions[0].guidance[0])
        self.assertEqual(generate_questions(NUMPY, "Beginner"), [])

    def test_no_wording_assumes_authorship(self):
        for tech in (PANDAS, PYTHON):
            for level in question_bank.LEVELS:
                for q in generate_questions(tech, level):
                    self.assertNotRegex(q.text + q.why, r"(?i)\b(you wrote|your code|you built|did you)\b")

    def test_streamlit_questions_follow_the_two_traced_calls(self):
        tech = technology("streamlit", finding("streamlit.set_page_config()", 7, rule="STREAMLIT.CALL"),
                          finding("streamlit.markdown()", 16, rule="STREAMLIT.CALL"))
        first, second, *_ = generate_questions(tech, "Intermediate", extract_skills("Skills: Streamlit"))
        for q, line, operation, keyword in ((first, 7, "set_page_config", "layout"),
                                            (second, 16, "markdown", "unsafe_allow_html")):
            self.assertIn(operation, q.text)
            self.assertIn(f"app.py, line {line}", q.text)
            self.assertIn(keyword, " ".join(q.guidance))
            self.assertNotIn("cache_data", " ".join(q.guidance))
            self.assertIn("Your resume names Streamlit", q.why)
            self.assertTrue(q.url.endswith(f"/app.py#L{line}"))

    def test_streamlit_call_material_works_in_any_position_and_level(self):
        for name in ("set_page_config", "markdown"):
            tech = technology("streamlit", finding(f"streamlit.{name}()", rule="STREAMLIT.CALL"))
            for level in question_bank.LEVELS:
                with self.subTest(name=name, level=level):
                    questions = generate_questions(tech, level)
                    self.assertEqual(len({q.text for q in questions}), 5)
                    self.assertEqual([q.category for q in questions], list(question_bank.CATEGORIES))
                    for q in questions:
                        self.assertIn(name, q.text)
                        self.assertNotIn("{", q.text)
                        self.assertGreaterEqual(len(q.guidance), 3)
                    self.assertTrue(questions[3].text.startswith("Suppose "))

    def test_streamlit_material_is_scoped_to_exact_calls(self):
        for operation in ("streamlit.write()", "streamlit.other.markdown()"):
            tech = technology("streamlit", finding(operation, rule="STREAMLIT.CALL"))
            q = generate_questions(tech, "Intermediate")[0]
            self.assertIn(operation, q.text)
            self.assertNotIn("unsafe_allow_html", " ".join(q.guidance))
            self.assertNotIn("page_title", " ".join(q.guidance))

    def test_generic_questions_keep_the_operation_when_the_location_is_hidden(self):
        for operation in ("streamlit.button()", "streamlit.text_input()"):
            tech = technology("streamlit", finding(operation, 731, rule="STREAMLIT.CALL", path="private_report.py"))
            for level in question_bank.LEVELS:
                for q in generate_questions(tech, level, extract_skills("Skills: Streamlit")):
                    with self.subTest(operation=operation, level=level, category=q.category):
                        self.assertIn(operation, q.text)
                        self.assertIn(operation, q.shareable)
                        self.assertNotRegex(q.shareable, r"private_report|731|github\.com|Your resume")

    def test_gemini_client_exercises_separate_setup_from_requests(self):
        operation = "google.genai.Client()"
        tech = technology("gemini", finding(operation, 731, rule="GEMINI.CALL", path="private_report.py"))
        prompts = set()
        for level in question_bank.LEVELS:
            questions = generate_questions(tech, level)
            self.assertEqual([q.category for q in questions], list(question_bank.CATEGORIES))
            self.assertIn("configured client", questions[0].guidance[0])
            self.assertIn("later call", questions[0].guidance[0])
            for q in questions:
                prompts.add(q.text)
                self.assertIn("private_report.py, line 731", q.text)
                self.assertIn(operation, q.shareable)
                self.assertNotRegex(q.shareable, r"private_report|731|github\.com")
                self.assertEqual(len(q.guidance), 4)
        self.assertEqual(len(prompts), 15)

    def test_gemini_request_keeps_its_own_guidance(self):
        tech = technology("gemini", finding("google.genai.models.generate_content()", rule="GEMINI.CALL"))
        q = generate_questions(tech, "Beginner")[0]
        self.assertIn("Validate the reply", q.guidance[0])
        self.assertNotIn("configured client", " ".join(q.guidance))

    def test_streamlit_fragment_guidance(self):
        tech = technology("streamlit", finding("decorator @streamlit.fragment", rule="STREAMLIT.DECORATOR"))
        hints = generate_questions(tech, "Beginner")[0].guidance
        self.assertIn("fragment", hints[0].lower())
        self.assertNotIn("on each interaction", " ".join(hints))

    def test_get_hint_does_not_assume_the_requests_library(self):
        for operation in ("httpx.get()", "httpx.Client.get()", "aiohttp.ClientSession.get()", "requests.get()"):
            with self.subTest(operation=operation):
                tech = technology("http", finding(operation, rule="HTTP.CALL"))
                question = generate_questions(tech, "Beginner")[0]
                self.assertIn(operation, question.text)
                self.assertIn("timeout", question.guidance[0].lower())
                self.assertNotIn("no timeout", question.guidance[0].lower())

    def test_debugging_prompts_are_hypothetical(self):
        for level in question_bank.LEVELS:
            with self.subTest(level=level):
                question = next(q for q in generate_questions(PANDAS, level) if q.category == "Debugging")
                self.assertTrue(question.text.startswith("Suppose "))

    def test_python_is_asked_about_constructs_before_plain_calls(self):
        first = generate_questions(PYTHON, "Intermediate")[0]
        self.assertIn("handles exceptions", first.text)
        self.assertEqual(first.line, 5)

    def test_resume_named_technologies_come_first(self):
        other = technology("flask", finding("flask.Flask()", 2, rule="FLASK.CALL"))
        analysis = SourceAnalysis(commit_sha=SHA, selected=["app.py"], files=[],
                                  technologies=[PYTHON, other, NUMPY, PANDAS])
        order = lambda text: [t.id for t in practice_technologies(analysis, extract_skills(text) if text else None)]
        self.assertEqual(order(""), ["flask", "pandas", "python"])
        self.assertEqual(order("Skills: Pandas, NumPy"), ["pandas", "flask", "python"])

    def test_resume_wording_in_the_reason(self):
        def why(text):
            return generate_questions(PANDAS, "Beginner", extract_skills(text) if text else None)[0].why

        self.assertNotIn("resume", why(""))
        self.assertIn("Your resume names Pandas", why("Skills: Pandas"))
        self.assertIn("does not name Pandas", why("Skills: Docker"))
        self.assertIn("does not claim Pandas", why("I have no experience with Pandas."))


FILES = {"app.py": b"import pandas as pd\nimport numpy\nimport streamlit as st\npd.read_csv('x')\nst.write(1)\n",
         "helper.py": b"x = 1\n"}


class InterviewAppTests(AppCase):
    def setUp(self):
        super().setUp()
        self.github.routes = source_routes(FILES)
        self.analyze_repo()

    def analyze_source(self):
        self.button("Analyze Source Code").click().run()
        self.assertFalse(self.at.exception)

    def show(self):
        next(t for t in self.at.toggle if t.label == "Show interview practice").set_value(True).run()

    def widget(self, kind, label):
        return next(w for w in getattr(self.at, kind) if w.label == label)

    def generate(self):
        self.button("Generate questions").click().run()
        self.assertFalse(self.at.exception)

    def questions(self):
        return re.findall(r'<p class="pl-q-text"><b>Q\d\.</b> ([^<]+)</p>', self.html())

    def ready(self):
        self.analyze_source()
        self.show()
        self.generate()
        self.assertEqual(len(self.questions()), 5)

    def paste(self, text):
        self.source("Paste text")
        self.resume_box().input(text).run()

    def test_optional_and_generated_only_on_request(self):
        self.analyze_source()
        self.assertFalse(any(b.label == "Generate questions" for b in self.at.button))
        self.show()
        self.assertEqual(self.questions(), [])
        self.assertTrue(any("No questions for Numpy" in c.value or "No questions for NumPy" in c.value
                            for c in self.at.caption))
        self.assertNotIn("numpy", [o.lower() for o in self.widget("selectbox", "Technology to practise").options])

    def test_no_resume_needed_and_no_extra_requests(self):
        self.analyze_source()
        requests = len(self.github.requests)
        self.show()
        self.generate()
        self.assertEqual(len(self.questions()), 5)
        self.assertIn(f"https://github.com/octo/demo/blob/{SHA}/app.py#L", self.html())
        self.assertEqual((len(self.github.requests), self.gemini_calls), (requests, []))

    def test_changing_technology_or_level_hides_old_questions(self):
        self.ready()
        self.widget("radio", "Difficulty").set_value("Advanced").run()
        self.assertEqual(self.questions(), [])
        self.generate()
        self.assertEqual(self.html().count(">Advanced</span>"), 5)
        self.widget("selectbox", "Technology to practise").select("streamlit").run()
        self.assertEqual(self.questions(), [])

    def test_resume_change_hides_questions_and_reorders(self):
        self.ready()
        self.paste("Skills: Streamlit")
        self.assertEqual(self.questions(), [])
        self.assertEqual(self.widget("selectbox", "Technology to practise").options[0], "Streamlit ◆ in your resume")
        self.widget("selectbox", "Technology to practise").select("streamlit").run()
        self.generate()
        self.assertIn("Your resume names Streamlit", self.html())

    def test_file_selection_and_new_evidence_hide_questions(self):
        self.ready()
        self.at.multiselect[0].set_value(["app.py"]).run()
        self.assertEqual(self.questions(), [])
        self.assertIn("questions are hidden", self.html())
        self.analyze_source()
        self.assertEqual(self.questions(), [])

    def test_another_repository_and_clear_session(self):
        self.ready()
        self.github.routes = source_routes({"main.py": b"import pandas\n"}, full_name="Octo/Other")
        self.analyze_repo("github.com/octo/other")
        self.assertEqual(self.questions(), [])
        self.analyze_source()
        self.assertIn("No implementation evidence", self.html())
        self.button("Clear session").click().run()
        self.assertIsNone(self.at.session_state["interview_request"])
        self.assertFalse(self.widget("toggle", "Show interview practice").value)


if __name__ == "__main__":
    unittest.main()
