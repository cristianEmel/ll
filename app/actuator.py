from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.constants import (
    ROLE_LABEL_ASISTENTE,
    ROLE_LABEL_CLIENTE,
    ChatRole,
    ProviderEnum,
    TemplateAction,
)
from app.core.config import settings
from app.models import Agent, Chat
from app.provider import Provider
from app.schemas import Customer, Environment
from app.services.template_service import TemplateService
from app.tools import InfoRetriever
from app.utils.validators import validate_by_id_model_exists

LLM_BASE_URL = settings.llm_base_url
logger = logging.getLogger(__name__)


class MessageConstructor:

    def __init__(
        self,
        customer: Customer,
        environment: Environment,
        service_id: int,
        action: str,
        message: str,
        agent: Agent,
        conversation_id: int,
        channel: str,
        db: Session,
        provider: ProviderEnum = ProviderEnum.OLLAMA.value,
        inference_temperature: float = 0.1,
        inference_max_tokens: int = 15,
    ) -> None:
        super().__init__()
        self.customer = customer
        self.environment = environment
        self.service_id = service_id
        self.action = action
        self.message = message
        self.conversation_id = conversation_id
        self.agent = agent
        self.channel = channel
        self.db = db
        self.text_generation_model = validate_by_id_model_exists(
            db, agent.text_generation_model_id
        )
        self.info_retriever = InfoRetriever(
            url=self.environment.url,
            token=self.environment.token,
        )
        self.template_service = TemplateService(db)
        self.inference_provider = provider
        self.inference_temperature = inference_temperature
        self.inference_max_tokens = inference_max_tokens

    def _get_conversation(self) -> list[str]:

        chats = (
            self.db.query(Chat)
            .filter(Chat.conversation_id == self.conversation_id)
            .order_by(Chat.created_at)
            .all()
        )

        messages = []
        for chat in chats:
            role_label = (
                ROLE_LABEL_CLIENTE
                if chat.role == ChatRole.USER.value
                else ROLE_LABEL_ASISTENTE
            )
            messages.append(f"{role_label}: {chat.text}")
        return messages

    def _get_template(self) -> str:
        action_templates = {
            "saldo": TemplateAction.SALDO,
            "boletasimpagas": TemplateAction.BOLETASIMPAGAS,
            "ultimaboleta": TemplateAction.ULTIMABOLETA,
            "cambiarplan": TemplateAction.CAMBIARPLAN,
            "nuevoservicio": TemplateAction.NUEVOSERVICIO,
            "fin": TemplateAction.FIN,
            "inicio": TemplateAction.INICIO,
            "otro": TemplateAction.OTRO,
        }
        action_enum = action_templates.get(self.action)
        if not action_enum:
            raise ValueError(f"Unknown action: {self.action}")
        return self.template_service.get_template(action_enum)

    def _get_extra_data(self) -> tuple[dict, bool]:

        try:

            match self.action:
                case TemplateAction.SALDO.value:
                    return (
                        self.info_retriever.get_balance(self.customer.customer_id),
                        True,
                    )
                case TemplateAction.BOLETASIMPAGAS.value:
                    return (
                        self.info_retriever.get_unpaid_bills(self.customer.customer_id),
                        True,
                    )
                case TemplateAction.ULTIMABOLETA.value:
                    return (
                        self.info_retriever.get_last_bill(self.customer.customer_id),
                        True,
                    )
                case TemplateAction.CAMBIARPLAN.value:
                    return (
                        self.info_retriever.get_plans(self.customer.type_customer),
                        True,
                    )
                case TemplateAction.NUEVOSERVICIO.value:
                    return (
                        self.info_retriever.get_plans(self.customer.type_customer),
                        True,
                    )
                case TemplateAction.FIN.value:
                    return {}, True
                case TemplateAction.INICIO.value:
                    return {}, True
                case TemplateAction.OTRO.value:
                    return {}, True
        except Exception as e:
            logger.error(f"Error getting extra data: {e}")
            return {}, False

    def run(self) -> tuple[str, dict, bool]:
        template = self._get_template()
        extra_data, success = self._get_extra_data()
        conversation_history = self._get_conversation()

        provider = Provider(
            model=self.text_generation_model,
            provider=self.inference_provider,
            temperature=self.inference_temperature,
            max_tokens=self.inference_max_tokens,
        )
        prompt = template.format(
            **{
                "customer_id": self.customer.customer_id,
                "customer_name": self.customer.complete_name,
                "customer_address": self.customer.complete_address,
                "customer_email": self.customer.email,
                "customer_phone": self.customer.phone,
                "service_id": self.service_id,
                "conversation_history": conversation_history,
                "current_message": self.message,
                "agent_pais": self.agent.country,
                "agent_name": self.agent.name,
                "agent_sex": self.agent.sex,
                "pais": self.agent.country,
                "channel": self.channel,
                "balance": extra_data.get("balance", 0),
                "unpaid_bills": extra_data.get("unpaid_bills", []),
                "last_bill": extra_data.get("last_bill", {}),
                "plans": extra_data.get("plans", []),
            }
        )

        response = provider.inference(prompt, "").strip()
        return response, extra_data, success
