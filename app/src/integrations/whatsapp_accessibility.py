"""Bounded, read-only WhatsApp Accessibility queries for macOS."""

import ctypes
import logging
import platform


logger = logging.getLogger(__name__)

MAX_NODES = 1200
MAX_DISCOVERY_NODES = 300
MAX_SEARCH_NODES = 400
MAX_DEPTH = 12
MAX_RESULTS = 10
MAX_MESSAGE_LENGTH = 1200
SEARCH_IDENTIFIER = "TokenizedSearchBar_TextView"
CHAT_LIST_IDENTIFIER = "ChatListView_TableView"


class WhatsAppAccessibilityError(RuntimeError):
    pass


def matching_messages(messages, conversation, query, limit=5):
    """Keep matching visible message strings; discard all other text locally."""
    conversation = conversation.strip().casefold()
    query = query.strip().casefold()
    if not conversation or not query:
        return []

    bounded_limit = max(1, min(MAX_RESULTS, limit if isinstance(limit, int) and not isinstance(limit, bool) else 5))
    matches = []
    for message in messages:
        if not isinstance(message, str):
            continue
        text = " ".join(message.split())
        if query in text.casefold():
            matches.append(text[:MAX_MESSAGE_LENGTH])
            if len(matches) >= bounded_limit:
                break
    return matches


class _MacAX:
    """Small ctypes wrapper. Never asks for AXValue during discovery."""

    _UTF8 = 0x08000100

    def __init__(self):
        self.ax = ctypes.CDLL(
            "/System/Library/Frameworks/ApplicationServices.framework/"
            "Frameworks/HIServices.framework/HIServices"
        )
        self.cf = ctypes.CDLL(
            "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
        )
        self.proc = ctypes.CDLL("/usr/lib/libproc.dylib")

        self.ax.AXIsProcessTrusted.restype = ctypes.c_bool
        self.ax.AXUIElementCreateApplication.argtypes = [ctypes.c_int]
        self.ax.AXUIElementCreateApplication.restype = ctypes.c_void_p
        self.ax.AXUIElementCopyAttributeValue.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)
        ]
        self.ax.AXUIElementCopyAttributeValue.restype = ctypes.c_int32

        self.cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        self.cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        self.cf.CFStringGetLength.argtypes = [ctypes.c_void_p]
        self.cf.CFStringGetLength.restype = ctypes.c_long
        self.cf.CFStringGetMaximumSizeForEncoding.argtypes = [ctypes.c_long, ctypes.c_uint32]
        self.cf.CFStringGetMaximumSizeForEncoding.restype = ctypes.c_long
        self.cf.CFStringGetCString.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32
        ]
        self.cf.CFStringGetCString.restype = ctypes.c_bool
        self.cf.CFArrayGetCount.argtypes = [ctypes.c_void_p]
        self.cf.CFArrayGetCount.restype = ctypes.c_long
        self.cf.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, ctypes.c_long]
        self.cf.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
        self.cf.CFRetain.argtypes = [ctypes.c_void_p]
        self.cf.CFRetain.restype = ctypes.c_void_p
        self.cf.CFRelease.argtypes = [ctypes.c_void_p]

        self.proc.proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_int32]
        self.proc.proc_listpids.restype = ctypes.c_int32
        self.proc.proc_pidpath.argtypes = [ctypes.c_int32, ctypes.c_void_p, ctypes.c_uint32]
        self.proc.proc_pidpath.restype = ctypes.c_int32

    def trusted(self):
        return bool(self.ax.AXIsProcessTrusted())

    def _cfstring(self, value):
        return self.cf.CFStringCreateWithCString(None, value.encode("utf-8"), self._UTF8)

    def _string(self, value):
        if not value:
            return None
        size = self.cf.CFStringGetMaximumSizeForEncoding(
            self.cf.CFStringGetLength(value), self._UTF8
        ) + 1
        buffer = ctypes.create_string_buffer(size)
        if not self.cf.CFStringGetCString(value, buffer, size, self._UTF8):
            return None
        return buffer.value.decode("utf-8", errors="replace")

    def attribute(self, element, name):
        name_ref = self._cfstring(name)
        result = ctypes.c_void_p()
        try:
            status = self.ax.AXUIElementCopyAttributeValue(element, name_ref, ctypes.byref(result))
            if status != 0 or not result.value:
                return None
            return result.value
        finally:
            if name_ref:
                self.cf.CFRelease(name_ref)

    def string_attribute(self, element, name):
        value = self.attribute(element, name)
        if not value:
            return None
        try:
            return self._string(value)
        finally:
            self.cf.CFRelease(value)

    def children(self, element, attribute="AXChildren"):
        value = self.attribute(element, attribute)
        if not value:
            return []
        try:
            count = min(self.cf.CFArrayGetCount(value), MAX_NODES)
            children = []
            for index in range(count):
                child = self.cf.CFArrayGetValueAtIndex(value, index)
                if child:
                    children.append(self.cf.CFRetain(child))
            return children
        finally:
            self.cf.CFRelease(value)

    def whatsapp_pid(self):
        capacity = 4096
        pids = (ctypes.c_int32 * capacity)()
        bytes_used = self.proc.proc_listpids(1, 0, pids, ctypes.sizeof(pids))
        for index in range(max(0, bytes_used // ctypes.sizeof(ctypes.c_int32))):
            pid = pids[index]
            path = ctypes.create_string_buffer(4096)
            if self.proc.proc_pidpath(pid, path, ctypes.sizeof(path)) <= 0:
                continue
            if path.value.decode("utf-8", errors="replace").endswith(
                "/WhatsApp.app/Contents/MacOS/WhatsApp"
            ):
                return pid
        return None

    def inspect(self, query=None, conversation=None, limit=5):
        if not self.trusted():
            raise WhatsAppAccessibilityError(
                "JARVIS needs Accessibility access to inspect WhatsApp. No data was read."
            )
        pid = self.whatsapp_pid()
        if not pid:
            raise WhatsAppAccessibilityError("WhatsApp is not running.")

        app = self.ax.AXUIElementCreateApplication(pid)
        if not app:
            raise WhatsAppAccessibilityError("Could not connect to WhatsApp Accessibility.")

        try:
            if query and conversation:
                return self._search_open_conversation(app, conversation, query, limit)
            return self._discover(app)
        finally:
            self.cf.CFRelease(app)

    @staticmethod
    def _title_matches_conversation(title, conversation):
        title = (title or "").strip().casefold()
        conversation = (conversation or "").strip().casefold()
        return bool(conversation) and (
            title == conversation
            or title.endswith(" — " + conversation)
            or title.endswith(" - " + conversation)
        )

    @staticmethod
    def _identifier_has(identifier, tokens):
        key = (identifier or "").casefold()
        return any(token in key for token in tokens)

    def _search_open_conversation(self, app, conversation, query, limit):
        results = {"search_controls": [], "conversation_names": [], "messages": []}
        window = self.attribute(app, "AXFocusedWindow")
        if not window:
            window = self.attribute(app, "AXMainWindow")
        if not window:
            return results

        try:
            title = self.string_attribute(window, "AXTitle") or ""
            if not self._title_matches_conversation(title, conversation):
                return results

            results["conversation_names"] = [conversation.strip()]
            bounded_limit = max(
                1,
                min(MAX_RESULTS, limit if isinstance(limit, int) and not isinstance(limit, bool) else 5),
            )
            message_area_tokens = ("message-list", "message-history", "conversation-messages")
            message_text_tokens = ("message-body", "message-text", "message-content")
            sidebar_tokens = ("sidebar", "chatlistview", "wdsnavigationbar")
            stack = [(child, 1, ()) for child in self.children(window)]
            seen = 0
            try:
                while stack and seen < MAX_SEARCH_NODES and len(results["messages"]) < bounded_limit:
                    element, depth, ancestry = stack.pop()
                    seen += 1
                    role = self.string_attribute(element, "AXRole") or ""
                    identifier = self.string_attribute(element, "AXIdentifier") or ""
                    path = ancestry + ((role, identifier),)
                    is_sidebar = self._identifier_has(identifier, sidebar_tokens)
                    in_message_area = any(
                        self._identifier_has(parent_identifier, message_area_tokens)
                        for _parent_role, parent_identifier in path
                    )
                    is_message_text = self._identifier_has(identifier, message_text_tokens)

                    if in_message_area and is_message_text:
                        value = self.string_attribute(element, "AXValue")
                        if value and query.strip().casefold() in value.casefold():
                            results["messages"].append(" ".join(value.split())[:MAX_MESSAGE_LENGTH])
                    elif depth < MAX_DEPTH and not is_sidebar:
                        stack.extend(
                            (child, depth + 1, path)
                            for child in self.children(element)
                        )
                    self.cf.CFRelease(element)
                for element, _depth, _ancestry in stack:
                    self.cf.CFRelease(element)
                stack.clear()
            finally:
                for element, _depth, _ancestry in stack:
                    self.cf.CFRelease(element)
            results["messages"] = matching_messages(
                results["messages"], conversation, query, bounded_limit
            )
            return results
        finally:
            self.cf.CFRelease(window)

    def _discover(self, app):
        results = {"search_controls": [], "conversation_names": [], "messages": []}
        stack = [(window, 0, ()) for window in self.children(app, "AXWindows")]
        seen = 0
        search_found = False
        chat_list_found = False
        try:
            while stack and seen < MAX_DISCOVERY_NODES and not (search_found and chat_list_found):
                element, depth, ancestry = stack.pop()
                seen += 1
                role = self.string_attribute(element, "AXRole") or ""
                identifier = self.string_attribute(element, "AXIdentifier") or ""
                path = ancestry + ((role, identifier),)
                identifier_key = identifier.casefold()

                if identifier == SEARCH_IDENTIFIER:
                    results["search_controls"].append({
                        "role": role,
                        "identifier": identifier,
                        "label": "",
                    })
                    search_found = True

                is_chat_list = identifier == CHAT_LIST_IDENTIFIER
                if is_chat_list:
                    chat_list_found = True
                    rows = self.children(element)
                    try:
                        for row in rows[:MAX_RESULTS]:
                            if self.string_attribute(row, "AXRole") != "AXButton":
                                continue
                            name = self.string_attribute(row, "AXDescription")
                            if name:
                                results["conversation_names"].append(name[:160])
                    finally:
                        for row in rows:
                            self.cf.CFRelease(row)

                is_message_area = self._identifier_has(
                    identifier_key,
                    ("message-list", "message-history", "conversation-messages"),
                )
                if depth < MAX_DEPTH and not is_chat_list and not is_message_area:
                    stack.extend((child, depth + 1, path) for child in self.children(element))
                self.cf.CFRelease(element)
            for element, _depth, _ancestry in stack:
                self.cf.CFRelease(element)
            stack.clear()
            results["conversation_names"] = list(dict.fromkeys(
                results["conversation_names"]
            ))[:MAX_RESULTS]
            return results
        finally:
            for element, _depth, _ancestry in stack:
                self.cf.CFRelease(element)


def inspect_whatsapp(query=None, conversation=None, limit=5):
    if platform.system() != "Darwin":
        raise WhatsAppAccessibilityError("WhatsApp Accessibility search is available only on macOS.")
    try:
        return _MacAX().inspect(query=query, conversation=conversation, limit=limit)
    except OSError as exc:
        logger.warning("Could not load macOS Accessibility APIs: %s", exc)
        raise WhatsAppAccessibilityError("Could not load macOS Accessibility APIs.") from exc






