"""Pydantic schemas matching APIModels.swift (camelCase Python = camelCase JSON)"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


def to_camel(string: str) -> str:
    words = string.split("_")
    return words[0] + "".join(w.capitalize() for w in words[1:])


class CamelCaseModel(BaseModel):
    model_config = {
        "alias_generator": to_camel,
        "populate_by_name": True,
    }

    def model_dump(self, **kwargs):
        kwargs.setdefault("by_alias", True)
        return super().model_dump(**kwargs)


class FieldValueDTO(CamelCaseModel):
    type: str
    string_value: Optional[str] = None
    date_value: Optional[datetime] = None
    bool_value: Optional[bool] = None
    double_value: Optional[float] = None
    tag_list: Optional[list[str]] = None
    file_data: Optional[str] = None  # base64-encoded
    referenced_asset_ids: Optional[list[str]] = None


class DependencyDTO(CamelCaseModel):
    name: str
    version: str
    sort_order: int = 0


class BasicAssetDTO(CamelCaseModel):
    id: str
    name: str
    template_name: Optional[str] = None


class AssetDetailDTO(CamelCaseModel):
    id: str
    name: str
    template_id: Optional[str] = None
    template_name: Optional[str] = None
    provider: Optional[str] = None
    is_external: bool = False
    is_managed: bool = False
    managed_resource_id: Optional[str] = None
    created_by_name: Optional[str] = None
    note: str = ""
    custom_icon_name: Optional[str] = None
    custom_image_data: Optional[str] = None  # base64-encoded
    created_at: datetime
    last_opened_at: Optional[datetime] = None
    open_count: int = 0
    needs_attention_date: Optional[datetime] = None
    fields: dict[str, FieldValueDTO] = {}
    dependencies: list[DependencyDTO] = []


class CreateAssetRequest(CamelCaseModel):
    name: str
    template_id: Optional[str] = None
    provider: Optional[str] = None
    fields: Optional[dict[str, FieldValueDTO]] = None
    dependencies: Optional[list[DependencyDTO]] = None
    is_managed: bool = False
    managed_resource_id: Optional[str] = None
    created_by_name: Optional[str] = None
    note: Optional[str] = None
    custom_icon_name: Optional[str] = None
    custom_image_data: Optional[str] = None
    needs_attention_date: Optional[datetime] = None


class UpdateAssetRequest(CamelCaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    fields: Optional[dict[str, FieldValueDTO]] = None
    dependencies: Optional[list[DependencyDTO]] = None
    is_managed: Optional[bool] = None
    managed_resource_id: Optional[str] = None
    created_by_name: Optional[str] = None
    note: Optional[str] = None
    custom_icon_name: Optional[str] = None
    custom_image_data: Optional[str] = None
    needs_attention_date: Optional[datetime] = None


class TemplateFieldDTO(CamelCaseModel):
    name: str
    type: str
    is_required: bool = False
    is_locked: bool = False
    options_string: Optional[str] = None


class TemplateDTO(CamelCaseModel):
    id: str
    name: str
    icon_name: Optional[str] = None
    is_default: bool = False
    fields: Optional[list[TemplateFieldDTO]] = None


class CreateTemplateRequest(CamelCaseModel):
    name: str
    icon_name: Optional[str] = None
    fields: Optional[list[TemplateFieldDTO]] = None


class UpdateTemplateRequest(CamelCaseModel):
    name: Optional[str] = None
    icon_name: Optional[str] = None
    fields: Optional[list[TemplateFieldDTO]] = None


class ErrorResponse(CamelCaseModel):
    error: str


class SuccessResponse(CamelCaseModel):
    status: str = "success"
    id: Optional[str] = None
