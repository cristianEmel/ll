from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.constants import (
    AgentSex,
    ConversationChannel,
    ConversationStatus,
    TemplateAction,
)


class CustomerType(str, Enum):
    NATURAL = "natural"
    COMPANY = "company"


class Customer(BaseModel):
    customer_id: int
    first_name: str
    last_name: Optional[str] = None
    type_customer: Optional[int] = None
    document_number: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    address_brujula_id: Optional[int] = None
    complement_direction: Optional[str] = None

    @property
    def complete_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def complete_address(self) -> str:
        return f"{self.address} {self.complement_direction}"


class Environment(BaseModel):
    url: str
    token: str


class ConversationRequest(BaseModel):
    message: str = Field(..., min_length=1)


class DataType(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class StartConversationRequest(BaseModel):
    customer: Customer
    environment: Environment
    channel: ConversationChannel
    agent_id: int
    status: Optional[str] = ConversationStatus.ACTIVE.value


class ConversationResponse(BaseModel):
    response: str
    escalate: bool
    message: Optional[str] = None
    extra_data: Optional[Dict[str, Any]] = {}


class ChatResponse(BaseModel):
    id: int
    message: str


class AgentCreateRequest(BaseModel):
    name: str
    sex: AgentSex
    country: Optional[str] = None
    model_id: int
    first_auxiliary_model_id: Optional[int] = None
    second_auxiliary_model_id: Optional[int] = None
    retriever_model_id: int
    text_generation_model_id: int
    params: Optional[Dict[str, Any]] = None
    retriever_chroma: str


class AgentUpdateRequest(BaseModel):
    name: Optional[str] = None
    sex: Optional[AgentSex] = None
    country: Optional[str] = None
    model_id: Optional[int] = None
    first_auxiliary_model_id: Optional[int] = None
    second_auxiliary_model_id: Optional[int] = None
    retriever_model_id: Optional[int] = None
    text_generation_model_id: Optional[int] = None
    params: Optional[Dict[str, Any]] = None
    retriever_chroma: Optional[str] = None


class AgentResponse(BaseModel):
    id: int
    name: str
    sex: str
    country: Optional[str] = None
    model_id: int
    first_auxiliary_model_id: Optional[int] = None
    second_auxiliary_model_id: Optional[int] = None
    retriever_model_id: int
    text_generation_model_id: int
    params: Optional[Dict[str, Any]] = {}
    retriever_chroma: str

    class Config:
        from_attributes = True


class AgentListResponse(BaseModel):
    agents: List[AgentResponse]
    total: int


class VectorServiceRequest(BaseModel):
    model_id: int


class VectorServiceResponse(BaseModel):
    success: bool
    collection_name: str
    documents_processed: int


# Template schemas
class TemplateCreateRequest(BaseModel):
    action: TemplateAction
    template: str = Field(..., min_length=1)


class TemplateUpdateRequest(BaseModel):
    template: str


class TemplateResponse(BaseModel):
    id: int
    action: str
    template: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TemplateListResponse(BaseModel):
    templates: List["TemplateResponse"]
    total: int


# Model schemas
class ModelCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    is_thinking: bool = False
    temperature: float = 0.7


class ModelUpdateRequest(BaseModel):
    is_thinking: bool
    temperature: float


class ModelResponse(BaseModel):
    id: int
    name: str
    is_thinking: bool
    temperature: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ModelListResponse(BaseModel):
    models: List["ModelResponse"]
    total: int


class ValidatorCreateRequest(BaseModel):
    point: float = Field(ge=0, le=10)
    expected_response: Optional[str] = None
    expected_category: Optional[str] = TemplateAction


class ValidatorResponse(BaseModel):
    id: int
    chat_id: int
    point: float
    expected_response: Optional[str] = None
    expected_category: Optional[str] = TemplateAction

    class Config:
        from_attributes = True
