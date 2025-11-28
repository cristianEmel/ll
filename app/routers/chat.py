from app.services.template_service import TemplateService
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.actuator import MessageConstructor
from app.constants import ConversationStatus, ProviderEnum, TemplateAction
from app.database import get_db
from app.models import Conversation, Validator
from app.schemas import (
    ChatResponse,
    ConversationRequest,
    ConversationResponse,
    StartConversationRequest,
    ValidatorCreateRequest,
    ValidatorResponse,
)
from app.services.conversation_service import ConversationService
from app.utils.validators import (
    extract_customer_and_environment,
    validate_agent_exists,
    validate_chat_exists,
    validate_conversation_exists,
)
from app.weigh import Ensemble

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: StartConversationRequest, db: Session = Depends(get_db)):
    db_conversation = Conversation(
        customer_id=str(request.customer.customer_id),
        channel=request.channel.value,
        status=request.status or ConversationStatus.ACTIVE.value,
        agent_id=request.agent_id,
        customer_data=request.customer.model_dump(),
        environment_data=request.environment.model_dump(),
    )
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)

    agent = validate_agent_exists(db, request.agent_id)

    MA = MessageConstructor(
        customer=request.customer,
        environment=request.environment,
        service_id=request.customer.customer_id,
        action=TemplateAction.INICIO.value,
        message="",
        agent=agent,
        conversation_id=db_conversation.id,
        channel=request.channel.value,
        db=db,
        provider=ProviderEnum.ROUTELLM.value,
        inference_temperature=0.9,
        inference_max_tokens=100,
    )
    result = MA.run()
    ConversationService.add_conversation(
        db,
        db_conversation.id,
        llm_response=result[0],
        external_data=result[1],
        category=TemplateAction.INICIO.value,
    )

    return ChatResponse(id=db_conversation.id, message=result[0])


@router.post("/{conversation_id}/conversation", response_model=ConversationResponse)
async def conversation(
    conversation_id: int, request: ConversationRequest, db: Session = Depends(get_db)
):
    db_conversation = validate_conversation_exists(db, conversation_id)
    customer, environment = extract_customer_and_environment(db_conversation)
    agent = validate_agent_exists(db, db_conversation.agent_id)
    service = TemplateService(db)
    intent_prompt = service.get_template(TemplateAction.INTENCION)
    response = Ensemble(
        intent_prompt=intent_prompt,
        agent=agent,
        message=request.message,
        provider=ProviderEnum.ROUTELLM.value,
    ).run()

    ConversationService.add_conversation(
        db,
        conversation_id,
        customer_message=request.message,
        llm_response="El asistente, indica la categoria es: " + response["category"],
    )

    MA = MessageConstructor(
        customer=customer,
        environment=environment,
        service_id=customer.customer_id,
        action=response["category"],
        message=request.message,
        agent=agent,
        conversation_id=conversation_id,
        channel=db_conversation.channel,
        db=db,
        provider=ProviderEnum.ROUTELLM.value,
        inference_temperature=1,
        inference_max_tokens=500,
    )
    result = MA.run()
    message = result[0]
    extra_data = result[1]
    ConversationService.add_conversation(
        db,
        conversation_id,
        llm_response=message,
        external_data=extra_data,
        category=response["category"],
        close_conversation=response["escalate"] is True
        or response["category"] == TemplateAction.FIN.value,
    )

    return {
        "response": response["category"],
        "escalate": response["escalate"],
        "message": message,
    }


@router.post("/{chat_id}/calification", response_model=ValidatorResponse)
async def create_validator(
    chat_id: int, request: ValidatorCreateRequest, db: Session = Depends(get_db)
):
    validate_chat_exists(db, chat_id)

    validator = Validator(
        chat_id=chat_id,
        point=request.point,
        expected_response=request.expected_response,
        expected_category=request.expected_category,
    )
    db.add(validator)
    db.commit()
    db.refresh(validator)

    return validator
