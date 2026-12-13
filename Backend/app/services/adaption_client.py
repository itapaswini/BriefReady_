
import logging
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(dotenv_path=None):
        """Load a simple KEY=VALUE .env file when python-dotenv is unavailable."""
        if dotenv_path is None:
            return False

        dotenv_path = Path(dotenv_path)
        if not dotenv_path.is_file():
            return False

        loaded = False
        for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
                loaded = True

        return loaded

from adaption import Adaption

logger = logging.getLogger("briefready.adaption")

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_FILE)

MODEL_ID = "gemma-4-31b-it"
MAX_OUTPUT_TOKENS = 1200

_client = None


def get_client() -> Adaption:
    """Create and reuse the Adaption client."""

    global _client

    if _client is None:
        api_key = (os.getenv("ADAPTION_API_KEY") or "").strip()

        if not api_key or api_key.startswith("enter_your_"):
            raise RuntimeError(
                "ADAPTION_API_KEY is missing. "
                "Configure it in Backend/.env or Render Environment Variables."
            )

        _client = Adaption(api_key=api_key)

    return _client


def generate_text(
    prompt: str,
    max_output_tokens: int = MAX_OUTPUT_TOKENS,
) -> str:
    """Send a prompt to Gemma through Adaption."""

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
            raise RuntimeError("Gemma returned an empty response.")

        return output.strip()

    except Exception:
        logger.exception("Adaption API request failed.")
        raise
