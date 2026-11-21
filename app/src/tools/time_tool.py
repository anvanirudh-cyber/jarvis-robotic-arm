from datetime import datetime
from zoneinfo import ZoneInfo


class TimeTool:

    TIMEZONE = "America/Los_Angeles"

    def definition(self):
        return {
            "type": "function",
            "function": {
                "name": "time",
                "description": (
                    "Get the current local time. "
                    "Use this tool whenever the user asks what time it is, "
                    "including questions such as 'time?', 'what time is it?', "
                    "or 'current time'."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        }

    def execute(self, arguments):
        if arguments is not None and not isinstance(arguments, dict):
            return {
                "error": "Time arguments must be an object."
            }

        now = datetime.now(
            ZoneInfo(self.TIMEZONE)
        )

        time_text = now.strftime("%-I:%M %p")

        return {
            "time": time_text,
            "timezone": self.TIMEZONE,
            "summary": time_text
        }