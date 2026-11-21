import ast
import operator


class CalculatorTool:

    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def definition(self):
        return {
            "type": "function",
            "function": {
                "name": "calculator",
                "description": (
                    "MANDATORY tool for arithmetic. "
                    "Use this tool for every mathematical calculation "
                    "involving numbers and operators such as +, -, *, /, %, "
                    "and **. "
                    "Do not calculate arithmetic yourself. "
                    "Do not interpret expressions such as 10/2 as dates. "
                    "Also use this tool for follow-up arithmetic that depends "
                    "on a previous calculation, such as '+500', '-10', '*2', "
                    "'/4', 'add 500', 'subtract 20', or 'double that'. "
                    "Use the previous calculation result from conversation "
                    "context when resolving these expressions."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": (
                                "The complete mathematical expression to "
                                "evaluate. For follow-up arithmetic, resolve "
                                "the expression using the previous result "
                                "from the conversation."
                            )
                        }
                    },
                    "required": ["expression"]
                }
            }
        }

    def execute(self, arguments):
        if not isinstance(arguments, dict):
            return {
                "error": "Calculator arguments must be an object."
            }

        expression = arguments.get("expression")

        if not isinstance(expression, str):
            return {
                "error": "Calculator expression must be a string."
            }

        expression = expression.strip()

        if not expression:
            return {
                "error": "Calculator expression cannot be empty."
            }

        try:
            result = self._evaluate(expression)

            return {
                "result": result
            }

        except ZeroDivisionError:
            return {
                "error": "division by zero"
            }

        except (SyntaxError, ValueError):
            return {
                "error": "Unsupported expression"
            }

    def _evaluate(self, expression):
        tree = ast.parse(expression, mode="eval")
        result = self._evaluate_node(tree.body)

        # Return whole-number results as integers instead of
        # values such as 3226.0.
        if isinstance(result, float) and result.is_integer():
            return int(result)

        return result

    def _evaluate_node(self, node):

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value

            raise ValueError("Unsupported expression")

        if isinstance(node, ast.BinOp):
            operator_function = self.OPERATORS.get(type(node.op))

            if operator_function is None:
                raise ValueError("Unsupported expression")

            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)

            return operator_function(left, right)

        if isinstance(node, ast.UnaryOp):
            operator_function = self.OPERATORS.get(type(node.op))

            if operator_function is None:
                raise ValueError("Unsupported expression")

            operand = self._evaluate_node(node.operand)

            return operator_function(operand)

        raise ValueError("Unsupported expression")