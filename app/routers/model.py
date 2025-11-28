from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Model
from app.schemas import (
    ModelCreateRequest,
    ModelListResponse,
    ModelResponse,
    ModelUpdateRequest,
    VectorServiceRequest,
    VectorServiceResponse,
)
from app.utils.validators import (
    check_model_in_use,
    check_model_name_exists,
    validate_by_id_model_exists,
)
from app.vector import vector_service

router = APIRouter(prefix="/model", tags=["model"])


@router.post("/create-collection", response_model=VectorServiceResponse)
async def create_vector_collection(
    request: VectorServiceRequest, db: Session = Depends(get_db)
):
    model = validate_by_id_model_exists(db, request.model_id)

    collection_name, documents_processed = vector_service.create_vector_collection(
        embedding_model=model.name
    )

    return VectorServiceResponse(
        success=True,
        collection_name=collection_name,
        documents_processed=documents_processed,
    )


@router.post("", response_model=ModelResponse)
async def create_model(request: ModelCreateRequest, db: Session = Depends(get_db)):
    if check_model_name_exists(db, request.name):
        raise HTTPException(
            status_code=400, detail=f"Model with name '{request.name}' already exists"
        )

    db_model = Model(
        name=request.name,
        is_thinking=request.is_thinking,
        temperature=request.temperature,
    )
    db.add(db_model)
    db.commit()
    db.refresh(db_model)
    return db_model


@router.get("", response_model=ModelListResponse)
async def list_models(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    total = db.query(Model).count()
    models = db.query(Model).offset(skip).limit(limit).all()

    return ModelListResponse(models=models, total=total)


@router.get("/{model_id}", response_model=ModelResponse)
async def get_model_by_id(model_id: int, db: Session = Depends(get_db)):
    model = validate_by_id_model_exists(db, model_id)
    return model


@router.put("/{model_id}", response_model=ModelResponse)
async def update_model(
    model_id: int, request: ModelUpdateRequest, db: Session = Depends(get_db)
):
    db_model = validate_by_id_model_exists(db, model_id)

    db_model.is_thinking = request.is_thinking
    db_model.temperature = request.temperature
    db.commit()
    db.refresh(db_model)
    return db_model


@router.delete("/{model_id}")
async def delete_model(model_id: int, db: Session = Depends(get_db)):
    db_model = validate_by_id_model_exists(db, model_id)

    if check_model_in_use(db, model_id):
        raise HTTPException(
            status_code=400,
            detail="Cannot delete model: Some agents are using this model",
        )

    db.delete(db_model)
    db.commit()
    return {"message": f"Model with id {model_id} deleted successfully"}
