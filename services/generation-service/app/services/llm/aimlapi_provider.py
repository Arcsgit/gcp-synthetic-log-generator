import logging
from typing import Optional

import httpx

from app.services.llm.base_llm_provider import BaseLLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class AIMLAPIProvider(BaseLLMProvider):
    def __init__(
            self,
            api_key: str,
            model: str,
            base_url: str = "https://api.aimlapi.com/v1",
            timeout: float = 120.0,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._json_mode_supported = None  # Cache result

    async def _check_json_mode_support(self) -> bool:
        """Query /models endpoint to check if model supports JSON mode"""
        if self._json_mode_supported is not None:
            return self._json_mode_supported

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get("https://api.aimlapi.com/models")
                resp.raise_for_status()
                models = resp.json()

                for model in models:
                    if model.get("id") == self.model:
                        features = model.get("features", [])
                        self._json_mode_supported = "openai/chat-completion.response-format" in features
                        logger.info(f"AI/ML API model {self.model} JSON mode: {self._json_mode_supported}")
                        return self._json_mode_supported

                logger.warning(f"Model {self.model} not found in AI/ML API catalog")
                self._json_mode_supported = False
                return False

        except Exception as e:
            logger.error(f"Failed to check AI/ML API model capabilities: {e}")
            self._json_mode_supported = False
            return False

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
        }

        # ✅ Conditional JSON mode based on model capability
        if await self._check_json_mode_support():
            payload["response_format"] = {"type": "json_object"}
            logger.info(f"AI/ML API {self.model}: Using JSON mode")
        else:
            logger.info(f"AI/ML API {self.model}: JSON mode not supported, using text")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        logger.info(
            f"Calling AI/ML API | model={self.model} | temp={temperature} | json_mode={payload.get('response_format')}")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )

            # ✅ Better error handling
            if response.status_code == 500:
                logger.error(f"AI/ML API 500 error. Model {self.model} may not support requested features.")
                logger.error(f"Response: {response.text[:1000]}")
                # Don't raise immediately - let planner retry with different model
                response.raise_for_status()

            response.raise_for_status()
            data = response.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})

        return LLMResponse(
            content=choice["message"]["content"],
            model=data.get("model", self.model),
            tokens_used=usage.get("total_tokens"),
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            finish_reason=choice.get("finish_reason"),
        )

    def get_provider_name(self) -> str:
        return "aimlapi"

    def get_model_name(self) -> str:
        return self.model
