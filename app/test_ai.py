from config.settings import MODEL_NAME
from src.ai.ollama_adapter import OllamaAdapter


def main():
    adapter = OllamaAdapter(model_name=MODEL_NAME)

    response = adapter.generate(
        "Who are you?"
    )

    print(response.text)


if __name__ == "__main__":
    main()