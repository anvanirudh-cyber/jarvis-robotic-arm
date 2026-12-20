import logging
import platform
import subprocess
from pathlib import Path


logger = logging.getLogger(__name__)

MAX_RESULTS = 10
DEFAULT_RESULTS = 5
MAX_QUERY_LENGTH = 256
_ROW_SEPARATOR = chr(30)
_FIELD_SEPARATOR = chr(31)
_SCRIPT_DIRECTORY = Path(__file__).resolve().parent / "apple_scripts"


class AppleScriptPermissionError(RuntimeError):
    pass


class AppleScriptSearchError(RuntimeError):
    pass


def bounded_result_limit(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_RESULTS
    return max(1, min(MAX_RESULTS, value))


def run_apple_script_search(app_name, script_name, query, result_limit, field_count):
    if platform.system() != "Darwin":
        raise AppleScriptSearchError(f"{app_name} search is available only on macOS.")

    script_path = _SCRIPT_DIRECTORY / script_name
    try:
        completed = subprocess.run(
            ["/usr/bin/osascript", "-s", "s", str(script_path), query, str(result_limit)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        logger.warning("%s AppleScript search timed out.", app_name)
        raise AppleScriptSearchError(f"{app_name} search timed out. Try a narrower search.") from exc
    except OSError as exc:
        logger.warning("Could not run %s AppleScript search: %s", app_name, exc)
        raise AppleScriptSearchError(f"Could not start the {app_name} search helper.") from exc

    if completed.returncode != 0:
        error_text = completed.stderr.strip()
        logger.warning("%s AppleScript search failed (exit %s): %s", app_name, completed.returncode, error_text)
        normalized_error = error_text.casefold()
        if any(marker in normalized_error for marker in (
            "not authorized",
            "not permitted",
            "not allowed",
            "-1743",
            "automation",
        )):
            raise AppleScriptPermissionError(
                f"Allow JARVIS to control {app_name} in System Settings > Privacy & Security > Automation."
            )
        raise AppleScriptSearchError(f"{app_name} search failed. Check that the app is available, then try again.")

    output = completed.stdout.rstrip("\r\n")
    if not output:
        return []

    records = []
    for raw_record in output.split(_ROW_SEPARATOR):
        if not raw_record:
            continue
        fields = raw_record.split(_FIELD_SEPARATOR)
        if len(fields) != field_count:
            logger.warning("Ignoring malformed %s AppleScript search result.", app_name)
            continue
        records.append(fields)
    return records[:result_limit]
