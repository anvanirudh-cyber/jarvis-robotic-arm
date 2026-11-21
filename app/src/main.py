import logging

from src.logging_config import configure_logging
from src.runtime import build_brain


logger = logging.getLogger(__name__)


def main():
    configure_logging()

    logger.info("JARVIS starting")

    brain = build_brain()

    logger.info(
        "JARVIS initialized with %d tools",
        len(brain.tool_registry.tools),
    )

    while True:
        message = input("You: ").strip()

        if message.lower() == "exit":
            logger.info("JARVIS shutting down")
            break

        if not message:
            continue

        response = brain.think(message)

        print(f"JARVIS: {response.text}")
        print(
            f"Response time: "
            f"{response.metadata.get('response_time_ms', 0)} ms"
        )


if __name__ == "__main__":
    main()
