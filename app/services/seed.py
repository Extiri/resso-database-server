"""
Seed default templates on first launch, matching SeedService.swift.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.data.models import AssetTemplate, TemplateField


DEFAULT_TEMPLATES = [
    {
        "name": "App",
        "icon_name": "apps.iphone",
        "fields": [
            {"name": "Bundle ID", "type": "singleLineText", "is_required": True},
            {"name": "Platform", "type": "textMenu", "is_required": True, "options_string": "iOS,macOS,iPadOS,Android,Web"},
            {"name": "Version", "type": "singleLineText"},
            {"name": "Description", "type": "longText"},
            {"name": "SKU", "type": "singleLineText"},
            {"name": "Price", "type": "singleLineText"},
            {"name": "Seller", "type": "singleLineText"},
            {"name": "App Store Link", "type": "url"},
            {"name": "Minimum OS", "type": "singleLineText"},
            {"name": "Genres", "type": "singleLineText"},
            {"name": "Last Updated", "type": "date"},
            {"name": "Repository Link", "type": "url"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Account",
        "icon_name": "person.crop.circle",
        "fields": [
            {"name": "Username", "type": "singleLineText", "is_required": True},
            {"name": "Email", "type": "singleLineText", "is_required": True},
            {"name": "Service Name", "type": "singleLineText", "is_required": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Server",
        "icon_name": "server.rack",
        "fields": [
            {"name": "Admin Portal", "type": "url"},
            {"name": "IP Address", "type": "singleLineText", "is_required": True},
            {"name": "Connection", "type": "connection"},
            {"name": "Renewal Date", "type": "expirationDate"},
            {"name": "Monthly Cost", "type": "currency"},
            {"name": "Server Type", "type": "singleLineText"},
            {"name": "vCPUs", "type": "singleLineText"},
            {"name": "Memory", "type": "singleLineText"},
            {"name": "Disk", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Region", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Domain",
        "icon_name": "globe",
        "fields": [
            {"name": "Website Link", "type": "url"},
            {"name": "Registrar", "type": "singleLineText", "is_required": True},
            {"name": "Expiration Date", "type": "expirationDate", "is_required": True},
            {"name": "Auto-renew", "type": "boolean"},
            {"name": "Plan", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Product",
        "icon_name": "shippingbox",
        "fields": [
            {"name": "SKU", "type": "singleLineText"},
            {"name": "Price", "type": "currency"},
            {"name": "Launch Date", "type": "date"},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Third-party SaaS",
        "icon_name": "cloud",
        "fields": [
            {"name": "Service Link", "type": "url"},
            {"name": "Service Name", "type": "singleLineText", "is_required": True},
            {"name": "Subscription Tier", "type": "singleLineText"},
            {"name": "Renewal Date", "type": "expirationDate"},
            {"name": "Monthly Cost", "type": "currency"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Region", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Database",
        "icon_name": "cylinder",
        "fields": [
            {"name": "Connection", "type": "connection"},
            {"name": "Type", "type": "singleLineText"},
            {"name": "Engine", "type": "singleLineText"},
            {"name": "Version", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Region", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Service",
        "icon_name": "cpu",
        "fields": [
            {"name": "Service Link", "type": "url"},
            {"name": "Type", "type": "singleLineText"},
            {"name": "Record Type", "type": "singleLineText"},
            {"name": "Content/Target", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Region", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Deployment",
        "icon_name": "cloud.fill",
        "fields": [
            {"name": "Website Link", "type": "url"},
            {"name": "Environment", "type": "singleLineText"},
            {"name": "Source", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
    {
        "name": "Repository",
        "icon_name": "folder.fill",
        "fields": [
            {"name": "Repository Link", "type": "url"},
            {"name": "Branch", "type": "singleLineText"},
            {"name": "Status", "type": "singleLineText", "is_locked": True},
            {"name": "Linked To", "type": "reference", "is_locked": True},
            {"name": "Tags", "type": "tags", "is_locked": True},
            {"name": "Needs Attention By", "type": "date", "is_locked": True},
        ],
    },
]


async def seed_templates(session: AsyncSession):
    from sqlalchemy import func
    result = await session.execute(select(func.count(AssetTemplate.id)))
    count = result.scalar()
    if count is not None and count > 0:
        return

    for tpl_data in DEFAULT_TEMPLATES:
        tmpl = AssetTemplate(
            name=tpl_data["name"],
            icon_name=tpl_data.get("icon_name"),
            is_default=True,
        )
        session.add(tmpl)
        await session.flush()

        for fd in tpl_data.get("fields", []):
            field = TemplateField(
                template_id=tmpl.id,
                name=fd["name"],
                type_raw_value=fd["type"],
                is_required=fd.get("is_required", False),
                is_locked=fd.get("is_locked", False),
                options_string=fd.get("options_string"),
            )
            session.add(field)

    await session.commit()
