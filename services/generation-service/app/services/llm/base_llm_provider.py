import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    content: str
    model: str
    tokens_used: Optional[int] = None
    finish_reason: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000,
    ) -> LLMResponse:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        pass

# from abc import ABC, abstractmethod
# from typing import Optional
# from pydantic import BaseModel
#
# class LLMResponse(BaseModel):
#     content: str
#     model: str
#     tokens_used: Optional[int] = None
#     finish_reason: Optional[str] = None
#
#
# class BaseLLMProvider(ABC):
#     @abstractmethod
#     async def generate(
#             self,
#             prompt: str,
#             system_prompt: Optional[str] = None,
#             temperature: float = 0.7,
#             max_tokens: int = 4000
#     ) -> LLMResponse:
#         pass
#
#     @abstractmethod
#     def get_provider_name(self) -> str:
#         pass
