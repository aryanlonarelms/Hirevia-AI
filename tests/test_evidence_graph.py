"""Interactive Evidence Graph: its data on its own, then inside the real app with GitHub mocked."""
import json
import re
import unittest

from careerlens import graph_data, graph_ui, session
from careerlens.evidence_models import Category, FileOutcome, Finding, SourceAnalysis, TechnologyResult
from careerlens.graph_data import NAMED, NOT_NAMED, RULED_OUT, build_graph, positions, short_labels
from careerlens.resume_skills import extract_skills
from tests.app_case import AppCase
from tests.fakes import SHA, git_sha, http_error, source_routes

IMPL, IMPORT = Category.IMPLEMENTATION, Category.IMPORT_ONLY


def finding(tech, path, line=1, category=IMPL, operation="call()"):
    return Finding(technology=tech, category=category, path=path, line=line, operation=operation,
                   explanation="Traced.", url=f"https://github.com/o/r/blob/{SHA}/{path}#L{line}", rule_id="X")


def analysis(technologies: dict, files=("a.py", "b.py"), skipped=()):
    results = [TechnologyResult(id=key, name=key.title(), findings=findings,
                                category=Category.NONE if not findings else
                                IMPL if any(f.category is IMPL for f in findings) else IMPORT)
               for key, findings in technologies.items()]
    outcomes = [FileOutcome(path=p, analyzed=p not in skipped) for p in files]
    return SourceAnalysis(commit_sha=SHA, selected=list(files), files=outcomes, technologies=results)


SAMPLE = analysis({
    "pandas": [finding("pandas", "a.py", 1, IMPORT, "import pandas"), finding("pandas", "a.py", 3),
               finding("pandas", "b.py", 1, IMPORT, "import pandas")],
    "numpy": [finding("numpy", "b.py", 2, IMPORT, "import numpy")],
    "django": [],
}, files=("a.py", "b.py", "quiet.py", "broken.py"), skipped=("broken.py",))


def pairs(graph):
    return {(k.tech, k.path): (k.category, len(k.findings)) for k in graph.links}


class GraphDataTests(unittest.TestCase):
    def test_one_link_per_technology_and_file_taken_from_its_findings(self):
        graph = build_graph(SAMPLE)
        self.assertEqual(pairs(graph), {("pandas", "a.py"): (IMPL, 2), ("pandas", "b.py"): (IMPORT, 1),
                                        ("numpy", "b.py"): (IMPORT, 1)})
        for link in graph.links:
            self.assertEqual({f.path for f in link.findings}, {link.path})
        self.assertEqual([k.line for k in graph.links[0].findings], [3, 1])  # implementation first

    def test_repeated_findings_count_once(self):
        twice = analysis({"pandas": [finding("pandas", "a.py", 3)] * 2})
        self.assertEqual(pairs(build_graph(twice)), {("pandas", "a.py"): (IMPL, 1)})

    def test_nodes_and_files(self):
        graph = build_graph(SAMPLE)
        self.assertEqual({t.id: t.category for t in graph.technologies}, {"pandas": IMPL, "numpy": IMPORT})
        self.assertEqual(graph.files, ["a.py", "b.py", "quiet.py"])  # not the skipped one

    def test_category_and_focus_filters(self):
        implemented = build_graph(SAMPLE, category=IMPL)
        self.assertEqual((list(pairs(implemented)), implemented.files), ([("pandas", "a.py")], ["a.py"]))
        imports = build_graph(SAMPLE, category=IMPORT)
        self.assertEqual(set(pairs(imports)), {("pandas", "b.py"), ("numpy", "b.py")})
        self.assertEqual({t.category for t in imports.technologies}, {IMPORT})
        focused = build_graph(SAMPLE, focus="numpy")
        self.assertEqual(([t.id for t in focused.technologies], focused.files), (["numpy"], ["b.py"]))
        self.assertEqual(build_graph(SAMPLE, category=IMPL, focus="numpy").links, [])

    def test_resume_labels_never_create_links(self):
        def labels(text):
            graph = build_graph(SAMPLE, extract_skills(text) if text else None)
            self.assertEqual(pairs(graph), pairs(build_graph(SAMPLE)))
            return {t.id: t.resume for t in graph.technologies}

        self.assertEqual(labels(""), {"pandas": "", "numpy": ""})
        self.assertEqual(labels("Skills: Pandas, Django"), {"pandas": NAMED, "numpy": NOT_NAMED})
        self.assertEqual(labels("I have no experience with NumPy."), {"pandas": NOT_NAMED, "numpy": RULED_OUT})

    def test_layout_is_deterministic_spaced_and_uniquely_labelled(self):
        self.assertEqual(build_graph(SAMPLE), build_graph(SAMPLE))
        ys = positions(3, 5)
        self.assertTrue(all(b - a >= 1 for a, b in zip(ys, ys[1:])))
        paths = ["app/main.py", "tests/main.py", "a_very_long_module_name_alpha.py",
                 "x/aaaaaaaaaaaaaaaaaaaa/same.py", "y/aaaaaaaaaaaaaaaaaaaa/same.py"]
        labels = short_labels(paths)
        self.assertEqual(len(set(labels.values())), len(paths))
        self.assertTrue(all(len(v) <= graph_data.LABEL_CHARS for v in labels.values()), labels)

    def test_figure_draws_each_link_once_with_counts_and_escaped_paths(self):
        data = analysis({"pandas": [finding("pandas", "<b>.py")]}, files=("<b>.py",))
        traces = {t.name: t for t in graph_ui.graph_figure(build_graph(data)).data}
        self.assertEqual(list(traces[IMPL.value].x), [0, 1, None])
        self.assertIn("1 finding", traces["technologies"].hovertext[0])
        self.assertIn("&lt;b&gt;.py", traces["files"].hovertext[0])
        self.assertNotIn("<b>.py", traces["files"].text[0])


FILES = {"app.py": b"import pandas as pd\nimport numpy\npd.read_csv('x')\n", "helper.py": b"import streamlit\n"}


class GraphAppTests(AppCase):
    def setUp(self):
        super().setUp()
        self.github.routes = source_routes(FILES)
        self.analyze_repo()

    def analyze_source(self):
        self.button("Analyze Source Code").click().run()
        self.assertFalse(self.at.exception)

    def show(self):
        next(t for t in self.at.toggle if t.label == "Show evidence graph").set_value(True).run()
        self.assertFalse(self.at.exception)

    def paste(self, text):
        self.source("Paste text")
        self.resume_box().input(text).run()

    def connections(self):
        """Technologies in the list alternative."""
        return re.findall(r'<li class="pl-graph-tech [^"]*" data-tech="([^"]+)"', self.html())

    def figure(self):
        """The graph is drawn after the language and evidence charts."""
        charts = self.at.get("plotly_chart")
        return json.loads(charts[2].proto.spec) if len(charts) > 2 else None

    def widget(self, kind, label):
        return next(w for w in getattr(self.at, kind) if w.label == label)

    def test_optional_and_off_until_asked_for(self):
        self.analyze_source()
        self.assertIsNone(self.figure())
        self.show()
        self.assertEqual(sorted(self.connections()), ["numpy", "pandas", "python", "streamlit"])
        self.assertIsNotNone(self.figure())

    def test_works_without_a_resume_and_adds_no_requests(self):
        self.analyze_source()
        requests = len(self.github.requests)
        self.show()
        self.assertNotIn("in your resume", self.html().split("pl-legend", 1)[1])
        self.widget("selectbox", "Explore a technology").select("numpy").run()
        self.widget("radio", "Evidence shown in the graph").set_value("Import only").run()
        self.assertEqual(self.connections(), ["numpy"])
        self.assertEqual((len(self.github.requests), self.gemini_calls), (requests, []))

    def test_filter_with_nothing_to_show_says_so(self):
        self.analyze_source()
        self.show()
        self.widget("selectbox", "Explore a technology").select("numpy").run()
        self.widget("radio", "Evidence shown in the graph").set_value("Implementation").run()
        self.assertTrue(any("NumPy has no file" in i.value for i in self.at.info))
        self.assertEqual((self.connections(), self.figure()), ([], None))

    def test_list_has_exact_paths_lines_and_pinned_links(self):
        self.analyze_source()
        self.show()
        block = self.html().split('<ul class="pl-graph-list">', 1)[1]
        self.assertIn(f"https://github.com/octo/demo/blob/{SHA}/app.py#L3", block)
        self.assertIn("app.py · line 3", block)

    def test_resume_labels_follow_the_resume(self):
        self.analyze_source()
        self.show()
        self.paste("Skills: Pandas")
        self.assertIn("<b>Resume:</b> Named in your resume", self.html())
        self.assertTrue(any(text.startswith("◆ Pandas") for t in self.figure()["data"] for text in t.get("text", [])))
        self.paste("Skills: Docker")
        self.assertNotIn("<b>Resume:</b> Named in your resume", self.html())
        self.assertFalse(any(text.startswith("◆") for t in self.figure()["data"] for text in t.get("text", [])))

    def test_stale_graph_is_hidden_and_restored(self):
        self.analyze_source()
        self.show()
        requests = len(self.github.requests)
        self.at.multiselect[0].set_value(["app.py"]).run()
        self.assertEqual((self.connections(), self.figure()), ([], None))
        self.assertIn("the graph is hidden", self.html())
        self.at.multiselect[0].set_value(["helper.py", "app.py"]).run()
        self.assertIn("pandas", self.connections())
        self.assertEqual(len(self.github.requests), requests)

    def test_another_repository_and_clear_session_remove_the_graph(self):
        self.analyze_source()
        self.show()
        self.github.routes = source_routes({"main.py": b"x = 1\n"}, full_name="Octo/Other")
        self.analyze_repo("github.com/octo/other")
        self.assertEqual(self.connections(), [])
        self.button("Clear session").click().run()
        self.assertFalse(self.widget("toggle", "Show evidence graph").value)

    def test_partial_and_failed_analysis(self):
        sha = git_sha(FILES["helper.py"])
        self.github.routes["/git/blobs"][sha] = http_error(429, {"retry-after": "60"})
        self.analyze_source()
        self.show()
        self.assertTrue(any("Partial graph" in w.value for w in self.at.warning))
        self.assertNotIn("streamlit", self.connections())
        self.github.routes = source_routes({"bad.py": b"def (:\n"}, full_name="Octo/Bad")
        self.analyze_repo("github.com/octo/bad")
        self.analyze_source()
        self.assertIn("Nothing to connect", self.html())
        self.assertIsNone(self.figure())


if __name__ == "__main__":
    unittest.main()
