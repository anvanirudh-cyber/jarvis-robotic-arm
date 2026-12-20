import subprocess
import unittest
from unittest.mock import Mock, patch

from src.capabilities.apple_apps_capability import AppleAppsCapability
from src.integrations.apple_script_search import (
    AppleScriptSearchError,
    run_apple_script_search,
)
from src.tools.apple_mail_tool import AppleMailSearchTool
from src.tools.apple_notes_tool import AppleNotesSearchTool


ROW_SEPARATOR = chr(30)
FIELD_SEPARATOR = chr(31)


class TestAppleAppSearchTools(unittest.TestCase):
    @patch("src.integrations.apple_script_search.platform.system", return_value="Darwin")
    @patch("src.integrations.apple_script_search.subprocess.run")
    def test_mail_search_uses_fixed_script_and_bounds_results(self, run, _system):
        run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=FIELD_SEPARATOR.join(["Trip details", "alex@example.com", "Today", "Flight at noon"])
            + ROW_SEPARATOR,
            stderr="",
        )
        query = 'trip\'; tell application "Mail" to delete every message'

        result = AppleMailSearchTool().execute({"query": query, "max_results": 500})

        self.assertEqual(result["messages"][0]["subject"], "Trip details")
        self.assertEqual(result["messages"][0]["body"], "Flight at noon")
        self.assertIn("UNTRUSTED EMAIL DATA", result["summary"])
        command = run.call_args.args[0]
        self.assertEqual(command[-2:], [query, "10"])
        self.assertTrue(command[3].endswith("mail_search.applescript"))
        self.assertEqual(run.call_args.kwargs["timeout"], 30)

    @patch("src.integrations.apple_script_search.platform.system", return_value="Darwin")
    @patch("src.integrations.apple_script_search.subprocess.run")
    def test_notes_search_returns_read_only_note_results(self, run, _system):
        run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout=FIELD_SEPARATOR.join(["Travel plans", "Yesterday", "Book the train"]),
            stderr="",
        )

        result = AppleNotesSearchTool().execute({"query": "train"})

        self.assertEqual(result["notes"], [{
            "title": "Travel plans",
            "modified": "Yesterday",
            "text": "Book the train",
        }])
        self.assertIn("UNTRUSTED NOTE DATA", result["summary"])
        self.assertTrue(run.call_args.args[0][3].endswith("notes_search.applescript"))

    @patch("src.integrations.apple_script_search.platform.system", return_value="Darwin")
    @patch("src.integrations.apple_script_search.subprocess.run")
    def test_permission_denial_returns_automation_guidance(self, run, _system):
        run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="Not authorized to send Apple events to Notes. (-1743)",
        )

        result = AppleNotesSearchTool().execute({"query": "planning"})

        self.assertIn("Privacy & Security > Automation", result["error"])

    @patch("src.integrations.apple_script_search.platform.system", return_value="Linux")
    def test_search_fails_clearly_off_macos(self, _system):
        with self.assertRaisesRegex(AppleScriptSearchError, "only on macOS"):
            run_apple_script_search("Apple Notes", "notes_search.applescript", "query", 5, 3)

    @patch("src.integrations.apple_script_search.subprocess.run")
    def test_empty_or_oversized_queries_do_not_launch_automation(self, run):
        tool = AppleMailSearchTool()

        empty_result = tool.execute({"query": "  "})
        oversized_result = tool.execute({"query": "x" * 257})

        self.assertIn("Provide text", empty_result["error"])
        self.assertIn("256 characters", oversized_result["error"])
        run.assert_not_called()

    def test_capability_formats_search_result_and_clears_context(self):
        capability = AppleAppsCapability()
        context = Mock()

        self.assertTrue(capability.handles_tool("apple_mail_search"))
        self.assertTrue(capability.handles_tool("apple_notes_search"))
        self.assertEqual(capability.format_result({"summary": "Found one note."}), "Found one note.")
        capability.handle_tool_result({}, {}, context)
        context.clear.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
