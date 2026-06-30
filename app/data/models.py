import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, Text, Float, ForeignKey, LargeBinary, JSON
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AssetTemplate(Base):
    __tablename__ = "asset_templates"

    id = Column(String, primary_key=True, default=new_uuid)
    name = Column(String, nullable=False)
    icon_name = Column(String, nullable=True)
    is_default = Column(Boolean, default=False)

    fields = relationship("TemplateField", back_populates="template", cascade="all, delete-orphan",
                          lazy="selectin")
    assets = relationship("Asset", back_populates="template", lazy="selectin")


class TemplateField(Base):
    __tablename__ = "template_fields"

    id = Column(String, primary_key=True, default=new_uuid)
    template_id = Column(String, ForeignKey("asset_templates.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    type_raw_value = Column("type", String, nullable=False)
    is_required = Column(Boolean, default=False)
    is_locked = Column(Boolean, default=False)
    options_string = Column(String, nullable=True)

    template = relationship("AssetTemplate", back_populates="fields")
    values = relationship("AssetFieldValue", back_populates="field", cascade="all, delete-orphan",
                          lazy="selectin")


class Asset(Base):
    __tablename__ = "assets"

    id = Column(String, primary_key=True, default=new_uuid)
    name = Column(String, nullable=False)
    template_id = Column(String, ForeignKey("asset_templates.id", ondelete="SET NULL"), nullable=True)
    provider = Column(String, nullable=True)
    custom_icon_name = Column(String, nullable=True)
    custom_image_data = Column(LargeBinary, nullable=True)
    managed_resource_id = Column(String, nullable=True)
    is_managed = Column(Boolean, default=False)
    is_external = Column(Boolean, default=False)
    created_by_name = Column(String, nullable=True)
    note = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)
    last_opened_at = Column(DateTime, default=utcnow)
    open_count = Column(Integer, default=0)
    needs_attention_date = Column(DateTime, nullable=True)

    template = relationship("AssetTemplate", back_populates="assets", lazy="selectin")
    field_values = relationship("AssetFieldValue", back_populates="asset", cascade="all, delete-orphan",
                                lazy="selectin")
    dependencies = relationship("AssetDependency", back_populates="asset", cascade="all, delete-orphan",
                                lazy="selectin")


class AssetFieldValue(Base):
    __tablename__ = "asset_field_values"

    id = Column(String, primary_key=True, default=new_uuid)
    asset_id = Column(String, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    field_id = Column(String, ForeignKey("template_fields.id", ondelete="CASCADE"), nullable=False)
    string_value = Column(String, nullable=True)
    date_value = Column(DateTime, nullable=True)
    bool_value = Column(Boolean, nullable=True)
    double_value = Column(Float, nullable=True)
    tag_list = Column(JSON, nullable=True)
    file_data = Column(LargeBinary, nullable=True)
    file_name = Column(String, nullable=True)
    referenced_asset_ids = Column(JSON, nullable=True)
    reminder_interval_days = Column(Integer, nullable=True)

    asset = relationship("Asset", back_populates="field_values")
    field = relationship("TemplateField", back_populates="values")


class AssetDependency(Base):
    __tablename__ = "asset_dependencies"

    id = Column(String, primary_key=True, default=new_uuid)
    asset_id = Column(String, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    sort_order = Column(Integer, default=0)

    asset = relationship("Asset", back_populates="dependencies")
