import logging
from typing import Optional

import httpx

from app.services.llm.base_llm_provider import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class OllamaProvider(BaseLLMProvider):
    """Ollama local LLM provider using /api/chat with proper role separation."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: float = 300.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000,
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",  # Force JSON output
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "stop": [],
            },
        }

        logger.info(f"Calling Ollama API | model={self.model} | temp={temperature}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        content = data.get("message", {}).get("content", "")
        tokens_used = data.get("eval_count")
        prompt_tokens = data.get("prompt_eval_count")

        result = LLMResponse(
            content=content,
            model=self.model,
            tokens_used=tokens_used,
            prompt_tokens=prompt_tokens,
            completion_tokens=tokens_used,
            finish_reason=data.get("done_reason", "stop"),
        )

        logger.info(
            f"Ollama response received | "
            f"eval_count={tokens_used} | "
            f"done={data.get('done')}"
        )
        return result

    def get_provider_name(self) -> str:
        return "ollama"

    def get_model_name(self) -> str:
        return self.model

# """Ollama local LLM provider"""
#
# import logging
# from typing import Optional
# import httpx
#
# from app.services.llm.base_llm_provider import BaseLLMProvider, LLMResponse
#
# logger = logging.getLogger(__name__)
#
#
# class OllamaProvider(BaseLLMProvider):
#     """Ollama local LLM provider"""
#
#     def __init__(
#             self,
#             base_url: str = "http://localhost:11434",
#             model: str = "llama3:8b"
#     ):
#         self.base_url = base_url
#         self.model = model
#         self.timeout = httpx.Timeout(300.0)  # Longer timeout for local models
#
#     async def generate(
#             self,
#             prompt: str,
#             system_prompt: Optional[str] = None,
#             temperature: float = 0.7,
#             max_tokens: int = 4000
#     ) -> LLMResponse:
#         """Generate response from Ollama"""
#
#         logger.info(f"🤖 Calling Ollama with model: {self.model}")
#
#         full_prompt = prompt
#         if system_prompt:
#             full_prompt = f"{system_prompt}\n\n{prompt}"
#
#         async with httpx.AsyncClient(timeout=self.timeout) as client:
#             response = await client.post(
#                 f"{self.base_url}/api/generate",
#                 json={
#                     "model": self.model,
#                     "prompt": full_prompt,
#                     "stream": False,
#                     "options": {
#                         "temperature": temperature,
#                         "num_predict": max_tokens
#                     },
#                     "format": "json"  # Force JSON output
#                 }
#             )
#             response.raise_for_status()
#             data = response.json()
#
#         logger.info(f"✅ Ollama response received")
#
#         return LLMResponse(
#             content=data["response"],
#             model=self.model,
#             tokens_used=None,  # Ollama doesn't return token count
#             finish_reason=data.get("done_reason")
#         )
#
#     def get_provider_name(self) -> str:
#         return "ollama"