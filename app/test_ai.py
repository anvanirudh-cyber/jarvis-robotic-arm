from config.settings import MODEL_NAME
from src.ai.mlx_adapter import MLXAdapter
from src.config import MLX_MAIN_HOST


def main():
    adapter = MLXAdapter(model_name=MODEL_NAME, host=MLX_MAIN_HOST)

    response = adapter.generate(
        "Who are you?"
    )

    print(response.text)


if __name__ == "__main__":
    main()
