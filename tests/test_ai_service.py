import io
import os
import re
import threading
import time
import unittest
from unittest.mock import MagicMock, patch

import httpx
from fastapi.testclient import TestClient
from groq import AuthenticationError, PermissionDeniedError, RateLimitError

from app.services import ai_service
from app.core import workflow
from app.models.state import global_state
from app.services.pdf_service import PDFService
from main import app


def groq_error(error_type, status_code):
    request = httpx.Request("GET", "https://api.groq.com/openai/v1/models/test")
    response = httpx.Response(
        status_code,
        request=request,
        headers={"x-request-id": "request-123"},
    )
    return error_type(
        "Groq rejected the request",
        response=response,
        body={"error": {"code": "test_error"}},
    )


class AIServiceTest(unittest.TestCase):
    @patch.dict(os.environ, {"GROQ_MODEL": "test-model"})
    def test_uses_configured_groq_model(self):
        self.assertTrue(hasattr(ai_service, "Groq"), "AIService must use Groq")
        response = MagicMock()
        response.choices[0].message.content = "# Useful topic\n\nContent"
        with patch("app.services.ai_service.Groq") as groq:
            groq.return_value.chat.completions.create.return_value = response

            service = ai_service.AIService("key")
            service.generate_single_document_content()

            groq.assert_called_once_with(api_key="key", max_retries=0)
            self.assertEqual(
                groq.return_value.chat.completions.create.call_args.kwargs["model"],
                "test-model",
            )

    @patch.dict(os.environ, {"GROQ_MODEL": "fallback-model"})
    @patch("app.services.ai_service.Groq")
    def test_uses_explicit_model_over_environment(self, groq):
        response = MagicMock()
        response.choices[0].message.content = "# Useful topic\n\nContent"
        groq.return_value.chat.completions.create.return_value = response

        ai_service.AIService("key", model="selected-model").generate_single_document_content()

        self.assertEqual(
            groq.return_value.chat.completions.create.call_args.kwargs["model"],
            "selected-model",
        )

    @patch("app.services.ai_service.Groq")
    def test_lists_active_text_models_with_preferred_first(self, groq):
        groq.return_value.models.list.return_value.data = [
            MagicMock(id="whisper-large-v3", active=True, context_window=448),
            MagicMock(id="other-text-model", active=True, context_window=8192),
            MagicMock(id=ai_service.DEFAULT_MODEL, active=True, context_window=131072),
            MagicMock(id="inactive-model", active=False, context_window=131072),
        ]

        models = ai_service.AIService.list_models("key")

        self.assertEqual(models, [ai_service.DEFAULT_MODEL, "other-text-model"])

    @patch.dict(os.environ, {"DOCUMENT_MAX_TOKENS": "1200"})
    @patch("app.services.ai_service.Groq")
    def test_generates_document_as_plain_markdown(self, groq):
        groq.return_value.chat.completions.create.return_value.choices[
            0
        ].message.content = "# Useful guide\n\nPractical content"

        title, filename, content = ai_service.AIService(
            "key", model="text-model"
        ).generate_single_document_content()

        request = groq.return_value.chat.completions.create.call_args.kwargs
        self.assertEqual(title, "Useful guide")
        self.assertIn("Useful guide", filename)
        self.assertEqual(content, "# Useful guide\n\nPractical content")
        self.assertEqual(request["max_completion_tokens"], 1200)
        self.assertNotIn("response_format", request)

    @patch("app.services.ai_service.time.sleep")
    @patch("app.services.ai_service.Groq")
    def test_retries_rate_limit_once_after_retry_after(self, groq, sleep):
        error = groq_error(RateLimitError, 429)
        error.response.headers["retry-after"] = "0.25"
        response = MagicMock()
        response.choices[0].message.content = "# Useful guide\n\nContent"
        groq.return_value.chat.completions.create.side_effect = [error, response]

        ai_service.AIService("key").generate_single_document_content()

        self.assertEqual(groq.return_value.chat.completions.create.call_count, 2)
        self.assertGreaterEqual(sleep.call_args.args[0], 0.25)


class WorkflowTest(unittest.TestCase):
    @patch.dict(os.environ, {"GENERATION_WORKERS": "3"})
    @patch("app.core.workflow.StorageService.upload_pdfs_as_zip", return_value="url")
    @patch("app.core.workflow.PDFService.create_pdf")
    @patch("app.core.workflow.AIService")
    def test_generates_documents_concurrently(self, ai_service, create_pdf, upload):
        active = 0
        max_active = 0
        lock = threading.Lock()

        def generate(topic):
            nonlocal active, max_active
            with lock:
                active += 1
                max_active = max(max_active, active)
            time.sleep(0.03)
            with lock:
                active -= 1
            return topic, topic, f"# {topic}"

        service = ai_service.return_value
        service.generate_single_document_content.side_effect = lambda: generate("topic")
        create_pdf.side_effect = lambda buffer, content: buffer.write(b"pdf") or True
        global_state.reset()

        workflow.DocumentGenerationWorkflow.run("key", 3, "model")

        self.assertGreater(max_active, 1)
        self.assertEqual(global_state.get_public_status()["completed"], 3)
        service.generate_topics.assert_not_called()


class PDFServiceTest(unittest.TestCase):
    def test_renders_ai_text_with_broken_html_as_literal_text(self):
        output = io.BytesIO()

        success = PDFService.create_pdf(
            output,
            "# Safe guide\n\nUse <b unclosed and R&D safely.\n\n- First step",
        )

        self.assertTrue(success)
        self.assertGreater(len(output.getvalue()), 0)


class StartEndpointTest(unittest.TestCase):
    def setUp(self):
        global_state.reset()
        self.client = TestClient(app)

    def assert_groq_error(self, error, expected_message):
        with patch(
            "app.services.ai_service.AIService.list_models", side_effect=error
        ), self.assertLogs("app.api.endpoints", level="WARNING") as logs:
            response = self.client.post(
                "/api/start",
                json={"api_key": "secret-key", "num_files": 1},
            )

        self.assertEqual(response.json()["message"], expected_message)
        self.assertNotIn("secret-key", " ".join(logs.output))

    def test_reports_invalid_key(self):
        self.assert_groq_error(
            groq_error(AuthenticationError, 401),
            "Groq từ chối API key (401 invalid_api_key).",
        )

    def test_reports_model_permission_error(self):
        self.assert_groq_error(
            groq_error(PermissionDeniedError, 403),
            "API key hợp lệ nhưng không có quyền dùng model đã chọn (403).",
        )

    def test_reports_rate_limit(self):
        self.assert_groq_error(
            groq_error(RateLimitError, 429),
            "Groq đã chạm rate limit (429). Hãy chờ rồi thử lại.",
        )

    def test_rejects_more_than_five_files(self):
        response = self.client.post(
            "/api/start", json={"api_key": "secret-key", "num_files": 6}
        )

        self.assertEqual(response.json()["status"], "error")
        self.assertIn("1 and 5", response.json()["message"])

    @patch("app.api.endpoints.DocumentGenerationWorkflow.run")
    @patch("app.services.ai_service.AIService.list_models")
    def test_starts_with_first_available_model(self, list_models, run):
        list_models.return_value = ["preferred-model", "other-model"]
        response = self.client.post(
            "/api/start",
            json={"api_key": "secret-key", "num_files": 1},
        )

        self.assertEqual(response.json()["status"], "success")
        list_models.assert_called_once_with("secret-key")
        run.assert_called_once_with("secret-key", 1, "preferred-model")


class FrontendTest(unittest.TestCase):
    def test_model_selection_is_backend_only(self):
        with open("static/index.html", encoding="utf-8") as file:
            html = file.read()
        with open("static/js/app.js", encoding="utf-8") as file:
            javascript = file.read()

        self.assertNotIn('id="model-select"', html)
        self.assertNotIn('id="btn-load-models"', html)
        self.assertNotIn('fetch("/api/models"', javascript)
        self.assertNotIn("model: model", javascript)
        self.assertIn("setInterval(() => this.checkStatus(), 5000)", javascript)
        self.assertIn("window.location.assign(data.download_url)", javascript)
        presets = re.search(r'grid grid-cols-4.*?</div>', html, re.DOTALL).group()
        self.assertEqual(re.findall(r'<button[^>]*>\s*(\d+)\s*</button>', presets), ["1", "2", "3", "5"])
        self.assertIn("Tối đa 5/lượt", html)
        self.assertIn("this.fileCount = 5", javascript)
        self.assertIn("Math.min(5, val)", javascript)


if __name__ == "__main__":
    unittest.main()
