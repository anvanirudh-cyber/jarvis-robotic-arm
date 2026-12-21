
import json
import asyncio
import logging
import time
import re

from src.ai.ai_response import AIResponse
from src.ai.tool_router import ToolRouter
from src.ai.tool_request_builder import ToolRequestBuilder
from src.capabilities.apple_apps_capability import AppleAppsCapability
from src.capabilities.calculator_capability import CalculatorCapability
from src.capabilities.capability_registry import CapabilityRegistry
from src.capabilities.time_capability import TimeCapability
from src.capabilities.weather_capability import WeatherCapability
from src.context.conversation_context import ConversationContext
from src.context.follow_up_resolver import FollowUpResolver
from src.memory.memory_handler import MemoryHandler
from src.tools.tool_executor import ToolExecutor


logger = logging.getLogger(__name__)


def _split_sentences(text):
    """Split safe sentence boundaries; keep decimals and abbreviations intact."""
    boundaries = []
    for match in re.finditer(r"(?:[.!?](?=\s|$)|\n+)", text):
        index = match.start()
        if match.group() != "\n" and index > 0 and index + 1 < len(text):
            if text[index - 1].isdigit() and text[index + 1].isdigit():
                continue
            prefix = text[:index].rstrip().split()[-1]
            if len(prefix) <= 3 and prefix.replace(".", "").isalpha():
                continue
        boundaries.append(match.end())
    if not boundaries:
        return [], text
    sentences = [text[start:end].strip() for start, end in zip([0] + boundaries[:-1], boundaries)]
    return [sentence for sentence in sentences if sentence], text[boundaries[-1]:]


class Brain:
    """Coordinate request stages; capabilities own domain-specific behavior."""

    def __init__(
        self,
        conversation,
        tool_registry,
        memory_manager=None,
        memory_retriever=None,
        tool_router=None,
        tool_request_builder=None,
        tool_executor=None,
        capabilities=None,
        memory_handler=None,
    ):
        self.conversation = conversation
        self.tool_registry = tool_registry
        self.context = ConversationContext()
        self.follow_up_resolver = FollowUpResolver()
        self.tool_router = tool_router or ToolRouter()
        self.tool_request_builder = tool_request_builder or ToolRequestBuilder()
        self.tool_executor = tool_executor or ToolExecutor(tool_registry)
        self.capabilities = capabilities or CapabilityRegistry([
            AppleAppsCapability(),
            CalculatorCapability(),
            WeatherCapability(self.follow_up_resolver),
            TimeCapability(),
        ])
        self.memory_handler = memory_handler or MemoryHandler(
            memory_manager,
            memory_retriever,
        )

        # When a weather request has no location, ask the user and
        # interpret their next message as the requested location.
        self.pending_weather_location = False
        self.pending_weather_date = None

    def think(self, message):
        # Resolve a location reply before normal routing. For example:
        # User: "What's the weather now?"
        # JARVIS: "Which location would you like the weather for?"
        # User: "Issaquah"
        if self.pending_weather_location:
            return self._handle_pending_weather_location(message)

        context_snapshot = self.context.snapshot()

        memory_response, route_result = asyncio.run(
            self._parallel_preflight(message)
        )
        if memory_response is not None:
            return memory_response

        capability_response = self.capabilities.handle_message(
            message,
            self.context,
            self.tool_executor,
        )
        if capability_response is not None:
            return capability_response

        brain_start = time.perf_counter()
        memory_context = self.memory_handler.build_context(message)
        previous_tool = self._get_previous_tool()

        if route_result["route"] != "none":
            try:
                request = self.tool_request_builder.build(
                    route_result["route"], message, previous_tool=previous_tool,
                )
            except ValueError:
                logger.warning("Tool argument construction failed; using primary model")
                request = None
            if request is not None:
                return self._handle_fast_tool_request(
                    request,
                    route_result,
                    brain_start,
                )

        return self._handle_conversation(
            message,
            memory_context,
            context_snapshot,
            brain_start,
            think=route_result["route"] == "deep",
        )

    async def _parallel_preflight(self, message):
        previous_tool = self._get_previous_tool()
        memory_task = asyncio.to_thread(
            self.memory_handler.handle_message,
            message,
        )
        route_task = asyncio.to_thread(
            self._select_route,
            message,
            previous_tool,
        )
        return await asyncio.gather(memory_task, route_task)

    def stream_reply(self, message):
        """Yield complete sentences while preserving the normal ledger."""
        if self.pending_weather_location:
            response = self._handle_pending_weather_location(message)
            yield response.text
            return

        context_snapshot = self.context.snapshot()
        memory_response, route_result = asyncio.run(self._parallel_preflight(message))
        if memory_response is not None:
            yield memory_response.text
            return

        capability_response = self.capabilities.handle_message(
            message, self.context, self.tool_executor
        )
        if capability_response is not None:
            yield capability_response.text
            return

        previous_tool = self._get_previous_tool()
        if route_result["route"] != "none":
            try:
                request = self.tool_request_builder.build(
                    route_result["route"], message, previous_tool=previous_tool,
                )
            except ValueError:
                logger.warning("Tool argument construction failed; using primary model")
                request = None
            if request is not None:
                response = self._handle_fast_tool_request(
                    request, route_result, time.perf_counter()
                )
                yield response.text
                return

        memory_context = self.memory_handler.build_context(message)
        conversation = self.conversation
        conversation.ledger.append({"role": "user", "content": message})
        messages = list(conversation.ledger)
        if memory_context:
            messages.insert(0, {"role": "system", "content": memory_context})
        messages.insert(0, {"role": "system", "content": conversation.ai_engine.system_prompt})

        full_text = ""
        pending = ""
        for chunk in conversation.ai_engine.adapter.generate_stream(
            messages, conversation.tool_registry.definitions()
        ):
            full_text += chunk
            pending += chunk
            sentences, pending = _split_sentences(pending)
            for sentence in sentences:
                yield sentence

        if pending.strip():
            yield pending.strip()
        conversation.ledger.append({"role": "assistant", "content": full_text})
        self.context.advance_unchanged(context_snapshot)

    def _handle_pending_weather_location(self, message):
        location = (
            message.strip().strip(" \t\r\n?!.,")
            if isinstance(message, str)
            else ""
        )

        if not location:
            return AIResponse(
                text="Please tell me the city or location.",
                metadata={"response_time_ms": 0},
            )

        if location.lower() in {
            "cancel",
            "never mind",
            "nevermind",
            "stop",
            "exit",
            "quit",
        }:
            self.pending_weather_location = False
            self.pending_weather_date = None

            return AIResponse(
                text="Okay, I've cancelled that weather request.",
                metadata={"response_time_ms": 0},
            )

        arguments = {"location": location}

        if self.pending_weather_date:
            arguments["date"] = self.pending_weather_date

        # Clear the pending state before executing so a failed request
        # doesn't accidentally treat the next unrelated message as a city.
        self.pending_weather_location = False
        self.pending_weather_date = None

        route_result = {
            "route": "weather",
            "latency_ms": 0.0,
            "metadata": {"pending_location_reply": True},
        }

        return self._handle_fast_tool_request(
            {
                "tool": "weather",
                "arguments": arguments,
            },
            route_result,
            time.perf_counter(),
        )

    def _select_route(self, message, previous_tool):
        start = time.perf_counter()
        try:
            result = self.tool_router.select(
                message,
                previous_tool=previous_tool,
            )
        except Exception as exc:
            logger.warning(
                "Tool router fallback: route=none reason=%s",
                type(exc).__name__,
            )
            result = {
                "route": "none",
                "latency_ms": (time.perf_counter() - start) * 1000,
                "metadata": {"error": True},
            }

        return result

    def _handle_fast_tool_request(self, request, route_result, brain_start):
        tool_name = request["tool"]
        arguments = request["arguments"]

        # Never call the weather tool without a valid location.
        # Ask for the missing information instead.
        if tool_name == "weather":
            location = arguments.get("location")

            if not isinstance(location, str) or not location.strip():
                self.pending_weather_location = True
                requested_date = arguments.get("date")
                self.pending_weather_date = (
                    requested_date
                    if isinstance(requested_date, str)
                    and requested_date.strip()
                    else None
                )

                return AIResponse(
                    text="Which location would you like the weather for?",
                    metadata={
                        "response_time_ms": self._elapsed(brain_start),
                        "tool_router": route_result,
                    },
                )

        tool_start = time.perf_counter()
        result = self.tool_executor.execute_request(tool_name, arguments)
        tool_ms = (time.perf_counter() - tool_start) * 1000
        self._append_tool_result(tool_name, result)

        if "error" in result:
            self.context.clear()
            return self._error_response(result["error"], {
                "response_time_ms": self._elapsed(brain_start),
                "tool_router": route_result,
            })

        self.capabilities.handle_tool_result(
            tool_name,
            arguments,
            result,
            self.context,
        )
        return AIResponse(
            text=self._format_tool_result(tool_name, result),
            metadata={
                "response_time_ms": self._elapsed(brain_start),
                "tool_router": route_result,
                "brain_timing": {
                    "brain_total_ms": self._elapsed(brain_start),
                    "context_prep_ms": 0.0,
                    "router_ms": route_result.get("latency_ms", 0.0),
                    "model_ms": 0.0,
                    "tool_ms": round(tool_ms, 2),
                    "finalization_ms": 0.0,
                    "final_llm_ms": 0.0,
                },
            },
        )

    def _handle_conversation(
        self,
        message,
        memory_context,
        context_snapshot,
        brain_start,
        think=False,
    ):
        model_start = time.perf_counter()
        if think:
            response = self.conversation.reply(message, context=memory_context, think=True)
        else:
            response = self.conversation.reply(message, context=memory_context)
        model_ms = (time.perf_counter() - model_start) * 1000

        if not response.tool_calls:
            self.context.advance_unchanged(context_snapshot)
            return self._attach_timings(
                response,
                brain_start,
                model_ms=model_ms,
            )

        results = []
        tool_timings = []
        tool_start = time.perf_counter()

        for tool_call in response.tool_calls:
            function = tool_call["function"] if isinstance(tool_call, dict) else tool_call.function
            tool_name = function["name"] if isinstance(function, dict) else function.name
            raw_arguments = function["arguments"] if isinstance(function, dict) else function.arguments
            arguments, argument_error = self.tool_executor.normalize_arguments(
                raw_arguments,
            )
            call_start = time.perf_counter()
            result = (
                argument_error
                if argument_error is not None
                else self.tool_executor.execute_request(tool_name, arguments)
            )
            tool_timings.append({
                "tool": tool_name,
                "duration_ms": round(
                    (time.perf_counter() - call_start) * 1000,
                    2,
                ),
            })
            self._append_tool_result(tool_name, result)
            results.append((tool_name, result))

            if "error" in result:
                self.context.clear()
                return self._error_response(result["error"], response.metadata)

            self.capabilities.handle_tool_result(
                tool_name,
                arguments,
                result,
                self.context,
            )

        tool_ms = (time.perf_counter() - tool_start) * 1000

        if len(results) == 1:
            tool_name, result = results[0]
            self.context.advance_unchanged(context_snapshot)
            return self._attach_timings(
                AIResponse(
                    text=self._format_tool_result(tool_name, result),
                    metadata=response.metadata,
                ),
                brain_start,
                model_ms=model_ms,
                tool_ms=tool_ms,
                tool_timings=tool_timings,
            )

        self.context.advance_unchanged(context_snapshot)
        final_start = time.perf_counter()
        final_response = self.conversation.ai_engine.generate(
            self.conversation.ledger,
            self.tool_registry.definitions(),
            think=False,
        )
        final_llm_ms = (time.perf_counter() - final_start) * 1000
        return self._attach_timings(
            final_response,
            brain_start,
            model_ms=model_ms,
            tool_ms=tool_ms,
            final_llm_ms=final_llm_ms,
            tool_timings=tool_timings,
        )

    def _append_tool_result(self, tool_name, result):
        self.conversation.ledger.append({
            "role": "tool",
            "name": tool_name,
            "content": json.dumps(result),
        })

    def _format_tool_result(self, tool_name, result):
        formatted = self.capabilities.format_result(tool_name, result)
        return formatted if formatted is not None else json.dumps(result)

    def _get_previous_tool(self):
        ledger = getattr(self.conversation, "ledger", None)
        if not isinstance(ledger, list):
            return None
        for entry in reversed(ledger):
            if isinstance(entry, dict) and entry.get("role") == "tool":
                return entry.get("name")
        return None

    def _attach_timings(
        self,
        response,
        brain_start,
        *,
        model_ms=0.0,
        tool_ms=0.0,
        final_llm_ms=0.0,
        tool_timings=None,
    ):
        metadata = dict(response.metadata or {})
        timing = {
            "brain_total_ms": self._elapsed(brain_start),
            "context_prep_ms": 0.0,
            "model_ms": round(model_ms, 2),
            "tool_ms": round(tool_ms, 2),
            "finalization_ms": round(final_llm_ms, 2),
            "final_llm_ms": round(final_llm_ms, 2),
        }
        if tool_timings:
            timing["tools"] = tool_timings
        metadata["brain_timing"] = timing
        response.metadata = metadata
        return response

    @staticmethod
    def _elapsed(start):
        return round((time.perf_counter() - start) * 1000, 2)

    @staticmethod
    def _error_response(error, metadata):
        return AIResponse(text=str(error), metadata=metadata)
