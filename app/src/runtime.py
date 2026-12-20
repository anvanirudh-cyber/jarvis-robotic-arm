from src.ai.ai_engine import AIEngine
from src.ai.mlx_adapter import MLXAdapter
from src.ai.tool_router import ToolRouter
from src.brain import Brain
from src.config import MLX_MAIN_HOST, MLX_MAIN_MODEL, MLX_ROUTER_HOST, MLX_ROUTER_MODEL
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
from src.tools.apple_mail_tool import AppleMailSearchTool
from src.tools.apple_notes_tool import AppleNotesSearchTool
from src.tools.apple_messages_tool import AppleMessagesSearchTool
from src.tools.whatsapp_search_tool import WhatsAppSearchTool
from src.tools.whatsapp_database_search_tool import WhatsAppDatabaseSearchTool
from src.tools.time_tool import TimeTool
from src.tools.tool_registry import ToolRegistry
from src.tools.weather_tool import WeatherTool


def build_brain():
    adapter = MLXAdapter(MLX_MAIN_MODEL, MLX_MAIN_HOST)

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

    registry.register("apple_mail_search", AppleMailSearchTool())
    registry.register("apple_notes_search", AppleNotesSearchTool())
    registry.register("apple_messages_search", AppleMessagesSearchTool())
    registry.register("whatsapp_search", WhatsAppSearchTool())
    registry.register("whatsapp_database_search", WhatsAppDatabaseSearchTool())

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
    small_adapter = MLXAdapter(MLX_ROUTER_MODEL, MLX_ROUTER_HOST, num_ctx=2048, max_tokens=80)
    memory_judge = MemoryJudge(adapter=small_adapter)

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
        tool_router=ToolRouter(adapter=small_adapter),
    )
