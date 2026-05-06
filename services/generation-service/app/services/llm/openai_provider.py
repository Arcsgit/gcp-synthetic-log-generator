import logging
from typing import Optional

import httpx

from app.services.llm.base_llm_provider import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """OpenAI LLM provider with full token tracking and proper error handling."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 120.0,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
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
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},  # Force JSON mode
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        logger.info(f"Calling OpenAI API | model={self.model} | temp={temperature}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})

        result = LLMResponse(
            content=choice["message"]["content"],
            model=data.get("model", self.model),
            tokens_used=usage.get("total_tokens"),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            finish_reason=choice.get("finish_reason"),
        )

        logger.info(
            f"OpenAI response received | "
            f"tokens={result.tokens_used} | "
            f"finish={result.finish_reason}"
        )
        return result

    def get_provider_name(self) -> str:
        return "openai"

    def get_model_name(self) -> str:
        return self.model

# """OpenAI LLM provider"""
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
# class OpenAIProvider(BaseLLMProvider):
#     """OpenAI API provider"""
#
#     def __init__(
#             self,
#             api_key: str,
#             model: str = "gpt-4",
#             base_url: str = "https://api.openai.com/v1"
#     ):
#         self.api_key = api_key
#         self.model = model
#         self.base_url = base_url
#         self.timeout = httpx.Timeout(120.0)
#
#     async def generate(
#             self,
#             prompt: str,
#             system_prompt: Optional[str] = None,
#             temperature: float = 0.7,
#             max_tokens: int = 4000
#     ) -> LLMResponse:
#         """Generate response from OpenAI API"""
#
#         logger.info(f"🤖 Calling OpenAI API with model: {self.model}")
#
#         messages = []
#         if system_prompt:
#             messages.append({"role": "system", "content": system_prompt})
#         messages.append({"role": "user", "content": prompt})
#
#         async with httpx.AsyncClient(timeout=self.timeout) as client:
#             response = await client.post(
#                 f"{self.base_url}/chat/completions",
#                 headers={
#                     "Authorization": f"Bearer {self.api_key}",
#                     "Content-Type": "application/json"
#                 },
#                 json={
#                     "model": self.model,
#                     "messages": messages,
#                     "temperature": temperature,
#                     "max_tokens": max_tokens,
#                     "response_format": {"type": "json_object"}  # Force JSON output
#                 }
#             )
#             response.raise_for_status()
#             data = response.json()
#
#         content = data["choices"][0]["message"]["content"]
#
#         logger.info(f"✅ OpenAI response received, tokens: {data['usage']['total_tokens']}")
#
#         return LLMResponse(
#             content=content,
#             model=data["model"],
#             tokens_used=data["usage"]["total_tokens"],
#             finish_reason=data["choices"][0]["finish_reason"]
#         )
#
#     def get_provider_name(self) -> str:
#         return "openai"