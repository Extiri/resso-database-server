from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.auth import AuthData, verify_token
from app.infrastructure.database import get_session
from app.data.models import Asset, AssetFieldValue

router = APIRouter()


@router.get("/tags", response_model=list[str])
async def list_tags(
    session: AsyncSession = Depends(get_session),
    auth: AuthData = Depends(verify_token),
):
    stmt = select(Asset).options(
        selectinload(Asset.field_values),
    )
    result = await session.execute(stmt)
    assets = result.scalars().all()

    all_tags: set[str] = set()
    for asset in assets:
        if asset.field_values:
            for fv in asset.field_values:
                if fv.tag_list:
                    all_tags.update(fv.tag_list)

    sorted_tags = sorted(all_tags, key=lambda s: s.lower())
    return sorted_tags
