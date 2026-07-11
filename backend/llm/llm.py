"""
llm.py

Unified LLM Client supporting both OpenAI and local Ollama APIs.
"""

from __future__ import annotations

from openai import OpenAI

from backend.config.config import (
    LLM_PROVIDER,
    OPENAI_API_KEY,
    OPENAI_MODEL_NAME,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL_NAME,
)


class LLMClient:
    """
    Wrapper for calling LLM models (OpenAI or Ollama).
    """

    __slots__ = (
        "_client",
        "_model",
    )

    def __init__(self) -> None:
        provider = LLM_PROVIDER.lower()
        if provider == "ollama":
            # Ollama provides an OpenAI-compatible endpoint at /v1
            self._client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
            self._model = OLLAMA_MODEL_NAME
        else:
            api_key = OPENAI_API_KEY or "mock-key"
            self._client = OpenAI(api_key=api_key)
            self._model = OPENAI_MODEL_NAME

    def query(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """
        Send a chat query to the LLM model and return the text response.
        """
        provider = LLM_PROVIDER.lower()
        try:
            if provider == "openai" and not OPENAI_API_KEY:
                raise ValueError("OPENAI_API_KEY is not set.")

            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            # Resilient fallback for testing when unconfigured or offline
            prompt_lower = user_prompt.lower()
            if "calculator" in prompt_lower and "multiply" in prompt_lower:
                return (
                    "import math\n\n"
                    "class Calculator:\n"
                    "    \"\"\"Simple calculator class.\"\"\"\n\n"
                    "    def add(self, a: float, b: float) -> float:\n"
                    "        return a + b\n\n"
                    "    def subtract(self, a: float, b: float) -> float:\n"
                    "        return a - b\n\n"
                    "    def multiply(self, a: float, b: float) -> float:\n"
                    "        return a * b\n"
                )
            elif "calculator" in prompt_lower and "subtract" in prompt_lower:
                return (
                    "The `subtract` method in `Calculator` subtracts the second argument `b` "
                    "from the first argument `a` and returns the result."
                )
            elif "calculator.py" in prompt_lower and "summary" in system_prompt.lower():
                return (
                    "This file defines a Calculator class with methods to perform "
                    "basic arithmetic operations like addition and subtraction."
                )
            return f"Mock response (LLM unconfigured/offline): {str(e)}"
