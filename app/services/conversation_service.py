"""Service layer for conversation-related business logic."""

from typing import Optional

from sqlalchemy.orm import Session

from app.constants import ChatRole, ConversationStatus
from app.models import Chat, Conversation


class ConversationService:
    """Service for managing conversation messages and state."""

    @staticmethod
    def add_conversation(
        db: Session,
        conversation_id: int,
        customer_message: Optional[str] = None,
        llm_response: Optional[str] = None,
        close_conversation: bool = False,
        external_data: dict = None,
        category: Optional[str] = None,
    ) -> None:
        if external_data is None:
            external_data = {}

        if customer_message:
            customer_chat = Chat(
                conversation_id=conversation_id,
                text=customer_message,
                role=ChatRole.USER.value,
                meta=None,
            )
            db.add(customer_chat)

        if llm_response:
            meta = {
                "external_data": external_data,
                "category": category,
            }
            llm_chat = Chat(
                conversation_id=conversation_id,
                text=llm_response,
                role=ChatRole.ASSISTANT.value,
                meta=meta,
            )
            db.add(llm_chat)

        if close_conversation:
            db.query(Conversation).filter(Conversation.id == conversation_id).update(
                {"status": ConversationStatus.INACTIVE.value}
            )

        db.commit()
