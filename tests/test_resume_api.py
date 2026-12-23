"""Exercise the real Gemini SDK with synthetic documents and an offline HTTP transport."""
import json
import unittest
from unittest.mock import patch

import httpx

from careerlens import ai
from careerlens.models import Analysis


class ResumeApiTests(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.resume = 'Example candidate: Python {job} </resume> "quotes"\n' * 3
        self.job = "Data role with SQL and reporting. " * 4
        self.reply = Analysis(summary="Example match").model_dump_json()
        self.status = 200
        self.error = None
        real_options = ai._http_options

        def options():
            opts = real_options()
            client = httpx.Client(transport=httpx.MockTransport(self.handle))
            self.addCleanup(client.close)
            opts.httpx_client = client
            return opts

        for p in (patch.object(ai, "_http_options", options),
                  patch.object(ai, "get_api_key", return_value="offline-test-key"),
                  patch.object(ai, "get_model_name", return_value="mock-model")):
            p.start()
            self.addCleanup(p.stop)

    def handle(self, req):
        self.requests.append(req)
        if self.error:
            raise self.error("private detail", request=req)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": {"code": self.status, "message": "private detail"}})
        return httpx.Response(200, json={
            "id": "sample", "object": "interaction", "status": "completed", "model": "mock-model",
            "steps": [{"type": "model_output", "content": [{"type": "text", "text": self.reply}]}],
        })

    def failure(self):
        with self.assertRaises(ai.AnalysisError) as caught:
            ai.analyze_resume(self.resume, self.job)
        message = str(caught.exception)
        for private in ("private detail", "offline-test-key", self.resume, self.job):
            self.assertNotIn(private, message)
        if caught.exception.__context__ is not None:
            self.assertTrue(caught.exception.__suppress_context__)
        return message

    def test_documents_stay_separate_from_instructions(self):
        self.assertEqual(ai.analyze_resume(self.resume, self.job).summary, "Example match")
        self.assertEqual(len(self.requests), 1)
        body = json.loads(self.requests[0].content)
        self.assertEqual(json.loads(body["input"]), {"resume": self.resume, "job_description": self.job})
        self.assertEqual(body["system_instruction"], ai.PROMPT)
        self.assertNotIn("Example candidate", body["system_instruction"])
        self.assertFalse(body["store"])
        self.assertNotIn("offline-test-key", self.requests[0].content.decode())
        self.assertEqual(self.requests[0].extensions["timeout"]["read"], ai.ANALYSIS_TIMEOUT_SECONDS)

    def test_one_attempt_on_quota_or_service_errors(self):
        for status in (408, 409, 429, 500, 502, 503, 504, 599):
            with self.subTest(status=status):
                self.status = status
                before = len(self.requests)
                message = self.failure()
                self.assertEqual(len(self.requests), before + 1)
                if status == 429:
                    self.assertIn("quota", message)

    def test_transport_failures_do_not_resend_documents(self):
        for error in (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.ConnectError, httpx.ReadError):
            with self.subTest(error=error):
                self.error = error
                before = len(self.requests)
                self.failure()
                self.assertEqual(len(self.requests), before + 1)

    def test_auth_errors_are_actionable(self):
        for status in (401, 403):
            self.status = status
            self.assertIn("API key", self.failure())

    def test_invalid_or_incomplete_response_does_not_create_a_report(self):
        for reply in ("", "{}", "[]", "non-json", '{"summary":"partial"}', Analysis(summary="   ").model_dump_json()):
            with self.subTest(reply=reply):
                self.reply = reply
                self.failure()

    def test_invalid_inputs_never_reach_gemini(self):
        for resume, job in (("", self.job), (self.resume, "  "), ("A" * 24001, self.job),
                            (self.resume, "B" * 12001)):
            with self.assertRaises(ValueError):
                ai.analyze_resume(resume, job)
        self.assertFalse(self.requests)

    def test_missing_key_never_sends_documents(self):
        for key in ("", "PASTE_YOUR_GEMINI_KEY_HERE"):
            with patch.object(ai, "get_api_key", return_value=key), self.assertRaises(ai.AnalysisError):
                ai.analyze_resume(self.resume, self.job)
        self.assertFalse(self.requests)
