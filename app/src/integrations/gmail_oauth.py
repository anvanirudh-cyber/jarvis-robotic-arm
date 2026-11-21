import json, os, threading, webbrowser
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
SERVICE, ACCOUNT = "com.personal.jarvis.gmail", "oauth_credentials"
_lock = threading.Lock()
_state = {"state": "not_connected", "message": "Gmail is not connected."}
_thread = None


def client_file():
    path = os.getenv("JARVIS_GMAIL_OAUTH_CLIENT_FILE", "").strip()
    return Path(path).expanduser() if path else Path.home() / "Library/Application Support/JARVIS/gmail-oauth-client.json"


def _keyring():
    import keyring
    backend = keyring.get_keyring()
    if "macOS" not in backend.__class__.__module__ and "macOS" not in backend.__class__.__name__:
        raise RuntimeError("JARVIS requires macOS Keychain to store Gmail credentials.")
    return keyring


def status():
    try:
        saved = _keyring().get_password(SERVICE, ACCOUNT)
    except Exception:
        saved = None
    if saved:
        try:
            token_data = json.loads(saved)
        except (TypeError, json.JSONDecodeError):
            token_data = {}
        if token_data.get("refresh_token"):
            return {"state": "connected", "connected": True, "message": "Gmail read access is connected."}
        return {
            "state": "needs_refresh_token",
            "connected": False,
            "message": "Reconnect Gmail once to save persistent access in macOS Keychain.",
        }
    if not client_file().is_file():
        return {"state": "needs_setup", "connected": False, "message": "Save a Google Desktop OAuth client JSON at " + str(client_file())}
    with _lock:
        return {**_state, "connected": False}


def begin_authorization():
    global _thread
    if not client_file().is_file():
        return status()
    with _lock:
        if _thread and _thread.is_alive():
            return {"state": "authorizing", "connected": False, "message": "Google sign-in is already open."}
        _state.update(state="authorizing", message="Opening Google sign-in on this Mac.")
        _thread = threading.Thread(target=_authorize, daemon=True)
        _thread.start()
    return {"state": "authorizing", "connected": False, "message": "Google sign-in is opening on this Mac."}


def _authorize():
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow

        keyring = _keyring()
        saved = keyring.get_password(SERVICE, ACCOUNT)
        previous = json.loads(saved) if saved else {}
        has_refresh_token = bool(previous.get("refresh_token"))

        # Use Launch Services to open Safari. Python's default browser lookup
        # can fail when Uvicorn is launched as a background child process.
        webbrowser.register(
            "jarvis-safari",
            None,
            webbrowser.GenericBrowser(["/usr/bin/open", "-a", "Safari", "%s"]),
        )

        flow = InstalledAppFlow.from_client_secrets_file(str(client_file()), SCOPES)
        options = {
            "host": "127.0.0.1",
            "port": 0,
            "open_browser": True,
            "browser": "jarvis-safari",
            "timeout_seconds": 300,
            "access_type": "offline",
            "authorization_prompt_message": "Opening Google sign-in in Safari.",
            "success_message": "Gmail is connected to JARVIS. You may close this tab.",
        }
        if not has_refresh_token:
            options["prompt"] = "consent"

        creds = flow.run_local_server(**options)
        token_data = json.loads(creds.to_json())

        # Google can omit refresh_token on a later consent. Never overwrite a
        # working Keychain refresh token with an access-token-only response.
        if not token_data.get("refresh_token") and previous.get("refresh_token"):
            token_data["refresh_token"] = previous["refresh_token"]
        if not token_data.get("refresh_token"):
            raise RuntimeError("Google did not return offline access. Click Connect again and approve Gmail read access.")

        keyring.set_password(SERVICE, ACCOUNT, json.dumps(token_data))
        with _lock:
            _state.update(state="connected", message="Gmail read access is connected.")
    except Exception as exc:
        with _lock:
            _state.update(state="error", message="Gmail sign-in failed: " + str(exc))


def credentials():
    try:
        keyring = _keyring()
        saved = keyring.get_password(SERVICE, ACCOUNT)
        if not saved:
            raise RuntimeError("Connect Gmail from JARVIS first.")
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        creds = Credentials.from_authorized_user_info(json.loads(saved), SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            keyring.set_password(SERVICE, ACCOUNT, creds.to_json())
        if not creds.valid:
            raise RuntimeError("Gmail authorization expired. Reconnect Gmail from JARVIS.")
        return creds
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError("Gmail credentials could not be loaded from macOS Keychain.") from exc
