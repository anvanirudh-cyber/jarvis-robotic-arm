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

    def test_auth_check_reports_mlx_for_authorized_tailnet_user(self):
        response = self.client.get(
            "/auth-check",
            headers={"Tailscale-User-Login": "test@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "authorized": True,
            "service": "JARVIS",
            "backend": "mlx",
            "api_version": 2,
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

    def test_gmail_oauth_routes_are_removed(self):
        status = self.client.get("/integrations/gmail/status")
        connect = self.client.post("/integrations/gmail/connect")

        self.assertEqual(status.status_code, 404)
        self.assertEqual(connect.status_code, 404)

    def test_default_runtime_registers_apple_search_tools_only(self):
        names = {
            definition["function"]["name"]
            for definition in api.brain.tool_registry.definitions()
        }

        self.assertIn("apple_mail_search", names)
        self.assertIn("apple_notes_search", names)
        self.assertNotIn("gmail_search", names)


if __name__ == "__main__":
    unittest.main()
