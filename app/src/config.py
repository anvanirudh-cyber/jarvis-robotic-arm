import os


OLLAMA_HOST = os.getenv(
    "JARVIS_OLLAMA_HOST",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "JARVIS_OLLAMA_MODEL",
    "qwen3:4b-instruct-2507-q4_K_M"
)

OLLAMA_ROUTER_MODEL = os.getenv(
    "JARVIS_OLLAMA_ROUTER_MODEL",
    "qwen3:0.6b"
)

HTTP_TIMEOUT = float(
    os.getenv(
        "JARVIS_HTTP_TIMEOUT",
        "5"
    )
)
