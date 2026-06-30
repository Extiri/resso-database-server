from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.auth import AuthData, verify_token
from app.infrastructure.database import get_session
from app.data.models import AssetTemplate, TemplateField
from app.data.schemas import (
    TemplateDTO, TemplateFieldDTO,
    CreateTemplateRequest, UpdateTemplateRequest, SuccessResponse,
)

router = APIRouter()


def _template_to_dto(tmpl: AssetTemplate, include_fields: bool = False) -> TemplateDTO:
    fields = None
    if include_fields and tmpl.fields:
        fields = [
            TemplateFieldDTO(
                name=f.name,
                type=f.type_raw_value,
                is_required=f.is_required,
                is_locked=f.is_locked,
                options_string=f.options_string,
            )
            for f in tmpl.fields
        ]
    return TemplateDTO(
        id=tmpl.id,
        name=tmpl.name,
        icon_name=tmpl.icon_name,
        is_default=tmpl.is_default,
        fields=fields,
    )


@router.get("/templates", response_model=list[TemplateDTO])
async def list_templates(
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    stmt = select(AssetTemplate).options(
        selectinload(AssetTemplate.fields),
    ).order_by(AssetTemplate.name)
    result = await session.execute(stmt)
    templates = result.scalars().all()
    return [_template_to_dto(t, include_fields=True) for t in templates]


@router.post("/templates", response_model=SuccessResponse, status_code=201)
async def create_template(
    req: CreateTemplateRequest,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    tmpl = AssetTemplate(
        name=req.name,
        icon_name=req.icon_name,
    )
    session.add(tmpl)
    await session.flush()

    if req.fields:
        for fd in req.fields:
            tf = TemplateField(
                template_id=tmpl.id,
                name=fd.name,
                type_raw_value=fd.type,
                is_required=fd.is_required,
                is_locked=fd.is_locked,
                options_string=fd.options_string,
            )
            session.add(tf)

    await session.commit()
    return SuccessResponse(id=tmpl.id)


@router.put("/templates/{template_id}", response_model=SuccessResponse)
async def update_template(
    template_id: str,
    req: UpdateTemplateRequest,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    result = await session.execute(
        select(AssetTemplate).where(AssetTemplate.id == template_id)
    )
    tmpl = result.scalar_one_or_none()
    if tmpl is None:
        raise HTTPException(status_code=404, detail="Template not found")

    if req.name is not None:
        tmpl.name = req.name
    if req.icon_name is not None:
        tmpl.icon_name = req.icon_name
    if req.fields is not None:
        existing = await session.execute(
            select(TemplateField).where(TemplateField.template_id == template_id)
        )
        for f in existing.scalars().all():
            await session.delete(f)
        for fd in req.fields:
            tf = TemplateField(
                template_id=template_id,
                name=fd.name,
                type_raw_value=fd.type,
                is_required=fd.is_required,
                is_locked=fd.is_locked,
                options_string=fd.options_string,
            )
            session.add(tf)
    await session.commit()
    return SuccessResponse()


@router.delete("/templates/{template_id}", response_model=SuccessResponse)
async def delete_template(
    template_id: str,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    result = await session.execute(
        select(AssetTemplate).where(AssetTemplate.id == template_id)
    )
    tmpl = result.scalar_one_or_none()
    if tmpl is None:
        raise HTTPException(status_code=404, detail="Template not found")

    from app.data.models import Asset
    astmt = select(Asset).where(Asset.template_id == template_id)
    aresult = await session.execute(astmt)
    for asset in aresult.scalars().all():
        asset.template_id = None

    await session.delete(tmpl)
    await session.commit()
    return SuccessResponse()
