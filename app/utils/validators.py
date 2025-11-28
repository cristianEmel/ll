from typing import Dict, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.constants import ConversationStatus
from app.models import Agent, Chat, Conversation, Model, Template
from app.schemas import Customer, Environment
from app.utils.exceptions import ModelNotFoundError, TemplateNotFoundError


def validate_by_id_model_exists(
    db: Session, model_id: int, model_name: str = "Model"
) -> Model:
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise ModelNotFoundError(model_id=model_id, model_name=model_name)
    return model


def validate_by_name_model_exists(db: Session, name: str) -> Model:
    model = db.query(Model).filter(Model.name == name).first()
    if not model:
        raise ModelNotFoundError(model_name=name, model_id=None)
    return model


def validate_models(
    db: Session, model_ids: Dict[str, Optional[int]]
) -> Dict[str, Model]:
    validated = {}
    for key, model_id in model_ids.items():
        if model_id is not None:
            model = validate_by_id_model_exists(
                db, model_id, key.replace("_", " ").title()
            )
            validated[key] = model
    return validated


def validate_agent_exists(db: Session, agent_id: int) -> Agent:
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(
            status_code=404, detail=f"Agent with id {agent_id} not found"
        )
    return agent


def check_model_name_exists(db: Session, name: str) -> bool:
    return db.query(Model).filter(Model.name == name).first() is not None


def check_model_in_use(db: Session, model_id: int) -> int:
    return (
        db.query(Agent)
        .filter(
            (Agent.model_id == model_id)
            | (Agent.first_auxiliary_model_id == model_id)
            | (Agent.second_auxiliary_model_id == model_id)
            | (Agent.retriever_model_id == model_id)
            | (Agent.text_generation_model_id == model_id)
        )
        .count()
    )


def check_template_action_exists(db: Session, action: str) -> bool:
    return db.query(Template).filter(Template.action == action).first() is not None


def validate_template_by_action(db: Session, action: str) -> Template:
    template = db.query(Template).filter(Template.action == action).first()
    if not template:
        raise TemplateNotFoundError(action)
    return template


def validate_conversation_exists(db: Session, conversation_id: int) -> Conversation:
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.status == ConversationStatus.ACTIVE.value,
        )
        .first()
    )
    if not conversation:
        raise HTTPException(
            status_code=400, detail=f"Conversation with id {conversation_id} not found"
        )
    return conversation


def validate_chat_exists(db: Session, chat_id: int) -> Chat:
    chat = db.query(Chat).filter(Chat.id == chat_id).first()
    if not chat:
        raise HTTPException(status_code=404, detail=f"Chat with id {chat_id} not found")
    return chat


def extract_customer_and_environment(
    conversation: Conversation,
) -> tuple[Customer, Environment]:
    customer = (
        Customer(**conversation.customer_data) if conversation.customer_data else None
    )
    environment = (
        Environment(**conversation.environment_data)
        if conversation.environment_data
        else None
    )

    if not customer or not environment:
        raise HTTPException(
            status_code=400,
            detail="Customer or environment data not found in conversation",
        )

    return customer, environment
