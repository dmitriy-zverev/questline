from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from questline.domain.errors import QuestTemplateLimitReached
from questline.domain.models import QuestTemplate, User
from questline.infrastructure.db import transaction
from questline.infrastructure.settings import settings


async def create(
    session: AsyncSession,
    *,
    user_id: UUID,
    title: str,
    notes: str | None,
    xp_reward: int,
) -> QuestTemplate:
    # Lock the account row so two concurrent creates cannot both see 49 templates
    # and both insert. The count below is then exact, not best-effort.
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
