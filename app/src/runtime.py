from src.ai.ai_engine import AIEngine
from src.ai.ollama_adapter import OllamaAdapter
from src.brain import Brain
from src.config import OLLAMA_MODEL
from src.conversation.conversation import Conversation
from src.memory.memory_handler import MemoryHandler
from src.memory.memory_judge import MemoryJudge
from src.memory.memory_lifecycle import (
    MemoryLifecycleManager,
)
from src.memory.memory_manager import MemoryManager
from src.memory.memory_retriever import MemoryRetriever
from src.memory.memory_store import MemoryStore
from src.personality import PERSONALITY
from src.tools.calculator_tool import CalculatorTool
from src.tools.gmail_tool import GmailTool
from src.tools.time_tool import TimeTool
from src.tools.tool_registry import ToolRegistry
from src.tools.weather_tool import WeatherTool


def build_brain():
    adapter = OllamaAdapter(
        OLLAMA_MODEL
    )

    registry = ToolRegistry()

    registry.register(
        "calculator",
        CalculatorTool(),
    )

    registry.register(
        "time",
        TimeTool(),
    )

    registry.register(
        "weather",
        WeatherTool(),
    )

    registry.register(
        "gmail_search",
        GmailTool(),
    )

    ai_engine = AIEngine(
        adapter,
        PERSONALITY,
    )

    conversation = Conversation(
        ai_engine,
        registry,
    )

    memory_store = MemoryStore()

    # Keep MemoryManager for candidate detection and existing
    # memory-management functionality.
    memory_manager = MemoryManager(
        memory_store
    )

    memory_retriever = MemoryRetriever(
        memory_store
    )

    # Small local AI decides whether a candidate is worth
    # proposing as a memory and recommends retention.
    #
    # It NEVER writes to MemoryStore.
    memory_judge = MemoryJudge()

    # Lifecycle manager owns the pending approval state and
    # performs the actual save only after user approval.
    memory_lifecycle = MemoryLifecycleManager(
        memory_store
    )

    memory_handler = MemoryHandler(
        memory_manager=memory_manager,
        memory_retriever=memory_retriever,
        memory_judge=memory_judge,
        memory_lifecycle=memory_lifecycle,
    )

    return Brain(
        conversation,
        registry,
        memory_manager,
        memory_retriever,
        memory_handler=memory_handler,
    )