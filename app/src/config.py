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

LLM_BACKEND = os.getenv("JARVIS_LLM_BACKEND", "mlx")
MLX_MAIN_HOST = "http://127.0.0.1:11434/v1"
MLX_ROUTER_HOST = "http://127.0.0.1:11435/v1"
MLX_MAIN_MODEL = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
MLX_ROUTER_MODEL = "mlx-community/Qwen3-0.6B-4bit"

HTTP_TIMEOUT = float(
    os.getenv(
        "JARVIS_HTTP_TIMEOUT",
        "5"
    )
)
