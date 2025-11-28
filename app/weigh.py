import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

import chromadb
from langchain_chroma import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.vectorstores import VectorStoreRetriever

from app.constants import ProviderEnum, TemplateAction
from app.core.config import settings
from app.embedding import LMStudioEmbeddings
from app.models import Agent, Model
from app.provider import Provider

logger = logging.getLogger(__name__)


class Ensemble:

    def __init__(
        self,
        intent_prompt: PromptTemplate,
        agent: Agent,
        temperature: float = 0.1,
        message: Optional[str] = None,
        provider: ProviderEnum = ProviderEnum.OLLAMA.value,
    ):

        self.intent_prompt = intent_prompt
        self.embeddings_provider = settings.llm_base_url
        self.temperature = temperature
        self.message = message
        self.inference_provider = provider

        # Store Model database rows instead of ChatOllama instances
        self.models: List[Model] = []
        if agent.model:
            self.models.append(agent.model)
        if agent.first_auxiliary_model:
            self.models.append(agent.first_auxiliary_model)
        if agent.second_auxiliary_model:
            self.models.append(agent.second_auxiliary_model)

        if not self.models:
            raise RuntimeError("No models available for ensemble")

        self.agent = agent
        self.retriever = self._initialize_retriever()

    def _initialize_retriever(self) -> VectorStoreRetriever:
        retriever_model_name = (
            self.agent.retriever_model.name
            if self.agent.retriever_model
            else "default-embedding-model"
        )
        embeddings = LMStudioEmbeddings(
            model=retriever_model_name, base_url=self.embeddings_provider
        )
        client = chromadb.PersistentClient(path=settings.chroma_db_path)

        vector_store = Chroma(
            collection_name=self.agent.retriever_chroma,
            embedding_function=embeddings,
            client=client,
        )

        return vector_store.as_retriever(search_kwargs={"k": 3})

    def _get_relevant_documents(self, query: str) -> str:

        docs = self.retriever.vectorstore.similarity_search(query=query, k=5)
        conversation_histories = []

        for doc in docs:
            doc_type = doc.metadata.get("category", TemplateAction.OTRO.value)
            conversation_histories.append(
                f"<texto_cliente>{doc.page_content}</texto_cliente>"
                f" \n Categoria: {doc_type}"
            )

        result = "\n\n".join(conversation_histories)
        return result

    def _invoke_model(
        self, model: Model, message: str, conversations: str
    ) -> Optional[str]:

        try:
            provider = Provider(model=model, provider=self.inference_provider)
            prompt = self.intent_prompt.format(conversation_history=conversations)

            response = provider.inference(prompt, message)
            return response.strip()
        except Exception as e:
            logger.error(f"Error invoking model {model.name}: {str(e)}")
            return None

    def _extract_category(self, response: str) -> str:

        if not response:
            return TemplateAction.OTRO.value

        response_lower = response.lower()
        if ":" not in response_lower:
            return TemplateAction.OTRO.value
        response_lower = response_lower.split(":")[1].strip()
        response_lower = "".join(filter(str.isalpha, response_lower))

        valid_categories = [
            TemplateAction.SALDO.value,
            TemplateAction.BOLETASIMPAGAS.value,
            TemplateAction.ULTIMABOLETA.value,
            TemplateAction.FIN.value,
            TemplateAction.OTRO.value,
            TemplateAction.CAMBIARPLAN.value,
            TemplateAction.NUEVOSERVICIO.value,
        ]

        if response_lower in valid_categories:
            return response_lower

        return TemplateAction.OTRO.value

    def _select_most_common_response(self, responses: List[str]) -> Dict[str, Any]:

        if not responses:
            return {
                "category": "otro",
                "confidence": 0.0,
                "model_count": 0,
                "responses": [],
            }

        categories = [self._extract_category(response) for response in responses]
        category_counts = Counter(categories)
        most_common_category, count = category_counts.most_common(1)[0]

        confidence = count / len(responses)

        return {
            "category": most_common_category,
            "confidence": confidence,
            "model_count": len(responses),
            "responses": responses,
            "category_counts": dict(category_counts),
        }

    def run(self) -> Dict[str, Any]:
        conversations = self._get_relevant_documents(self.message)

        responses = []
        with ThreadPoolExecutor(max_workers=len(self.models)) as executor:
            future_to_model = {
                executor.submit(
                    self._invoke_model, model, self.message, conversations
                ): model
                for model in self.models
            }

            for future in as_completed(future_to_model):
                model = future_to_model[future]
                try:
                    response = future.result()
                    if response is not None:
                        responses.append(response)
                except Exception as e:
                    logger.error(
                        f"Error getting result from model {model.name}: {str(e)}"
                    )

        result = self._select_most_common_response(responses)
        result["message"] = self.message
        result["escalate"] = result["category"] in [
            TemplateAction.OTRO.value,
            TemplateAction.NUEVOSERVICIO.value,
        ]
        result["conversations_found"] = bool(conversations.strip())

        return result
