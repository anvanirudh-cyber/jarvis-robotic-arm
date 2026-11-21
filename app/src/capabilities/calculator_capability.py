import re

from src.ai.ai_response import AIResponse


class CalculatorCapability:

    context_type = "calculator"
    tool_name = "calculator"

    def handles_tool(self, tool_name):
        return tool_name == self.tool_name

    def handle_message(self, message, context, tool_executor):
        calculator_data = context.get_data(self.context_type)

        if calculator_data is not None:
            if (
                "left" in calculator_data
                and "operator" in calculator_data
            ):
                response = self._handle_pending(
                    message,
                    context,
                    tool_executor,
                )

                if response is not None:
                    return response

            elif "result" in calculator_data:
                response = self._handle_result_follow_up(
                    message,
                    context,
                    tool_executor,
                )

                if response is not None:
                    return response

        return self._handle_incomplete(message, context)

    def handle_tool_result(self, arguments, result, context):
        calculation_result = result.get("result")

        if calculation_result is None:
            return

        context.clear()
        context.set(
            self.context_type,
            {"result": calculation_result},
            turns=1,
        )

    def format_result(self, result):
        if "result" in result:
            return str(result["result"])

        return None

    def _handle_incomplete(self, message, context):
        normalized = message.strip().lower()

        if not normalized:
            return None

        patterns = [
            (r"^(.+?)\s+times$", "*", "multiply"),
            (r"^(.+?)\s+multiplied by$", "*", "multiply"),
            (r"^(.+?)\s+\*$", "*", "multiply"),
            (r"^(.+?)\s+divided by$", "/", "divide"),
            (r"^(.+?)\s+/$", "/", "divide"),
            (r"^(.+?)\s+plus$", "+", "add"),
            (r"^(.+?)\s+\+$", "+", "add"),
            (r"^(.+?)\s+minus$", "-", "subtract"),
            (r"^(.+?)\s+-$", "-", "subtract"),
        ]

        for pattern, operator, action in patterns:
            match = re.match(pattern, normalized)

            if not match:
                continue

            try:
                left = float(match.group(1).strip())
                if left.is_integer():
                    left = int(left)
            except ValueError:
                continue

            context.set(
                self.context_type,
                {"left": left, "operator": operator},
                turns=1,
            )

            action_text = {
                "multiply": f"What would you like to multiply {left} by?",
                "divide": f"What would you like to divide {left} by?",
                "add": f"What would you like to add to {left}?",
                "subtract": f"What would you like to subtract from {left}?",
            }

            return AIResponse(
                text=action_text[action],
                metadata={"response_time_ms": 0},
            )

        return None

    def _handle_pending(self, message, context, tool_executor):
        try:
            right = float(message.strip().lower())
            if right.is_integer():
                right = int(right)
        except ValueError:
            return None

        pending = context.consume(self.context_type)

        if pending is None:
            return None

        data = pending["data"]
        expression = f"{data['left']}{data['operator']}{right}"
        result = tool_executor.execute_request(
            self.tool_name,
            {"expression": expression},
        )

        if "error" in result:
            return self._error_response(result["error"])

        return AIResponse(
            text=self.format_result(result),
            metadata={"response_time_ms": 0},
        )

    def _handle_result_follow_up(self, message, context, tool_executor):
        result_value = context.get_data(self.context_type).get("result")
        normalized = re.sub(
            r"[?!.,]+$",
            "",
            message.strip().lower(),
        ).strip()

        patterns = [
            (r"^([+*/-])\s*(.+)$", None),
            (r"^divide (?:that )?by (.+)$", "/"),
            (r"^what is that divided by (.+)$", "/"),
            (r"^what is (?:that )?divided by (.+)$", "/"),
            (r"^add (.+)$", "+"),
            (r"^add (.+) to that$", "+"),
            (r"^multiply (?:that )?by (.+)$", "*"),
            (r"^what is that multiplied by (.+)$", "*"),
            (r"^subtract (.+)$", "-"),
        ]

        operator = None
        right_text = None

        for pattern, candidate_operator in patterns:
            match = re.match(pattern, normalized)
            if match:
                if candidate_operator is None:
                    operator = match.group(1)
                    right_text = match.group(2).strip()
                else:
                    operator = candidate_operator
                    right_text = match.group(1).strip()
                break

        if operator is None:
            return None

        try:
            right = float(right_text)
            if right.is_integer():
                right = int(right)
        except ValueError:
            return None

        context.consume(self.context_type)
        result = tool_executor.execute_request(
            self.tool_name,
            {"expression": f"{result_value}{operator}{right}"},
        )

        if "error" in result:
            return self._error_response(result["error"])

        self.handle_tool_result({}, result, context)

        return AIResponse(
            text=self.format_result(result),
            metadata={"response_time_ms": 0},
        )

    @staticmethod
    def _error_response(error):
        return AIResponse(
            text=str(error),
            metadata={"response_time_ms": 0},
        )
