import os


MLX_MAIN_HOST = "http://127.0.0.1:11436/v1"
MLX_ROUTER_HOST = "http://127.0.0.1:11437/v1"
MLX_MAIN_MODEL = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
MLX_ROUTER_MODEL = "mlx-community/Qwen3-0.6B-4bit"

HTTP_TIMEOUT = float(
    os.getenv(
        "JARVIS_HTTP_TIMEOUT",
        "5"
    )
)
