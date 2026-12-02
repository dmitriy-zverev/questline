from fastapi import APIRouter, HTTPException, status

from questline import messages
from questline.api.deps import CurrentUser, SessionDep
from questline.api.schemas import QuestTemplateCreate, QuestTemplateOut
from questline.application import quest_templates as quest_templates_service
from questline.domain.errors import QuestTemplateLimitReached

router = APIRouter(prefix="/quest-templates", tags=["quest-templates"])


@router.post("", response_model=QuestTemplateOut, status_code=status.HTTP_201_CREATED)
async def create(
    payload: QuestTemplateCreate,
    user: CurrentUser,
    session: SessionDep,
) -> QuestTemplateOut:
    try:
        template = await quest_templates_service.create(
            session,
            user_id=user.id,
            title=payload.title,
            notes=payload.notes,
            xp_reward=payload.xp_reward,
        )
    except QuestTemplateLimitReached as exc:
        # Valid input, invalid state: 409, not 422.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=messages.TEMPLATE_LIMIT_REACHED,
        ) from exc
    return QuestTemplateOut.model_validate(template)
