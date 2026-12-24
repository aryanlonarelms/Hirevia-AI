"""Resume Claim Verification inside the real app, with Gemini and GitHub mocked."""
import re
import unittest

from careerlens import session
from tests.app_case import AppCase, JOB
from tests.fakes import SHA, git_sha, http_error, source_routes

FILES = {"app.py": b"import pandas as pd\nimport numpy\nimport requests\npd.read_csv('x')\nrequests.get('u')\n",
         "helper.py": b"import streamlit as st\nst.write(1)\n"}
RESUME = ("Asha Rao, developer. Built reporting tools for a retail team over four years.\n"
          "Skills: Pandas, NumPy, Django, Docker\n"
          "I have no experience with Flask.")


class ClaimAppTests(AppCase):
    def setUp(self):
        super().setUp()
        self.github.routes = source_routes(FILES)

    def paste(self, text=RESUME):
        self.source("Paste text")
        self.resume_box().input(text).run()
        self.assertFalse(self.at.exception)

    def analyze_source(self):
        self.button("Analyze Source Code").click().run()
        self.assertFalse(self.at.exception)

    def ready(self, text=RESUME):
        self.paste(text)
        self.analyze_repo()
        self.analyze_source()

    def claims(self):
        """skill key -> status shown on its card."""
        return dict(re.findall(r'<li class="pl-claim [^"]*" data-skill="([^"]+)">.*?class="pl-chip">([^<]+)<',
                               self.html()))

    def tiles(self):
        return {label: int(value) for value, label in
                re.findall(r"<strong>(\d+)</strong><span>([^<]+)</span></li>", self.html())}

    def unclaimed(self):
        block = re.search(r'<ul class="pl-unclaimed">.*?</ul>', self.html())
        return set(re.findall(r'data-skill="([^"]+)"', block.group())) if block else set()

    def waiting(self):
        found = re.search(r'<p class="pl-waiting">([^<]+)</p>', self.html())
        return found.group(1) if found else ""

    # ---- empty states ----

    def test_empty_states_guide_each_step(self):
        self.assertIn("Resume Claim Verification", [s.value for s in self.at.subheader])
        self.assertIn("Add your resume", self.waiting())
        self.analyze_repo()
        self.analyze_source()
        self.assertIn("Add your resume", self.waiting())
        self.assertEqual(self.claims(), {})

    def test_resume_without_repository_or_analysis(self):
        self.paste()
        self.assertIn("Analyze a public GitHub repository", self.waiting())
        self.assertIn("4 technologies recognised: Pandas, NumPy, Django, Docker.", self.html())
        self.analyze_repo()
        self.assertIn("click Analyze Source Code", self.waiting())
        self.assertEqual(self.claims(), {})

    def test_repository_without_python_files(self):
        self.github.routes = source_routes({"index.js": b"1\n"})
        self.paste()
        self.analyze_repo()
        self.assertIn("no Python files", self.waiting())

    def test_resume_naming_no_technology(self):
        self.ready("I enjoy working with people and keeping projects on time.")
        self.assertIn("No technology names recognised in your resume", self.html())
        self.assertIn("pandas", self.unclaimed())

    # ---- the comparison ----

    def test_comparison_needs_no_job_or_analysis(self):
        self.ready()
        self.assertEqual(self.claims(), {"pandas": "Implementation detected", "numpy": "Import only",
                                         "django": "No evidence in analyzed files",
                                         "docker": "Outside analyzer coverage"})
        self.assertEqual(self.tiles(), {"Implementation detected": 1, "Import only": 1,
                                        "No evidence in analyzed files": 1, "Unable to analyze": 0,
                                        "Outside analyzer coverage": 1})
        self.assertEqual(self.unclaimed(), {"python", "streamlit", "http"})
        page = self.html()
        self.assertIn("<blockquote>Skills: Pandas, NumPy, Django, Docker</blockquote>", page)
        self.assertIn(f'href="https://github.com/octo/demo/blob/{SHA}/app.py#L4"', page)
        self.assertIn("Not counted as claims, going by how your resume words them", page)
        self.assertEqual((self.job_box().value, self.gemini_calls), ("", []))

    def test_pdf_resume_text_is_compared(self):
        self.at.session_state["pdf_text"] = "Skills: Streamlit and Docker"
        self.at.session_state["pdf_hash"] = "x"
        self.at.run()
        self.analyze_repo()
        self.analyze_source()
        self.assertEqual(self.claims(), {"streamlit": "Implementation detected", "docker": "Outside analyzer coverage"})

    def test_job_description_skills_are_never_resume_claims(self):
        self.paste("Skills: Pandas and nothing else worth naming here at all.")
        self.job_box().input("Required: Streamlit, Kubernetes, Django and Terraform. " * 3).run()
        self.analyze_repo()
        self.analyze_source()
        self.assertEqual(set(self.claims()), {"pandas"})
        self.assertIn("1 technology named in your resume", self.html())

    def test_filter(self):
        self.ready()
        self.at.radio(key="claim_filter_0").set_value("Import only").run()
        self.assertEqual(set(self.claims()), {"numpy"})
        self.at.radio(key="claim_filter_0").set_value("Unable to analyze").run()
        self.assertEqual(self.claims(), {})
        self.assertTrue(any("No skill from your resume" in c.value for c in self.at.caption))

    def test_resume_text_is_escaped(self):
        self.ready("Skills: <img src=x onerror=alert(1)> Pandas <script>x</script>")
        self.assertNotIn("<script>", self.html())
        self.assertNotIn("<img src", self.html())
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", self.html())

    # ---- never stale ----

    def test_replacing_the_resume_replaces_the_comparison(self):
        self.ready()
        self.resume_box().input("Skills: Streamlit").run()
        self.assertEqual(set(self.claims()), {"streamlit"})
        self.assertNotIn("Django, Docker", self.html())
        self.resume_box().input("").run()
        self.assertIn("Add your resume", self.waiting())
        self.assertEqual(self.claims(), {})

    def test_switching_resume_source_switches_the_comparison(self):
        self.ready()
        self.source("Upload PDF")  # no PDF yet, so there is no active resume
        self.assertEqual(self.claims(), {})
        self.assertIn("Add your resume", self.waiting())
        self.source("Paste text")
        self.assertIn("pandas", self.claims())

    def test_changing_the_file_selection_hides_the_comparison(self):
        self.ready()
        self.at.multiselect[0].set_value(["helper.py"]).run()
        self.assertEqual((self.claims(), self.tiles(), self.unclaimed()), ({}, {}, set()))
        self.assertIn("selection changed", self.waiting())
        self.at.multiselect[0].set_value(["helper.py", "app.py"]).run()
        self.assertEqual(self.claims()["pandas"], "Implementation detected")

    def test_analyzing_other_files_updates_the_comparison(self):
        self.ready()
        self.at.multiselect[0].set_value(["helper.py"]).run()
        self.analyze_source()
        self.assertEqual(self.claims()["pandas"], "No evidence in analyzed files")

    def test_replacing_the_repository(self):
        self.ready()
        self.github.routes = source_routes({"main.py": b"import django\ndjango.setup()\n"}, full_name="Octo/Other")
        self.analyze_repo("github.com/octo/other")
        self.assertEqual(self.claims(), {})
        self.assertIn("click Analyze Source Code", self.waiting())
        self.analyze_source()
        self.assertEqual((self.claims()["pandas"], self.claims()["django"]),
                         ("No evidence in analyzed files", "Implementation detected"))
        self.assertIn("Octo/Other", re.search(r'<p class="pl-context">.*?</p>', self.html()).group())

    def test_a_new_commit_hides_the_comparison(self):
        self.ready()
        report = self.at.session_state["proof_report"]
        self.at.session_state["proof_report"] = report.model_copy(update={"latest_commit_sha": "c" * 40})
        self.at.run()
        self.assertEqual(self.claims(), {})
        self.assertIn("click Analyze Source Code", self.waiting())

    def test_a_failed_repository_leaves_no_comparison(self):
        self.ready()
        self.github.routes = {"": http_error(404)}
        self.analyze_repo("github.com/octo/missing")
        self.assertEqual(self.claims(), {})
        self.assertIn("Analyze a public GitHub repository", self.waiting())

    def test_clear_session(self):
        self.ready()
        self.at.radio(key="claim_filter_0").set_value("Import only").run()
        self.button("Clear session").click().run()
        self.assertEqual((self.claims(), self.tiles()), ({}, {}))
        self.assertNotIn("Asha", self.html())
        self.assertNotIn("Django", self.html())
        self.assertIn("Add your resume", self.waiting())

    def test_nothing_about_the_resume_is_stored_or_shared(self):
        self.ready()
        for key in set(session.DEFAULTS) - {"pasted_text", "pdf_text"}:  # the resume itself, held as before
            with self.subTest(key=key):
                self.assertNotIn("Docker", repr(self.at.session_state[key]))
        other = type(self)("test_clear_session")  # a second visitor in the same server process
        other.setUp()
        self.addCleanup(other.doCleanups)
        other.ready("Skills: Kubernetes")
        self.assertEqual(set(other.claims()), {"kubernetes"})
        self.assertNotIn("Asha", other.html())

    # ---- incomplete analysis ----

    def test_partial_analysis_is_flagged(self):
        self.github.routes["/git/blobs"][git_sha(FILES["helper.py"])] = http_error(429, {"retry-after": "60"})
        self.ready("Skills: Streamlit, Pandas")
        self.assertEqual(sum("Partial analysis" in w.value for w in self.at.warning), 2)  # source and claims
        self.assertEqual(self.claims(), {"pandas": "Implementation detected",
                                         "streamlit": "No evidence in analyzed files"})
        self.assertIn("could not be analyzed, so there may be more", self.html())

    def test_failed_analysis_is_unable(self):
        for content in FILES.values():
            self.github.routes["/git/blobs"][git_sha(content)] = http_error(500)
        self.ready()
        self.assertEqual({k: v for k, v in self.claims().items() if k != "docker"},
                         dict.fromkeys(("pandas", "numpy", "django"), "Unable to analyze"))
        self.assertTrue(any("no code evidence is available" in w.value for w in self.at.warning))

    # ---- existing behaviour and cost ----

    def test_comparing_costs_no_requests_and_no_gemini_calls(self):
        self.ready()
        requests = len(self.github.requests)
        self.resume_box().input("Skills: Streamlit, NumPy").run()
        self.at.radio(key="claim_filter_0").set_value("Import only").run()
        self.resume_box().input(RESUME).run()
        self.assertEqual((len(self.github.requests), self.gemini_calls), (requests, []))

    def test_match_results_are_unchanged(self):
        self.fill(RESUME, JOB)
        self.analyze_resume_match()
        headline = re.search(r'class="hv-headline">([^<]+)<', self.markdown()).group(1)
        analysis = self.at.session_state["analysis"].model_dump()
        self.analyze_repo()
        self.analyze_source()
        self.at.radio(key="claim_filter_0").set_value("Import only").run()
        self.assertIn(headline, self.markdown())
        self.assertEqual(self.at.session_state["analysis"].model_dump(), analysis)
        self.assertEqual(len(self.gemini_calls), 1)


if __name__ == "__main__":
    unittest.main()
