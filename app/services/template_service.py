from langchain_core.prompts import PromptTemplate
from sqlalchemy.orm import Session

from app.constants import TemplateAction
from app.models import Template
from app.templates import (
    balance_template,
    change_plan_template,
    fin_template,
    inicio_template,
    intent_prompt,
    last_bill_template,
    new_service_template,
    other_template,
    unpaid_bills_template,
)
from app.utils.exceptions import TemplateNotFoundError


class TemplateService:
    def __init__(self, db: Session):
        self.db = db

    def get_template(self, action: TemplateAction) -> PromptTemplate:

        """if action == TemplateAction.INTENCION:
            return intent_prompt
        elif action == TemplateAction.INICIO:
            return inicio_template
        elif action == TemplateAction.FIN:
            return fin_template
        elif action == TemplateAction.OTRO:
            return other_template
        elif action == TemplateAction.SALDO:
            return balance_template
        elif action == TemplateAction.BOLETASIMPAGAS:
            return unpaid_bills_template
        elif action == TemplateAction.ULTIMABOLETA:
            return last_bill_template
        elif action == TemplateAction.CAMBIARPLAN:
            return change_plan_template
        elif action == TemplateAction.NUEVOSERVICIO:
            return new_service_template"""

        template = (
            self.db.query(Template).filter(Template.action == action.value).first()
        )

        if not template:
            raise TemplateNotFoundError(action.value)

        prompt_template = PromptTemplate(
            input_variables=[
                "customer_id",
                "customer_name",
                "customer_address",
                "customer_email",
                "customer_phone",
                "service_id",
                "conversation_history",
                "current_message",
                "agent_pais",
                "agent_name",
                "agent_sex",
                "pais",
                "channel",
                "balance",
                "unpaid_bills",
                "last_bill",
                "plans",
            ],
            template=template.template,
        )

        return prompt_template
