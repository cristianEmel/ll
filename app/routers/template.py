from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Template
from app.schemas import (
    TemplateCreateRequest,
    TemplateListResponse,
    TemplateResponse,
    TemplateUpdateRequest,
)
from app.utils.validators import (
    check_template_action_exists,
    validate_template_by_action,
)

router = APIRouter(prefix="/template", tags=["template"])


@router.post("", response_model=TemplateResponse)
async def create_template(
    request: TemplateCreateRequest, db: Session = Depends(get_db)
):
    if check_template_action_exists(db, request.action):
        raise HTTPException(
            status_code=400,
            detail=f"Template with action '{request.action}' already exists",
        )

    db_template = Template(action=request.action, template=request.template)
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template


@router.get("", response_model=TemplateListResponse)
async def list_templates(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
):
    total = db.query(Template).count()
    templates = db.query(Template).offset(skip).limit(limit).all()

    return TemplateListResponse(templates=templates, total=total)


@router.put("/action/{action}", response_model=TemplateResponse)
async def update_template_by_action(
    action: str, request: TemplateUpdateRequest, db: Session = Depends(get_db)
):
    db_template = validate_template_by_action(db, action)

    db_template.template = request.template
    db.commit()
    db.refresh(db_template)

    return db_template
