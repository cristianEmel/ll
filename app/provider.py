import logging

import requests
from langchain_ollama import ChatOllama

from app.core.config import settings
from app.models import Model
from app.utils.exceptions import ExternalAPIError

logger = logging.getLogger(__name__)


class Provider:
    def __init__(
        self,
        model: Model,
        provider: str,
        temperature: float = 0.1,
        max_tokens: int = 15,
    ):
        self.model = model
        self.provider = provider.lower()
        self.temperature = temperature
        self.max_tokens = max_tokens

    def inference(self, formatted_prompt: str, message: str) -> str:
        if self.provider == "ollama":
            return self._call_ollama(formatted_prompt, message)
        elif self.provider == "routellm":
            return self._call_routellm(formatted_prompt, message)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def _call_ollama(self, formatted_prompt: str, message: str) -> str:

        try:
            ollama_client = ChatOllama(
                model=self.model.name,
                base_url=settings.llm_base_url,
                temperature=self.model.temperature,
                reasoning=self.model.is_thinking,
            )

            response = ollama_client.invoke(formatted_prompt)
            return str(response.content).strip()
        except Exception as e:
            logger.error(f"Error calling Ollama API: {str(e)}")
            raise ExternalAPIError(f"Failed to call Ollama API: {str(e)}") from e

    def _call_routellm(self, formatted_prompt: str, message: str) -> str:
        try:
            body = {
                "model": self.model.name,
                "messages": [
                    {"role": "system", "content": str(formatted_prompt)},
                    {"role": "user", "content": message},
                ],
                "stream": False,
                "max_tokens": self.max_tokens,
                "temperature": 0.9,
            }

            headers = {
                "Content-Type": "application/json",
                "Authorization": settings.api_key,
            }

            response = requests.post(
                settings.routellm_url, json=body, headers=headers, timeout=60.0
            )
            response.raise_for_status()

            return response.json()["choices"][0]["message"]["content"].strip()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error calling RouteLLM API: {str(e)}")
            raise ExternalAPIError(
                f"Failed to call RouteLLM API: {str(e)}",
                status_code=getattr(e.response, "status_code", None),
            ) from e
        except (KeyError, IndexError) as e:
            logger.error(f"Error parsing RouteLLM response: {str(e)}")
            raise ExternalAPIError(
                f"Invalid response format from RouteLLM API: {str(e)}"
            ) from e
