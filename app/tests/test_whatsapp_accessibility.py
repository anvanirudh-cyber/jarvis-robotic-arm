import unittest
from unittest.mock import patch

from src.integrations.whatsapp_accessibility import (
    WhatsAppAccessibilityError,
    _MacAX,
    matching_messages,
)
from src.tools.whatsapp_search_tool import WhatsAppSearchTool


class TestWhatsAppAccessibilityPrototype(unittest.TestCase):
    def test_matching_messages_keeps_only_query_matches_and_bounds_results(self):
        messages = [
            "Unrelated preview",
            "We should meet at noon.",
            "NOON works for me.",
            "Another unrelated message",
        ]

        self.assertEqual(
            matching_messages(messages, "Team", "noon", limit=1),
            ["We should meet at noon."],
        )

    def test_discovery_returns_names_and_controls_without_message_text(self):
        found = {
            "search_controls": [{"role": "AXTextField", "identifier": "search-field", "label": "Search"}],
            "conversation_names": ["Team"],
            "messages": [],
        }
        with patch("src.tools.whatsapp_search_tool.inspect_whatsapp", return_value=found) as inspect:
            result = WhatsAppSearchTool().execute({})

        self.assertEqual(result["conversation_names"], ["Team"])
        self.assertEqual(result["search_controls"][0]["role"], "AXTextField")
        self.assertEqual(result["messages"], [])
        inspect.assert_called_once_with(query=None, conversation=None, limit=5)

    def test_search_returns_only_matching_visible_messages(self):
        found = {
            "search_controls": [],
            "conversation_names": ["Team"],
            "messages": ["Meet at noon"],
        }
        with patch("src.tools.whatsapp_search_tool.inspect_whatsapp", return_value=found) as inspect:
            result = WhatsAppSearchTool().execute({
                "conversation": "Team",
                "query": "noon",
                "max_results": 2,
            })

        self.assertEqual(result["messages"], ["Meet at noon"])
        self.assertEqual(result["summary"], "Meet at noon")
        self.assertEqual(set(result), {"summary", "messages"})
        inspect.assert_called_once_with(query="noon", conversation="Team", limit=2)

    def test_invalid_input_does_not_query_accessibility(self):
        with patch("src.tools.whatsapp_search_tool.inspect_whatsapp") as inspect:
            result = WhatsAppSearchTool().execute({"query": "noon"})

        self.assertIn("both an exact conversation name", result["error"])
        inspect.assert_not_called()

    def test_permission_failure_returns_no_data(self):
        with patch(
            "src.tools.whatsapp_search_tool.inspect_whatsapp",
            side_effect=WhatsAppAccessibilityError("JARVIS needs Accessibility access. No data was read."),
        ):
            result = WhatsAppSearchTool().execute({})

        self.assertEqual(result, {"error": "JARVIS needs Accessibility access. No data was read."})

    def test_targeted_ax_query_reads_only_matching_conversation_messages(self):
        class Node:
            def __init__(self, **attributes):
                self.attributes = attributes
                self.children = []

        window = Node(AXRole="AXWindow", AXTitle="WhatsApp — Team")
        search = Node(AXRole="AXText", AXIdentifier="TokenizedSearchBar_TextView")
        name = Node(AXRole="AXButton", AXDescription="Team")
        chat_list = Node(AXRole="AXContainer", AXIdentifier="ChatListView_TableView")
        chat_list.children = [name]
        matched = Node(
            AXRole="AXStaticText",
            AXIdentifier="message-text",
            AXValue="Meet at noon",
        )
        unrelated = Node(
            AXRole="AXStaticText",
            AXIdentifier="message-text",
            AXValue="Bring the book",
        )
        message_list = Node(AXRole="AXList", AXIdentifier="message-list")
        message_list.children = [matched, unrelated]
        unrelated_chat_message = Node(
            AXRole="AXStaticText",
            AXIdentifier="message-text",
            AXValue="Other chat text",
        )
        chat_row = Node(AXRole="AXButton", AXDescription="Other chat")
        chat_row.children = [unrelated_chat_message]
        chat_list.children = [chat_row]
        sidebar = Node(AXRole="AXContainer", AXIdentifier="WDSNavigationBar")
        sidebar.children = [chat_list]
        message_area = Node(AXRole="AXContainer", AXIdentifier="conversation-messages")
        message_area.children = [message_list]
        window.children = [search, sidebar, message_area]
        app = Node()

        class FakeAX:
            def CFRetain(self, element):
                return element

            def CFRelease(self, _element):
                return None

        native = _MacAX.__new__(_MacAX)
        native.ax = type("FakeAPI", (), {"AXUIElementCreateApplication": lambda _self, _pid: app})()
        native.cf = FakeAX()
        native.trusted = lambda: True
        native.whatsapp_pid = lambda: 42
        requested_attributes = []
        child_queries = []

        def attribute(element, name):
            requested_attributes.append((element, name))
            return window if element is app and name == "AXFocusedWindow" else None

        def children(element, attribute="AXChildren"):
            child_queries.append(element)
            return element.children

        native.attribute = attribute
        native.children = children
        queried_values = []

        def string_attribute(element, attribute):
            requested_attributes.append((element, attribute))
            if attribute == "AXValue":
                queried_values.append(element)
            return element.attributes.get(attribute)

        native.string_attribute = string_attribute

        result = native.inspect(query="noon", conversation="Team")

        self.assertEqual(result["search_controls"], [])
        self.assertEqual(result["conversation_names"], ["Team"])
        self.assertEqual(result["messages"], ["Meet at noon"])
        self.assertNotIn("Bring the book", repr(result))
        self.assertNotIn("Other chat text", repr(result))
        self.assertCountEqual(queried_values, [matched, unrelated])
        self.assertNotIn((app, "AXWindows"), requested_attributes)
        self.assertNotIn(chat_list, child_queries)
        self.assertNotIn((unrelated_chat_message, "AXValue"), requested_attributes)

    def test_wrong_active_conversation_reads_no_message_elements(self):
        class Node:
            def __init__(self, **attributes):
                self.attributes = attributes
                self.children = []

        window = Node(AXRole="AXWindow", AXTitle="WhatsApp — Other")
        message = Node(AXRole="AXStaticText", AXIdentifier="message-text", AXValue="Private text")
        message_area = Node(AXRole="AXContainer", AXIdentifier="message-history")
        message_area.children = [message]
        window.children = [message_area]
        app = Node()

        class FakeAX:
            def CFRetain(self, element):
                return element

            def CFRelease(self, _element):
                return None

        native = _MacAX.__new__(_MacAX)
        native.ax = type("FakeAPI", (), {"AXUIElementCreateApplication": lambda _self, _pid: app})()
        native.cf = FakeAX()
        native.trusted = lambda: True
        native.whatsapp_pid = lambda: 42
        child_queries = []
        native.attribute = lambda element, name: window if element is app and name == "AXFocusedWindow" else None
        native.children = lambda element, attribute="AXChildren": child_queries.append(element) or element.children
        queried_values = []

        def string_attribute(element, attribute):
            if attribute == "AXValue":
                queried_values.append(element)
            return element.attributes.get(attribute)

        native.string_attribute = string_attribute

        result = native.inspect(query="apple", conversation="Amma")

        self.assertEqual(result["messages"], [])
        self.assertEqual(child_queries, [])
        self.assertEqual(queried_values, [])

    def test_discovery_uses_search_identifier_and_chat_row_description_only(self):
        class Node:
            def __init__(self, **attributes):
                self.attributes = attributes
                self.children = []

        window = Node(AXRole="AXWindow")
        search = Node(AXRole="AXText", AXIdentifier="TokenizedSearchBar_TextView")
        row = Node(AXRole="AXButton", AXDescription="Team", AXValue="Private preview")
        chat_list = Node(AXRole="AXContainer", AXIdentifier="ChatListView_TableView")
        chat_list.children = [row]
        message_content = Node(AXRole="AXStaticText", AXIdentifier="message-text", AXValue="Private message")
        message_area = Node(AXRole="AXContainer", AXIdentifier="message-history")
        message_area.children = [message_content]
        window.children = [search, chat_list, message_area]
        app = Node()

        class FakeAX:
            def CFRetain(self, element):
                return element

            def CFRelease(self, _element):
                return None

        native = _MacAX.__new__(_MacAX)
        native.ax = type("FakeAPI", (), {"AXUIElementCreateApplication": lambda _self, _pid: app})()
        native.cf = FakeAX()
        native.trusted = lambda: True
        native.whatsapp_pid = lambda: 42
        native.attribute = lambda element, attribute: (
            window if element is app and attribute == "AXFocusedWindow" else None
        )
        native.children = lambda element, attribute="AXChildren": (
            [window] if element is app and attribute == "AXWindows" else element.children
        )
        requested_attributes = []

        def string_attribute(element, attribute):
            requested_attributes.append((element, attribute))
            return element.attributes.get(attribute)

        native.string_attribute = string_attribute

        result = native.inspect()

        self.assertEqual(result["search_controls"], [{
            "role": "AXText",
            "identifier": "TokenizedSearchBar_TextView",
            "label": "",
        }])
        self.assertEqual(result["conversation_names"], ["Team"])
        self.assertEqual(result["messages"], [])
        self.assertIn((row, "AXDescription"), requested_attributes)
        self.assertNotIn((row, "AXValue"), requested_attributes)
        self.assertFalse(any(element is message_content for element, _ in requested_attributes))

    def test_nonmatching_open_conversation_never_reads_message_values(self):
        class Node:
            def __init__(self, **attributes):
                self.attributes = attributes
                self.children = []

        window = Node(AXRole="AXWindow", AXTitle="WhatsApp — Team")
        name = Node(AXRole="AXButton", AXDescription="Team")
        chat_list = Node(AXRole="AXContainer", AXIdentifier="ChatListView_TableView")
        chat_list.children = [name]
        message = Node(AXRole="AXStaticText", AXIdentifier="message-text", AXValue="Private text")
        message_list = Node(AXRole="AXList", AXIdentifier="message-list")
        message_list.children = [message]
        window.children = [chat_list, message_list]
        app = Node()

        class FakeAX:
            def CFRetain(self, element):
                return element

            def CFRelease(self, _element):
                return None

        native = _MacAX.__new__(_MacAX)
        native.ax = type("FakeAPI", (), {"AXUIElementCreateApplication": lambda _self, _pid: app})()
        native.cf = FakeAX()
        native.trusted = lambda: True
        native.whatsapp_pid = lambda: 42
        native.attribute = lambda element, attribute: (
            window if element is app and attribute == "AXFocusedWindow" else None
        )
        native.children = lambda element, attribute="AXChildren": (
            [window] if element is app and attribute == "AXWindows" else element.children
        )
        queried_values = []

        def string_attribute(element, attribute):
            if attribute == "AXValue":
                queried_values.append(element)
            return element.attributes.get(attribute)

        native.string_attribute = string_attribute

        result = native.inspect(query="Private", conversation="Other")

        self.assertEqual(result["messages"], [])
        self.assertEqual(queried_values, [])


if __name__ == "__main__":
    unittest.main()
