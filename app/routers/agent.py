import logging

import chromadb
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database import get_db
from app.models import Agent
from app.schemas import (
    AgentCreateRequest,
    AgentListResponse,
    AgentResponse,
    AgentUpdateRequest,
)
from app.utils.exceptions import ChromaCollectionNotFoundError
from app.utils.validators import validate_models

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])


def validate_chroma_collection(collection_name: str) -> bool:
    try:
        client = chromadb.PersistentClient(path=settings.chroma_db_path)
        collections = client.list_collections()
        collection_names = [col.name for col in collections]
        return collection_name in collection_names
    except Exception as e:
        logger.warning(f"Could not validate ChromaDB collection: {e}")
        return True


@router.post("", response_model=AgentResponse)
async def create_agent(request: AgentCreateRequest, db: Session = Depends(get_db)):

    validate_models(
        db,
        {
            "model": request.model_id,
            "first_auxiliary_model": request.first_auxiliary_model_id,
            "second_auxiliary_model": request.second_auxiliary_model_id,
            "retriever_model": request.retriever_model_id,
            "text_generation_model": request.text_generation_model_id,
        },
    )

    if not validate_chroma_collection(request.retriever_chroma):
        raise HTTPException(
            status_code=404,
            detail=str(ChromaCollectionNotFoundError(request.retriever_chroma)),
        )

    db_agent = Agent(
        name=request.name,
        sex=request.sex.value,
        country=request.country,
        model_id=request.model_id,
        first_auxiliary_model_id=request.first_auxiliary_model_id,
        second_auxiliary_model_id=request.second_auxiliary_model_id,
        retriever_model_id=request.retriever_model_id,
        text_generation_model_id=request.text_generation_model_id,
        params=request.params,
        retriever_chroma=request.retriever_chroma,
    )
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    return db_agent


@router.get("", response_model=AgentListResponse)
async def list_agents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    total = db.query(Agent).count()
    agents = db.query(Agent).offset(skip).limit(limit).all()

    return AgentListResponse(agents=agents, total=total)


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int, request: AgentUpdateRequest, db: Session = Depends(get_db)
):
    db_agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not db_agent:
        raise HTTPException(
            status_code=404, detail=f"Agent with id {agent_id} not found"
        )

    # Build dict of models to validate (only if provided)
    models_to_validate = {}
    if request.model_id is not None:
        models_to_validate["model"] = request.model_id
    if request.first_auxiliary_model_id is not None:
        models_to_validate["first_auxiliary_model"] = request.first_auxiliary_model_id
    if request.second_auxiliary_model_id is not None:
        models_to_validate["second_auxiliary_model"] = request.second_auxiliary_model_id
    if request.retriever_model_id is not None:
        models_to_validate["retriever_model"] = request.retriever_model_id
    if request.text_generation_model_id is not None:
        models_to_validate["text_generation_model"] = request.text_generation_model_id

    if models_to_validate:
        validate_models(db, models_to_validate)

    # Validate chroma collection if changed
    if request.retriever_chroma is not None:
        if not validate_chroma_collection(request.retriever_chroma):
            raise HTTPException(
                status_code=404,
                detail=str(ChromaCollectionNotFoundError(request.retriever_chroma)),
            )

    # Update fields if provided
    if request.name is not None:
        db_agent.name = request.name
    if request.sex is not None:
        db_agent.sex = request.sex.value
    if request.country is not None:
        db_agent.country = request.country
    if request.model_id is not None:
        db_agent.model_id = request.model_id
    if request.first_auxiliary_model_id is not None:
        db_agent.first_auxiliary_model_id = request.first_auxiliary_model_id
    if request.second_auxiliary_model_id is not None:
        db_agent.second_auxiliary_model_id = request.second_auxiliary_model_id
    if request.retriever_model_id is not None:
        db_agent.retriever_model_id = request.retriever_model_id
    if request.text_generation_model_id is not None:
        db_agent.text_generation_model_id = request.text_generation_model_id
    if request.params is not None:
        db_agent.params = request.params
    if request.retriever_chroma is not None:
        db_agent.retriever_chroma = request.retriever_chroma

    db.commit()
    db.refresh(db_agent)
    return db_agent
