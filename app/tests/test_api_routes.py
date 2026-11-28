import os
import unittest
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
