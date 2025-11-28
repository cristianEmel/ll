from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.sql.sqltypes import JSON

from app.constants import ConversationStatus

Base = declarative_base()


class Model(Base):
    __tablename__ = "models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    is_thinking = Column(Boolean, nullable=False, default=False)
    temperature = Column(Float, nullable=False, default=0.7)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    agents_primary = relationship(
        "Agent", foreign_keys="Agent.model_id", back_populates="model"
    )
    agents_auxiliary_1 = relationship(
        "Agent",
        foreign_keys="Agent.first_auxiliary_model_id",
        back_populates="first_auxiliary_model",
    )
    agents_auxiliary_2 = relationship(
        "Agent",
        foreign_keys="Agent.second_auxiliary_model_id",
        back_populates="second_auxiliary_model",
    )
    agents_retriever = relationship(
        "Agent",
        foreign_keys="Agent.retriever_model_id",
        back_populates="retriever_model",
    )
    agents_text_generation = relationship(
        "Agent",
        foreign_keys="Agent.text_generation_model_id",
        back_populates="text_generation_model",
    )


class DataSource(Base):

    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    source = Column(String(20), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    data = relationship("Data", back_populates="source")


class Data(Base):
    __tablename__ = "data"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)
    source = relationship("DataSource", back_populates="data")
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Agent(Base):
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    sex = Column(String(50), nullable=False)
    country = Column(String(50), nullable=True)
    params = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    retriever_chroma = Column(String(100), nullable=True)

    # Foreign keys to Model table
    model_id = Column(Integer, ForeignKey("models.id"), nullable=False)
    first_auxiliary_model_id = Column(Integer, ForeignKey("models.id"), nullable=True)
    second_auxiliary_model_id = Column(Integer, ForeignKey("models.id"), nullable=True)
    retriever_model_id = Column(Integer, ForeignKey("models.id"), nullable=False)
    text_generation_model_id = Column(Integer, ForeignKey("models.id"), nullable=False)

    # Relationships
    model = relationship(
        "Model", foreign_keys=[model_id], back_populates="agents_primary"
    )
    first_auxiliary_model = relationship(
        "Model",
        foreign_keys=[first_auxiliary_model_id],
        back_populates="agents_auxiliary_1",
    )
    second_auxiliary_model = relationship(
        "Model",
        foreign_keys=[second_auxiliary_model_id],
        back_populates="agents_auxiliary_2",
    )
    retriever_model = relationship(
        "Model", foreign_keys=[retriever_model_id], back_populates="agents_retriever"
    )
    text_generation_model = relationship(
        "Model",
        foreign_keys=[text_generation_model_id],
        back_populates="agents_text_generation",
    )
    conversations = relationship("Conversation", back_populates="agent")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    status = Column(
        String(20), nullable=False, server_default=ConversationStatus.ACTIVE.value
    )
    channel = Column(String(20), nullable=False)

    customer_data = Column(JSON, nullable=True)
    environment_data = Column(JSON, nullable=True)

    # Relationships
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    agent = relationship("Agent", back_populates="conversations")
    chats = relationship("Chat", back_populates="conversation")

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="valid_status",
        ),
        CheckConstraint(
            "channel IN ('whatsapp', 'email')",
            name="valid_channel",
        ),
    )


class Template(Base):
    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(50), nullable=False, unique=True, index=True)
    template = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Chat(Base):
    __tablename__ = "chats"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    text = Column(Text, nullable=True)
    meta = Column(JSON, nullable=True)
    role = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    conversation = relationship("Conversation", back_populates="chats")

    # Check constraints
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant', 'system')", name="valid_role"),
    )


class Validator(Base):
    __tablename__ = "validators"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(
        Integer, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False
    )
    point = Column(Float, nullable=False)
    expected_response = Column(Text, nullable=True)
    expected_category = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    chat = relationship("Chat", backref="validators")
