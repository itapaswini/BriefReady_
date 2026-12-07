
import logging
import os

from dotenv import load_dotenv
from adaption import Adaption

logger = logging.getLogger("briefready.adaption")

load_dotenv()

MODEL_ID = "gemma-4-31b-it"
MAX_OUTPUT_TOKENS = 1200

_client = None


def get_client() -> Adaption:
    """Create and reuse the Adaption client."""

    global _client

    if _client is None:
        api_key = os.getenv("ADAPTION_API_KEY")

        if not api_key:
            raise RuntimeError(
                "ADAPTION_API_KEY is missing. "
                "Check your Backend/.env file."
            )

        _client = Adaption(api_key=api_key)

    return _client


def generate_text(
    prompt: str,
    max_output_tokens: int = MAX_OUTPUT_TOKENS,
) -> str:
    """Send a prompt to Gemma and return its text response."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if not 1 <= max_output_tokens <= 4096:
        raise ValueError(
            "max_output_tokens must be between 1 and 4096."
        )

    try:
        client = get_client()

        response = client.responses.create(
            model=MODEL_ID,
            input=prompt,
            max_output_tokens=max_output_tokens,
        )

        output = response.output_text

        if not output or not output.strip():
            raise RuntimeError(
                "Gemma returned an empty response."
            )

        return output.strip()

    except Exception:
        logger.exception("Adaption API request failed.")
        raise
