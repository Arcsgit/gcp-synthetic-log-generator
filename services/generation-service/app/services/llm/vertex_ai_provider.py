import logging
from typing import Optional

import httpx

from app.services.llm.base_llm_provider import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class VertexAIProvider(BaseLLMProvider):
    """Google Vertex AI provider (Gemini models) with token tracking."""

    def __init__(
        self,
        project_id: str,
        location: str = "us-central1",
        model: str = "gemini-1.5-pro",
        access_token: Optional[str] = None,
        timeout: float = 120.0,
    ):
        self.project_id = project_id
        self.location = location
        self.model = model
        self.access_token = access_token
        self.timeout = timeout

    def _build_endpoint(self) -> str:
        return (
            f"https://{self.location}-aiplatform.googleapis.com/v1/"
            f"projects/{self.project_id}/locations/{self.location}/"
            f"publishers/google/models/{self.model}:generateContent"
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000,
    ) -> LLMResponse:
        contents = [{"role": "user", "parts": [{"text": prompt}]}]

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",  # Force JSON output
            },
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }

        headers = {
            "Content-Type": "application/json",
        }
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        endpoint = self._build_endpoint()
        logger.info(f"Calling Vertex AI | model={self.model} | temp={temperature}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(endpoint, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        candidate = data["candidates"][0]
        content = candidate["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})

        total_tokens = usage.get("totalTokenCount")
        prompt_tokens = usage.get("promptTokenCount")
        completion_tokens = usage.get("candidatesTokenCount")

        result = LLMResponse(
            content=content,
            model=self.model,
            tokens_used=total_tokens,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            finish_reason=candidate.get("finishReason", "STOP"),
        )

        logger.info(
            f"Vertex AI response received | "
            f"total_tokens={total_tokens} | "
            f"finish={result.finish_reason}"
        )
        return result

    def get_provider_name(self) -> str:
        return "vertexai"

    def get_model_name(self) -> str:
        return self.model

# """Google Vertex AI LLM provider"""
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
# class VertexAIProvider(BaseLLMProvider):
#     """Google Vertex AI provider"""
#
#     def __init__(
#             self,
#             project_id: str,
#             location: str = "us-central1",
#             model: str = "gemini-1.5-pro",
#             access_token: Optional[str] = None
#     ):
#         self.project_id = project_id
#         self.location = location
#         self.model = model
#         self.access_token = access_token
#         self.timeout = httpx.Timeout(120.0)
#
#     async def generate(
#             self,
#             prompt: str,
#             system_prompt: Optional[str] = None,
#             temperature: float = 0.7,
#             max_tokens: int = 4000
#     ) -> LLMResponse:
#         """Generate response from Vertex AI"""
#
#         logger.info(f"🤖 Calling Vertex AI with model: {self.model}")
#
#         # Build Gemini API request
#         contents = []
#         if system_prompt:
#             contents.append({"role": "system", "parts": [{"text": system_prompt}]})
#         contents.append({"role": "user", "parts": [{"text": prompt}]})
#
#         url = (
#             f"https://{self.location}-aiplatform.googleapis.com/v1/"
#             f"projects/{self.project_id}/locations/{self.location}/"
#             f"publishers/google/models/{self.model}:generateContent"
#         )
#
#         async with httpx.AsyncClient(timeout=self.timeout) as client:
#             response = await client.post(
#                 url,
#                 headers={
#                     "Authorization": f"Bearer {self.access_token}",
#                     "Content-Type": "application/json"
#                 },
#                 json={
#                     "contents": contents,
#                     "generation_config": {
#                         "temperature": temperature,
#                         "maxOutputTokens": max_tokens,
#                         "responseMimeType": "application/json"
#                     }
#                 }
#             )
#             response.raise_for_status()
#             data = response.json()
#
#         content = data["candidates"][0]["content"]["parts"][0]["text"]
#
#         logger.info(f"✅ Vertex AI response received")
#
#         return LLMResponse(
#             content=content,
#             model=self.model,
#             tokens_used=data.get("usageMetadata", {}).get("totalTokenCount"),
#             finish_reason=data["candidates"][0].get("finishReason")
#         )
#
#     def get_provider_name(self) -> str:
#         return "vertex_ai"