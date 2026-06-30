import base64
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.auth import AuthData, verify_token
from app.infrastructure.database import get_session
from app.data.models import (
    Asset, AssetTemplate, AssetFieldValue, TemplateField, AssetDependency,
)
from app.data.schemas import (
    AssetDetailDTO, BasicAssetDTO, FieldValueDTO, DependencyDTO,
    CreateAssetRequest, UpdateAssetRequest, SuccessResponse,
    ErrorResponse,
)
from app.services.query_parser import parse_query, QueryError

router = APIRouter()


def _asset_to_basic_dto(asset: Asset) -> BasicAssetDTO:
    return BasicAssetDTO(
        id=asset.id,
        name=asset.name,
        template_name=asset.template.name if asset.template else None,
    )


def _field_value_to_dto(fv: AssetFieldValue) -> FieldValueDTO:
    file_data_b64 = None
    if fv.file_data is not None:
        file_data_b64 = base64.b64encode(fv.file_data).decode("utf-8")

    return FieldValueDTO(
        type=fv.field.type_raw_value if fv.field else "singleLineText",
        string_value=fv.string_value,
        date_value=fv.date_value,
        bool_value=fv.bool_value,
        double_value=fv.double_value,
        tag_list=fv.tag_list,
        file_data=file_data_b64,
        referenced_asset_ids=fv.referenced_asset_ids,
    )


def _asset_to_detail_dto(asset: Asset) -> AssetDetailDTO:
    custom_image_b64 = None
    if asset.custom_image_data is not None:
        custom_image_b64 = base64.b64encode(asset.custom_image_data).decode("utf-8")

    fields_dict: dict[str, FieldValueDTO] = {}
    if asset.field_values:
        for fv in asset.field_values:
            if fv.field:
                fields_dict[fv.field.name] = _field_value_to_dto(fv)

    deps = []
    if asset.dependencies:
        for d in asset.dependencies:
            deps.append(DependencyDTO(
                name=d.name,
                version=d.version,
                sort_order=d.sort_order,
            ))

    return AssetDetailDTO(
        id=asset.id,
        name=asset.name,
        template_id=asset.template.id if asset.template else None,
        template_name=asset.template.name if asset.template else None,
        provider=asset.provider,
        is_external=asset.is_external,
        is_managed=asset.is_managed,
        managed_resource_id=asset.managed_resource_id,
        created_by_name=asset.created_by_name,
        note=asset.note or "",
        custom_icon_name=asset.custom_icon_name,
        custom_image_data=custom_image_b64,
        created_at=asset.created_at,
        last_opened_at=asset.last_opened_at,
        open_count=asset.open_count,
        needs_attention_date=asset.needs_attention_date,
        fields=fields_dict,
        dependencies=deps,
    )


def _validate_field_value(field: TemplateField, dto: FieldValueDTO) -> Optional[str]:
    ftype = field.type_raw_value
    if ftype in ("tags",):
        if dto.tag_list is None:
            return f"Field '{field.name}' requires tag_list"
        if dto.string_value or dto.bool_value is not None or dto.double_value is not None or dto.date_value:
            return f"Field '{field.name}' only accepts tag_list"
    elif ftype in ("boolean",):
        if dto.bool_value is None:
            return f"Field '{field.name}' requires bool_value"
        if dto.string_value or dto.double_value is not None or dto.date_value or dto.tag_list:
            return f"Field '{field.name}' only accepts bool_value"
    elif ftype in ("currency",):
        if dto.double_value is None:
            return f"Field '{field.name}' requires double_value"
        if dto.string_value or dto.bool_value is not None or dto.date_value or dto.tag_list:
            return f"Field '{field.name}' only accepts double_value"
    elif ftype in ("date", "expirationDate"):
        if dto.date_value is None:
            return f"Field '{field.name}' requires date_value"
        if dto.string_value or dto.bool_value is not None or dto.double_value is not None or dto.tag_list:
            return f"Field '{field.name}' only accepts date_value"
    elif ftype in ("reference",):
        if dto.referenced_asset_ids is None:
            return f"Field '{field.name}' requires referenced_asset_ids"
        if dto.string_value or dto.bool_value is not None or dto.double_value is not None or dto.date_value or dto.tag_list:
            return f"Field '{field.name}' only accepts referenced_asset_ids"
    elif ftype in ("file", "encryptedFile"):
        if dto.file_data is None:
            return f"Field '{field.name}' requires file_data"
        if dto.string_value or dto.bool_value is not None or dto.double_value is not None or dto.date_value or dto.tag_list:
            return f"Field '{field.name}' only accepts file_data"
    elif ftype in ("singleLineText", "textMenu", "url", "connection", "longText"):
        if dto.string_value is None:
            return f"Field '{field.name}' requires string_value"
        if dto.bool_value is not None or dto.double_value is not None or dto.date_value or dto.tag_list:
            return f"Field '{field.name}' only accepts string_value"
    return None


def _apply_field_value(fv: AssetFieldValue, dto: FieldValueDTO):
    fv.string_value = dto.string_value
    fv.date_value = dto.date_value
    fv.bool_value = dto.bool_value
    fv.double_value = dto.double_value
    fv.tag_list = dto.tag_list
    fv.referenced_asset_ids = dto.referenced_asset_ids
    if dto.file_data is not None:
        fv.file_data = base64.b64decode(dto.file_data)


@router.get("/assets", response_model=list[BasicAssetDTO])
async def list_assets(
    name: Optional[str] = Query(None),
    tags: Optional[str] = Query(None),
    template: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    stmt = select(Asset).options(
        selectinload(Asset.template),
        selectinload(Asset.field_values).selectinload(AssetFieldValue.field),
    ).order_by(Asset.name)
    result = await session.execute(stmt)
    assets = list(result.scalars().all())

    if name:
        name_lower = name.lower()
        assets = [a for a in assets if name_lower in a.name.lower()]

    if tags:
        required_tags = [t.strip() for t in tags.split(",") if t.strip()]
        if required_tags:
            filtered = []
            for a in assets:
                asset_tags = []
                if a.field_values:
                    for fv in a.field_values:
                        if fv.field and fv.field.type_raw_value == "tags" and fv.tag_list:
                            asset_tags.extend(fv.tag_list)
                if all(t in asset_tags for t in required_tags):
                    filtered.append(a)
            assets = filtered

    if template:
        template_lower = template.lower()
        assets = [a for a in assets if a.template and template_lower in a.template.name.lower()]

    if query:
        try:
            filter_node = parse_query(query)
        except QueryError as e:
            raise HTTPException(status_code=400, detail=f"Query parse error: {e}")

        template_fields_cache: dict[str, list[dict]] = {}

        async def _get_template_fields(tid):
            if tid is None:
                return []
            if tid not in template_fields_cache:
                fstmt = select(TemplateField).where(TemplateField.template_id == tid)
                fres = await session.execute(fstmt)
                fields = list(fres.scalars().all())
                template_fields_cache[tid] = [
                    {"id": f.id, "name": f.name, "type": f.type_raw_value}
                    for f in fields
                ]
            return template_fields_cache[tid]

        filtered = []
        for a in assets:
            tid = a.template_id
            tf = await _get_template_fields(tid)
            fv_list = []
            if a.field_values:
                for fv in a.field_values:
                    fv_list.append({
                        "field_id": fv.field_id,
                        "string_value": fv.string_value,
                        "date_value": fv.date_value.isoformat() if fv.date_value else None,
                        "bool_value": fv.bool_value,
                        "double_value": fv.double_value,
                        "tag_list": fv.tag_list or [],
                    })
            asset_dict = {
                "name": a.name,
                "provider": a.provider,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "last_opened_at": a.last_opened_at.isoformat() if a.last_opened_at else None,
                "open_count": a.open_count,
                "needs_attention_date": a.needs_attention_date.isoformat() if a.needs_attention_date else None,
            }
            if filter_node.evaluate(asset_dict, fv_list, tf):
                filtered.append(a)
        assets = filtered

    return [_asset_to_basic_dto(a) for a in assets]


@router.post("/assets", response_model=BasicAssetDTO, status_code=201)
async def create_asset(
    req: CreateAssetRequest,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    template = None
    if req.template_id:
        tres = await session.execute(
            select(AssetTemplate).where(AssetTemplate.id == req.template_id)
        )
        template = tres.scalar_one_or_none()
        if template is None:
            raise HTTPException(status_code=404, detail="Template not found")

    if req.fields and template is None:
        raise HTTPException(status_code=400, detail="Fields provided but no valid template specified")

    now = datetime.now(timezone.utc)
    asset = Asset(
        name=req.name,
        template_id=template.id if template else None,
        provider=req.provider,
        is_managed=req.is_managed,
        created_by_name=req.created_by_name or auth.username,
        note=req.note or "",
        custom_icon_name=req.custom_icon_name,
        needs_attention_date=req.needs_attention_date,
        created_at=now,
        last_opened_at=now,
    )
    if req.managed_resource_id:
        asset.managed_resource_id = req.managed_resource_id
    if req.custom_image_data:
        asset.custom_image_data = base64.b64decode(req.custom_image_data)
    session.add(asset)
    await session.flush()

    if req.fields and template and template.fields:
        provided_field_names = set(req.fields.keys())

        for tfield in template.fields:
            if tfield.is_required and tfield.name not in provided_field_names:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required field: {tfield.name}",
                )

        for field_name, value_dto in req.fields.items():
            tfield = next((f for f in template.fields if f.name == field_name), None)
            if tfield is None:
                raise HTTPException(status_code=400, detail=f"Unknown field: {field_name}")

            err = _validate_field_value(tfield, value_dto)
            if err:
                raise HTTPException(status_code=400, detail=err)

            fv = AssetFieldValue(
                asset_id=asset.id,
                field_id=tfield.id,
            )
            _apply_field_value(fv, value_dto)
            session.add(fv)

    if req.dependencies:
        for d in req.dependencies:
            dep = AssetDependency(
                asset_id=asset.id,
                name=d.name,
                version=d.version,
                sort_order=d.sort_order,
            )
            session.add(dep)

    await session.commit()
    await session.refresh(asset)

    stmt = select(Asset).options(
        selectinload(Asset.template),
        selectinload(Asset.field_values).selectinload(AssetFieldValue.field),
        selectinload(Asset.dependencies),
    ).where(Asset.id == asset.id)
    result = await session.execute(stmt)
    asset = result.scalar_one()

    return _asset_to_basic_dto(asset)


@router.get("/assets/{asset_id}", response_model=AssetDetailDTO)
async def get_asset(
    asset_id: str,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    if not _is_valid_uuid(asset_id):
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    stmt = select(Asset).options(
        selectinload(Asset.template),
        selectinload(Asset.field_values).selectinload(AssetFieldValue.field),
        selectinload(Asset.dependencies),
    ).where(Asset.id == asset_id)
    result = await session.execute(stmt)
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    asset.open_count += 1
    asset.last_opened_at = datetime.now(timezone.utc)
    await session.commit()

    return _asset_to_detail_dto(asset)


@router.put("/assets/{asset_id}", response_model=SuccessResponse)
async def update_asset(
    asset_id: str,
    req: UpdateAssetRequest,
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    if not _is_valid_uuid(asset_id):
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    stmt = select(Asset).options(
        selectinload(Asset.template),
        selectinload(Asset.field_values).selectinload(AssetFieldValue.field),
        selectinload(Asset.dependencies),
    ).where(Asset.id == asset_id)
    result = await session.execute(stmt)
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    if req.name is not None:
        asset.name = req.name
    if req.provider is not None:
        asset.provider = req.provider
    if req.is_managed is not None:
        asset.is_managed = req.is_managed
    if req.managed_resource_id is not None:
        asset.managed_resource_id = req.managed_resource_id
    if req.created_by_name is not None:
        asset.created_by_name = req.created_by_name
    if req.note is not None:
        asset.note = req.note
    if req.custom_icon_name is not None:
        asset.custom_icon_name = req.custom_icon_name
    if req.custom_image_data is not None:
        asset.custom_image_data = base64.b64decode(req.custom_image_data)
    if req.needs_attention_date is not None:
        asset.needs_attention_date = req.needs_attention_date

    if req.fields is not None:
        field_map = {fv.field_id: fv for fv in (asset.field_values or [])}
        for field_name, value_dto in req.fields.items():
            tfield = None
            if asset.template and asset.template.fields:
                tfield = next((f for f in asset.template.fields if f.name == field_name), None)
            if tfield is None:
                raise HTTPException(status_code=400, detail=f"Unknown field: {field_name}")
            err = _validate_field_value(tfield, value_dto)
            if err:
                raise HTTPException(status_code=400, detail=err)
            if tfield.id not in field_map:
                raise HTTPException(status_code=400, detail=f"Asset does not have field '{field_name}'")
            _apply_field_value(field_map[tfield.id], value_dto)

    if req.dependencies is not None:
        existing_deps_stmt = select(AssetDependency).where(AssetDependency.asset_id == asset.id)
        existing_deps_result = await session.execute(existing_deps_stmt)
        for d in existing_deps_result.scalars().all():
            await session.delete(d)
        for d in req.dependencies:
            dep = AssetDependency(
                asset_id=asset.id,
                name=d.name,
                version=d.version,
                sort_order=d.sort_order,
            )
            session.add(dep)

    await session.commit()
    return SuccessResponse()


@router.delete("/assets/{asset_id}", response_model=SuccessResponse)
async def delete_asset(
    asset_id: str,
    cascade: bool = Query(False),
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    if not _is_valid_uuid(asset_id):
        raise HTTPException(status_code=400, detail="Invalid UUID format")

    stmt = select(Asset).options(
        selectinload(Asset.field_values),
    ).where(Asset.id == asset_id)
    result = await session.execute(stmt)
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    if cascade:
        connected = await _find_connected_assets(asset_id, session)
        for conn in connected:
            await session.delete(conn)

    await session.delete(asset)
    await session.commit()
    return SuccessResponse()


async def _find_connected_assets(asset_id: str, session: AsyncSession) -> list[Asset]:
    stmt = select(AssetFieldValue).where(
        AssetFieldValue.referenced_asset_ids != None
    )
    result = await session.execute(stmt)
    connected = []
    for fv in result.scalars().all():
        if fv.referenced_asset_ids and asset_id in fv.referenced_asset_ids:
            if fv.asset_id and fv.asset_id != asset_id:
                astmt = select(Asset).where(Asset.id == fv.asset_id)
                ares = await session.execute(astmt)
                a = ares.scalar_one_or_none()
                if a:
                    connected.append(a)
    return connected


def _is_valid_uuid(s: str) -> bool:
    try:
        uuid.UUID(s)
        return True
    except ValueError:
        return False
