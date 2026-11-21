import re


DECISION_APPROVE = "approve"
DECISION_REJECT = "reject"
DECISION_MODIFY = "modify"
DECISION_QUESTION = "question"
DECISION_UNKNOWN = "unknown"


class MemoryApprovalParser:
    """
    Interpret a user's response while a memory is awaiting approval.

    This parser does not save anything and does not make decisions
    about whether information should be remembered.

    It only determines what the user is asking JARVIS to do.
    """

    def parse(self, message):
        if not isinstance(message, str):
            return {
                "decision": DECISION_UNKNOWN,
                "retention": None,
            }

        normalized = self._normalize(message)

        if not normalized:
            return {
                "decision": DECISION_UNKNOWN,
                "retention": None,
            }

        # Questions must be checked before approval/rejection.
        if self._is_retention_question(normalized):
            return {
                "decision": DECISION_QUESTION,
                "retention": None,
            }

        retention = self._parse_retention(normalized)

        if retention is not None:
            return {
                "decision": DECISION_MODIFY,
                "retention": retention,
            }

        if self._is_rejection(normalized):
            return {
                "decision": DECISION_REJECT,
                "retention": None,
            }

        if self._is_approval(normalized):
            return {
                "decision": DECISION_APPROVE,
                "retention": None,
            }

        return {
            "decision": DECISION_UNKNOWN,
            "retention": None,
        }

    def _normalize(self, message):
        return " ".join(
            message.strip().lower().split()
        )

    def _is_approval(self, message):
        approval_phrases = {
            "yes",
            "y",
            "yes please",
            "please do",
            "remember it",
            "save it",
            "save that",
            "remember that",
            "do it",
            "go ahead",
            "sure",
            "okay",
            "ok",
        }

        return message in approval_phrases

    def _is_rejection(self, message):
        rejection_phrases = {
            "no",
            "n",
            "no thanks",
            "don't",
            "dont",
            "don't remember",
            "dont remember",
            "don't save it",
            "dont save it",
            "do not remember",
            "do not save it",
            "forget it",
            "don't keep it",
            "dont keep it",
        }

        return message in rejection_phrases

    def _is_retention_question(self, message):
        """
        Detect questions about how long JARVIS will retain a
        pending memory.

        These should keep the pending memory alive rather than
        saving or rejecting it.

        Examples:

            how long
            how long?
            how long are you saving it for
            how long are you saving it for?
            how long will you remember it
            how long do you recommend
            how long should you keep it
            how long would you keep this
            what do you recommend
            what's the retention
        """

        normalized = message.rstrip("?.!").strip()

        # Broad natural-language "how long..." handling.
        #
        # A message beginning with "how long" while a memory is
        # pending is overwhelmingly a retention question.
        if normalized == "how long":
            return True

        if normalized.startswith("how long "):
            return True

        question_patterns = (
            r"^what do you recommend.*$",

            r"^what('?s| is) the retention.*$",

            r"^what is the retention.*$",

            r"^what('?s| is) the retention period.*$",

            r"^what is the retention period.*$",

            r"^what retention do you recommend.*$",
        )

        for pattern in question_patterns:
            if re.match(pattern, normalized):
                return True

        return False

    def _parse_retention(self, message):
        if message in {
            "permanent",
            "forever",
            "keep it forever",
            "remember forever",
            "make it permanent",
            "keep it permanently",
            "save permanently",
        }:
            return "permanent"

        patterns = (
            (
                r"^(?:keep it |keep this |keep that |"
                r"remember it |remember this |save it |"
                r"save this )?"
                r"(?:for )?(\d+)\s+day[s]?$",
                "days",
            ),
            (
                r"^(?:keep it |keep this |keep that |"
                r"remember it |remember this |save it |"
                r"save this )?"
                r"(?:for )?(\d+)\s+week[s]?$",
                "weeks",
            ),
            (
                r"^(?:keep it |keep this |keep that |"
                r"remember it |remember this |save it |"
                r"save this )?"
                r"(?:for )?(\d+)\s+month[s]?$",
                "months",
            ),
            (
                r"^(?:keep it |keep this |keep that |"
                r"remember it |remember this |save it |"
                r"save this )?"
                r"(?:for )?(\d+)\s+year[s]?$",
                "years",
            ),
        )

        for pattern, unit in patterns:
            match = re.match(
                pattern,
                message,
            )

            if match:
                amount = int(match.group(1))

                if amount <= 0:
                    return None

                return f"{amount}_{unit}"

        word_retention = {
            "a day": "1_days",
            "one day": "1_days",
            "a week": "1_weeks",
            "one week": "1_weeks",
            "a month": "1_months",
            "one month": "1_months",
            "a year": "1_years",
            "one year": "1_years",
        }

        if message in word_retention:
            return word_retention[message]

        phrases = {
            "for a day": "1_days",
            "for one day": "1_days",
            "for a week": "1_weeks",
            "for one week": "1_weeks",
            "for a month": "1_months",
            "for one month": "1_months",
            "for a year": "1_years",
            "for one year": "1_years",
        }

        return phrases.get(message)