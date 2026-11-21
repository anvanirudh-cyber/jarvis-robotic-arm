from dataclasses import dataclass, field


@dataclass
class AIResponse:
    text: str
    metadata: dict = field(default_factory=dict)
    tool_calls: list = field(default_factory=list)