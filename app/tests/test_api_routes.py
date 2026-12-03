import os
import importlib
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ["JARVIS_TAILSCALE_USER"] = "test@example.com"

from fastapi.testclient import TestClient

from src import api

api.trusted_tailnet_user = "test@example.com"


class TestAPIRoutes(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_chat_requires_tailnet_header(self):
        response = self.client.post("/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 401)

    def test_auth_check_reports_backend_for_authorized_tailnet_user(self):
        with patch.object(api, "LLM_BACKEND", "mlx"):
            response = self.client.get(
                "/auth-check",
                headers={"Tailscale-User-Login": "test@example.com"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "authorized": True,
            "service": "JARVIS",
            "backend": "mlx",
        })

    def test_auth_check_still_requires_tailnet_header(self):
        response = self.client.get("/auth-check")
        self.assertEqual(response.status_code, 401)

    def test_api_imports_without_piper_models(self):
        original_is_dir = Path.is_dir

        def is_dir_without_piper(path):
            if path.name == "piper" and path.parent.name == "models":
                return False
            return original_is_dir(path)

        with patch.object(Path, "is_dir", is_dir_without_piper):
            reloaded_api = importlib.reload(api)

        self.assertNotIn(
            "/piper-models",
            [route.path for route in reloaded_api.app.routes],
        )
        importlib.reload(api)

    def test_chat_rejects_wrong_tailnet_header(self):
        response = self.client.post(
            "/chat",
            json={"message": "hello"},
            headers={"Tailscale-User-Login": "wrong@example.com"},
        )
        self.assertEqual(response.status_code, 401)

    def test_chat_accepts_valid_tailnet_header(self):
        brain = Mock()
        brain.think.return_value = Mock(
            text="Hi",
            metadata={"response_time_ms": 1},
        )
        with patch.object(api, "brain", brain):
            response = self.client.post(
                "/chat",
                json={"message": "hello"},
                headers={"Tailscale-User-Login": "test@example.com"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["response"], "Hi")
        brain.think.assert_called_once_with("hello")

    def test_gmail_status_requires_tailnet_header(self):
        response = self.client.get("/integrations/gmail/status")
        self.assertEqual(response.status_code, 401)

    def test_gmail_status_uses_authorized_route(self):
        with patch.object(
            api,
            "gmail_status",
            return_value={"state": "not_connected"},
        ):
            response = self.client.get(
                "/integrations/gmail/status",
                headers={"Tailscale-User-Login": "test@example.com"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "not_connected")

    def test_gmail_connect_uses_authorized_route(self):
        with patch.object(
            api,
            "begin_authorization",
            return_value={"state": "authorizing"},
        ):
            response = self.client.post(
                "/integrations/gmail/connect",
                headers={"Tailscale-User-Login": "test@example.com"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "authorizing")


if __name__ == "__main__":
    unittest.main()
