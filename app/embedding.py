import logging
from typing import List

import requests
from langchain_core.embeddings import Embeddings

from app.utils.exceptions import ExternalAPIError

logger = logging.getLogger(__name__)


class LMStudioEmbeddings(Embeddings):

    def __init__(self, model: str, base_url: str):
        self.model = model
        self.base_url = base_url

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self._get_embeddings(texts)

    def embed_query(self, text: str) -> List[float]:
        result = self._get_embeddings([text])
        return result[0] if result else []

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        try:
            response = requests.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model, "input": texts},
                timeout=60.0,
            )
            response.raise_for_status()

            data = response.json()
            if "embeddings" not in data:
                raise ValueError("Response missing 'embeddings' field")

            return data["embeddings"]
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting embeddings for model {self.model}: {str(e)}")
            raise ExternalAPIError(
                f"Failed to get embeddings: {str(e)}",
                status_code=getattr(e.response, "status_code", None),
            ) from e
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing embeddings response: {str(e)}")
            raise ExternalAPIError(
                f"Invalid embeddings response format: {str(e)}"
            ) from e
