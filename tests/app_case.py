"""Base class that runs the real app.py with Gemini, secrets and GitHub all mocked."""
import unittest
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from careerlens import ai, github_client as gh
from careerlens.models import Analysis, Skill
from tests.fakes import FakeGitHub

APP = str(Path(__file__).resolve().parents[1] / "app.py")
RESUME = "Python developer resume evidence. " * 6
JOB = "Job needs Python, Docker, AWS skills. " * 6


class AppCase(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()
        self.gemini_calls = []
        self.gemini_result = Analysis(summary="s", matched=[Skill(name="Python")])
        self.github = FakeGitHub()
        for target, name, value in ((ai, "analyze_resume", self._gemini), (ai, "get_model_name", lambda: "mock"),
                                    (ai, "get_api_key", lambda: ""), (gh, "_open", self.github)):
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.at = AppTest.from_file(APP, default_timeout=30).run()
        self.assertFalse(self.at.exception)

    def _gemini(self, resume, job):
        self.gemini_calls.append(1)
        if isinstance(self.gemini_result, Exception):
            raise self.gemini_result
        return self.gemini_result

    def button(self, label):
        return next(b for b in self.at.button if label in b.label)

    def markdown(self):
        return " ".join(m.value for m in self.at.markdown)

    def html(self):
        return " ".join(e.proto.body for e in self.at.get("html"))

    def captions(self):
        return " ".join(c.value for c in self.at.caption)

    def results_shown(self):
        return 'class="hv-headline"' in self.markdown()

    def source(self, value):
        self.at.radio[0].set_value(value).run()

    def resume_box(self):
        return next(t for t in self.at.text_area if t.label == "Paste resume text")

    def job_box(self):
        return next(t for t in self.at.text_area if t.label == "Job description")

    def fill(self, resume=RESUME, job=JOB):
        self.source("Paste text")
        self.resume_box().input(resume)
        self.job_box().input(job)
        self.at.checkbox[0].check()
        self.at.run()

    def analyze_resume_match(self):
        self.button("Analyze Match").click().run()

    def analyze_repo(self, url="https://github.com/octo/demo"):
        self.at.text_input[0].input(url)
        self.button("Analyze Repository").click().run()
        self.assertFalse(self.at.exception)
