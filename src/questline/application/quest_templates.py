from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from questline.domain.errors import (
    QuestTemplateInvalidData,
    QuestTemplateLimitReached,
    QuestTemplateNotFound,
)
from questline.domain.models import QuestTemplate, User
from questline.infrastructure.db import transaction
from questline.infrastructure.settings import settings


async def create_template(
    session: AsyncSession,
    *,
    user_id: UUID,
    title: str,
    notes: str | None,
    xp_reward: int,
) -> QuestTemplate:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())

    held = await session.scalar(
        select(func.count()).select_from(QuestTemplate).where(QuestTemplate.user_id == user_id)
    )
    if held is not None and held >= settings.max_quest_templates:
        raise QuestTemplateLimitReached(user_id)

    template = QuestTemplate(user_id=user_id, title=title, notes=notes, xp_reward=xp_reward)
    async with transaction(session):
        session.add(template)
    return template


async def get_template(
    session: AsyncSession,
    *,
    quest_id: UUID,
    user_id: UUID,
) -> QuestTemplate:
    template = await session.scalar(
        select(QuestTemplate).where(
            QuestTemplate.id == quest_id,
            QuestTemplate.user_id == user_id,
        )
    )

    if template is None:
        raise QuestTemplateNotFound(quest_id)

    return template


async def list_templates(
    session: AsyncSession,
    *,
    limit: int,
    offset: int,
    user_id: UUID,
) -> tuple[list[QuestTemplate], int]:
    stmt = (
        select(
            QuestTemplate,
            func.count().over().label("total"),
        )
        .where(QuestTemplate.user_id == user_id)
        .order_by(QuestTemplate.created_at.desc(), QuestTemplate.id.desc())
        .offset(offset)
        .limit(limit)
    )

    rows = (await session.execute(stmt)).all()

    if not rows:
        return [], 0

    templates = [row[0] for row in rows]
    total = rows[0][1]

    return templates, total


async def patch_template(
    session: AsyncSession,
    *,
    title: str | None,
    notes: str | None,
    xp_reward: int | None,
    quest_id: UUID,
    user_id: UUID,
) -> QuestTemplate:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())

    template = await session.scalar(
        select(QuestTemplate).where(
            QuestTemplate.id == quest_id,
            QuestTemplate.user_id == user_id,
        )
    )

    if template is None:
        raise QuestTemplateNotFound(quest_id)

    if title is None and notes is None and xp_reward is None:
        raise QuestTemplateInvalidData(quest_id)

    if title is not None:
        template.title = title
    if notes is not None:
        template.notes = notes
    if xp_reward is not None:
        template.xp_reward = xp_reward

    await session.commit()
    await session.refresh(template)

    return template


async def delete_template(
    session: AsyncSession,
    *,
    quest_id: UUID,
    user_id: UUID,
) -> None:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update())

    template = await session.scalar(
        select(QuestTemplate).where(
            QuestTemplate.id == quest_id,
            QuestTemplate.user_id == user_id,
        )
    )

    if template is None:
        raise QuestTemplateNotFound(quest_id)

    await session.delete(template)
    await session.commit()
