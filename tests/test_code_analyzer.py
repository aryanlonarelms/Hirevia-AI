import textwrap
import time
import unittest
from unittest.mock import patch

from careerlens import code_analyzer as ca


def analyze(source):
    return ca.analyze_source(textwrap.dedent(source).encode())


def hits(source, tech, kind=None):
    return [h for h in analyze(source)["hits"] if h["tech"] == tech and kind in (None, h["kind"])]


def used(source):
    return {h["tech"] for h in analyze(source)["hits"] if h["kind"] == "use"} - {"python"}


class DetectionTests(unittest.TestCase):
    def test_import_only(self):
        source = "import pandas as pd\nfrom flask import Flask\n"
        self.assertEqual(used(source), set())
        self.assertEqual([h["operation"] for h in hits(source, "pandas")], ["import pandas"])
        self.assertEqual(hits(source, "flask")[0]["kind"], "import")

    def test_annotation_alone_is_not_usage(self):
        self.assertEqual(used("import pandas as pd\ndef f(df: pd.DataFrame): return df\n"), set())

    def test_aliases(self):
        source = """
            import pandas as pd
            import streamlit as st
            import matplotlib.pyplot as plt
            from numpy import array as make
            import plotly.graph_objects
            pd.read_csv("a.csv")
            st.file_uploader("x")
            plt.plot([1])
            make([1])
            plotly.graph_objects.Figure()
        """
        self.assertEqual(used(source), {"pandas", "streamlit", "matplotlib", "numpy", "plotly"})
        self.assertEqual(hits(source, "pandas", "use")[0]["operation"], "pandas.read_csv()")
        self.assertEqual(hits(source, "streamlit", "use")[0]["rule"], "STREAMLIT.CALL")

    def test_instances_annotations_and_self_attributes(self):
        source = """
            from google import genai
            from flask import Flask
            from openai import OpenAI
            import sqlite3, requests
            app = Flask(__name__)
            @app.route("/")
            def home():
                client = genai.Client(api_key=KEY)
                client.models.generate_content(model="m")
            class Bot:
                def __init__(self):
                    self.llm = OpenAI()
                def ask(self):
                    return self.llm.chat.completions.create()
            def db(session: requests.Session):
                with sqlite3.connect("x") as conn:
                    conn.execute("select 1")
                session.get("u")
        """
        operations = {h["operation"] for h in analyze(source)["hits"]}
        for expected in ("flask.Flask.route()", "google.genai.Client.models.generate_content()",
                         "openai.OpenAI.chat.completions.create()", "sqlite3.Connection.execute()",
                         "requests.Session.get()"):
            self.assertIn(expected, operations)

    def test_subclasses_and_bare_decorators(self):
        source = """
            import unittest, pytest
            from pydantic import BaseModel
            from torch import nn
            from django.db import models
            class A(BaseModel): pass
            class B(unittest.TestCase): pass
            class C(nn.Module): pass
            class D(models.Model): pass
            @pytest.fixture
            def thing(): pass
        """
        self.assertEqual(used(source), {"pydantic", "unittest", "pytorch", "django", "pytest"})

    def test_comments_and_strings_are_not_evidence(self):
        source = '''
            """import pandas as pd; pd.read_csv()"""
            # import flask
            x = "from openai import OpenAI; OpenAI()"
            exec("import torch")
        '''
        self.assertEqual({h["tech"] for h in analyze(source)["hits"]}, {"python"})

    def test_false_positives_are_avoided(self):
        cases = {
            "unimported name": "pd.read_csv('a')",
            "rebound alias": "import pandas as pd\npd = load()\npd.read_csv('a')",
            "parameter shadows": "import streamlit as st\ndef f(st): st.write(1)",
            "local class": "class Flask: pass\nFlask().run()",
            "relative import": "from .requests import get\nget('u')",
            "similar name": "import pandas_like as pd\npd.read_csv('a')",
            "conflicting imports": "try:\n    import requests as r\nexcept ImportError:\n    import other as r\nr.get('u')",
            "object of unknown type": "import requests\ndef f(session): session.get('u')",
            "dictionary get": "import requests\nconfig = {}\nconfig.get('u')",
            "reassigned object": "from flask import Flask\napp = Flask(1)\napp = other()\napp.run()",
        }
        for label, source in cases.items():
            with self.subTest(label):
                self.assertEqual(used(source) - {"flask"} if label == "reassigned object" else used(source), set())
        self.assertEqual([h["operation"] for h in hits(cases["reassigned object"], "flask", "use")], ["flask.Flask()"])

    def test_python_constructs(self):
        source = """
            import os
            class Base: pass
            class Child(Base):
                async def go(self) -> int:
                    with open("f") as handle:
                        try:
                            handle.read()
                        except OSError:
                            pass
            @staticmethod
            def test_thing():
                assert True
        """
        operations = {h["operation"] for h in hits(source, "python")}
        for expected in ("Class definition", "Class inheritance", "Async function", "Context manager",
                         "Exception handling", "Decorator", "Test function pattern", "Assert statement",
                         "Type annotations", "Method call", "Function call", "import statement"):
            self.assertIn(expected, operations)

    def test_line_numbers_and_counts(self):
        source = "import pandas as pd\n\n# c\ndata = (pd\n    .read_csv('a'))\npd.read_csv('b')\n"
        imported, call = sorted(ca.analyze_source(source.encode())["hits"],
                                key=lambda h: h["line"] if h["tech"] == "pandas" else 10 ** 6)[:2]
        self.assertEqual((imported["line"], call["line"], call["count"]), (1, 5, 2))


class SafetyTests(unittest.TestCase):
    def test_reassignment_chains_stay_fast(self):
        lines = ["import pandas as pd", "v0 = pd.DataFrame()"]
        lines += [f"v{i} = v{i - 1}\nv{i} = v{i - 1}" for i in range(1, 21)]
        source = "\n".join(lines + ["v20.head()"]).encode()
        started = time.monotonic()
        result = ca.analyze_source(source)
        self.assertLess(time.monotonic() - started, 2)
        self.assertIn("pandas.DataFrame.head()", {h["operation"] for h in result["hits"]})

    def test_many_operations_do_not_hide_a_technology(self):
        source = "import pandas as pd\nimport unittest\n" + "".join(f"pd.f{i}()\n" for i in range(400))
        found = ca.analyze_source((source + "unittest.main()\n").encode())["hits"]
        self.assertEqual(sum(h["tech"] == "pandas" for h in found), ca.MAX_HITS_PER_TECHNOLOGY)
        self.assertIn("unittest.main()", {h["operation"] for h in found})

    def test_empty_and_invalid(self):
        self.assertEqual(ca.analyze_source(b""), {"status": "ok", "hits": []})
        for bad in (b"def (:", b"print 'python 2'", b"x = 1\x00"):
            with self.subTest(bad=bad):
                self.assertEqual(ca.analyze_source(bad)["status"], "syntax_error")

    def test_excessive_complexity(self):
        self.assertIn(ca.analyze_source(b"x=" + b"(" * 5000 + b")" * 5000)["status"], ("too_complex", "syntax_error"))
        with patch.object(ca, "MAX_NODES", 5):
            self.assertEqual(ca.analyze_source(b"a()\nb()\nc()\n")["status"], "too_complex")

    def test_isolated_process_matches_and_never_executes(self):
        source = b"import os\nraise SystemExit(os.system('echo executed'))\n"
        self.assertEqual(ca.analyze_isolated(source), ca.analyze_source(source))

    def test_timeout_kills_the_parser(self):
        with self.assertRaises(ca.AnalysisTimeout):
            ca.analyze_isolated(b"x = 1", timeout=0.0001)

    def test_environment_is_not_inherited(self):
        with patch.object(ca.subprocess, "run") as run:
            run.return_value.returncode, run.return_value.stdout = 0, b'{"status":"ok","hits":[]}'
            with patch.dict(ca.os.environ, {"GEMINI_API_KEY": "secret"}):
                ca.analyze_isolated(b"")
        self.assertLessEqual(set(run.call_args.kwargs["env"]), {"SYSTEMROOT"})
        self.assertIn("-I", run.call_args.args[0])

    def test_crashed_parser_is_reported(self):
        with patch.object(ca.subprocess, "run") as run:
            run.return_value.returncode = -11
            self.assertEqual(ca.analyze_isolated(b"")["status"], "too_complex")


CLIENTS = {
    "requests.Session": "requests.Session",
    "requests.session": "requests.Session",
    "requests.sessions.Session": "requests.Session",
    "httpx.Client": "httpx.Client",
    "httpx.AsyncClient": "httpx.AsyncClient",
    "aiohttp.ClientSession": "aiohttp.ClientSession",
}


def operations(source, tech):
    return {h["operation"] for h in hits(source, tech, "use")}


class HttpClientTests(unittest.TestCase):
    def test_requests_made_through_client_instances(self):
        for constructor, client in CLIENTS.items():
            library = constructor.split(".")[0]
            for body in (f"c = {constructor}()\nc.get('u')", f"{constructor}().get('u')",
                         f"with {constructor}() as c:\n    c.get('u')",
                         f"async def f():\n    async with {constructor}() as c:\n        await c.get('u')"):
                with self.subTest(body=body):
                    self.assertEqual(operations(f"import {library}\n{body}\n", "http"), {f"{client}.get()"})

    def test_imported_names_and_stored_clients(self):
        source = """
            from requests import Session, session
            from httpx import Client
            a, b = 1, 2
            Session().post("u")
            session().put("u")
            class Api:
                def __init__(self):
                    self.client = Client()
                def load(self):
                    return self.client.delete("u")
        """
        self.assertEqual(operations(source, "http"),
                         {"requests.Session.post()", "requests.Session.put()", "httpx.Client.delete()"})

    def test_send_and_options_are_requests_too(self):
        source = "import requests, httpx\ns = requests.Session()\ns.send(p)\ns.options('u')\nhttpx.Client().send(r)\n"
        self.assertEqual(operations(source, "http"),
                         {"requests.Session.send()", "requests.Session.options()", "httpx.Client.send()"})

    def test_building_a_client_is_not_a_request(self):
        for constructor in CLIENTS:
            library = constructor.split(".")[0]
            source = f"import {library}\nc = {constructor}()\nc.close()\nc.headers.get('x')\n"
            with self.subTest(constructor=constructor):
                self.assertEqual({h["operation"] for h in hits(source, "http")}, {f"import {library}"})


class AnnotationTests(unittest.TestCase):
    def test_the_assigned_value_outranks_the_annotation(self):
        for value in ("{}", "None", "build()", "other.thing"):
            source = f"import requests\ns: requests.Session = {value}\ns.get('name')\n"
            with self.subTest(value=value):
                self.assertEqual(used(source), set())
        for annotation in ("requests.Session", "object", "Optional[Thing]"):
            source = f"import requests\ns: {annotation} = requests.Session()\ns.get('u')\n"
            with self.subTest(annotation=annotation):
                self.assertEqual(operations(source, "http"), {"requests.Session.get()"})

    def test_annotated_self_attribute_uses_its_value(self):
        source = """
            from openai import OpenAI
            class A:
                def __init__(self):
                    self.client: OpenAI = {}
                def ask(self):
                    return self.client.get("x")
        """
        self.assertEqual(used(source), set())

    def test_an_annotation_without_a_value_still_describes_the_name(self):
        source = "import requests\ns: requests.Session\ns.get('u')\n"
        self.assertEqual(operations(source, "http"), {"requests.Session.get()"})


class ScopeTests(unittest.TestCase):
    """`pd.read_csv` should be detected exactly when `pd` still means pandas at that point."""

    def calls(self, body):
        return operations("import pandas as pd\n" + textwrap.dedent(body) + "\n", "pandas")

    def test_inner_names_do_not_override_the_import_outside(self):
        for body in ("f = lambda pd: pd", "f = lambda *pd, **kw: pd", "x = [pd for pd in items]",
                     "x = {pd for pd in items}", "x = {pd: 1 for pd in items}", "x = sum(pd for pd in items)",
                     "x = [[pd for pd in row] for row in rows]", "x = [1 for a in items for pd in a]"):
            with self.subTest(body=body):
                self.assertEqual(self.calls(body + "\npd.read_csv('a')"), {"pandas.read_csv()"})

    def test_inner_names_do_apply_inside(self):
        for body in ("f = lambda pd: pd.read_csv('a')", "x = [pd.read_csv() for pd in items]",
                     "x = {pd.read_csv() for pd in items}", "x = {k: pd.read_csv() for pd, k in items}",
                     "x = sum(pd.read_csv() for pd in items)", "x = [1 for pd in items if pd.read_csv()]",
                     "x = [y for pd in items for y in pd.read_csv()]",
                     "x = [[pd.read_csv() for a in b] for pd in items]"):
            with self.subTest(body=body):
                self.assertEqual(self.calls(body), set())

    def test_the_import_stays_visible_inside(self):
        for body in ("f = lambda: pd.read_csv('a')", "f = lambda path: pd.read_csv(path)",
                     "x = [pd.read_csv(p) for p in paths]", "x = {p: pd.read_csv(p) for p in paths}",
                     "x = list(pd.read_csv(p) for p in paths)",
                     "def f(paths):\n    return [pd.read_csv(p) for p in paths]"):
            with self.subTest(body=body):
                self.assertEqual(self.calls(body), {"pandas.read_csv()"})

    def test_first_iterable_and_lambda_defaults_are_evaluated_outside(self):
        for body in ("x = [pd for pd in pd.read_csv('a')]", "x = {pd: 1 for pd in pd.read_csv('a')}",
                     "x = sum(pd for pd in pd.read_csv('a'))", "f = lambda pd=pd.read_csv('a'): pd",
                     "f = lambda *, pd=pd.read_csv('a'): pd"):
            with self.subTest(body=body):
                self.assertEqual(self.calls(body), {"pandas.read_csv()"})

    def test_assignment_expression_binds_outside_the_comprehension(self):
        for body in ("x = [(pd := v) for v in items]", "x = [[(pd := v) for v in row] for row in rows]",
                     "x = [v for v in items if (pd := v)]"):
            with self.subTest(body=body):
                self.assertEqual(self.calls(body + "\npd.read_csv()"), set())
        in_function = """
            def f():
                x = [(pd := v) for v in items]
                pd.read_excel()
            pd.read_csv()
        """
        self.assertEqual(self.calls(in_function), {"pandas.read_csv()"})
        self.assertEqual(self.calls("f = lambda: (pd := 1)\npd.read_csv()"), {"pandas.read_csv()"})

    def test_comprehensions_in_a_class_cannot_see_class_names(self):
        body = """
            class A:
                pd = {}
                inside = [pd.read_csv(p) for p in paths]
                outside = [x for x in pd.read_excel()]
        """
        self.assertEqual(self.calls(body), {"pandas.read_csv()"})

    def test_self_attributes_are_followed_into_lambdas_and_comprehensions(self):
        source = """
            import requests
            class Api:
                def __init__(self):
                    self.s = requests.Session()
                def load(self, urls):
                    sorted(urls, key=lambda u: self.s.head(u))
                    return [self.s.get(u) for u in urls]
                def other(self, things):
                    return [self.s.post("u") for self in things]
        """
        self.assertEqual(operations(source, "http"), {"requests.Session.get()", "requests.Session.head()"})


if __name__ == "__main__":
    unittest.main()
