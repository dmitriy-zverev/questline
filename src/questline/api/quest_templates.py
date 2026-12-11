from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from questline import messages
from questline.api.deps import CurrentUser, SessionDep
from questline.api.schemas import (
    PageLimit,
    PageOffset,
    QuestTemplateCreate,
    QuestTemplateList,
    QuestTemplateOut,
    QuestTemplateUpdate,
)
from questline.application import quest_templates as quest_templates_service
from questline.domain.errors import (
    QuestTemplateInvalidData,
    QuestTemplateLimitReached,
    QuestTemplateNotFound,
)

router = APIRouter(prefix="/quest-templates", tags=["quest-templates"])


@router.post("", response_model=QuestTemplateOut, status_code=status.HTTP_201_CREATED)
async def create(
    payload: QuestTemplateCreate,
    user: CurrentUser,
    session: SessionDep,
) -> QuestTemplateOut:
    try:
        template = await quest_templates_service.create_template(
            session,
            user_id=user.id,
            title=payload.title,
            notes=payload.notes,
            xp_reward=payload.xp_reward,
        )
    except QuestTemplateLimitReached as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=messages.TEMPLATE_LIMIT_REACHED,
        ) from exc
    return QuestTemplateOut.model_validate(template)


@router.get("/{id}", response_model=QuestTemplateOut, status_code=status.HTTP_200_OK)
async def get(
    id: UUID,
    user: CurrentUser,
    session: SessionDep,
) -> QuestTemplateOut:
    try:
        template = await quest_templates_service.get_template(
            session,
            quest_id=id,
            user_id=user.id,
        )
    except QuestTemplateNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=messages.TEMPLATE_NOT_FOUND,
        ) from exc
    return QuestTemplateOut.model_validate(template)


@router.get("", response_model=QuestTemplateList, status_code=status.HTTP_200_OK)
async def list(
    user: CurrentUser,
    session: SessionDep,
    limit: PageLimit = 20,
    offset: PageOffset = 0,
) -> QuestTemplateList:
    templates, total = await quest_templates_service.list_templates(
        session,
        limit=limit,
        offset=offset,
        user_id=user.id,
    )

    result = [QuestTemplateOut.model_validate(t) for t in templates]

    return QuestTemplateList(items=result, total=total)


@router.patch("/{id}", response_model=QuestTemplateOut, status_code=status.HTTP_200_OK)
async def patch(
    id: UUID,
    payload: QuestTemplateUpdate,
    user: CurrentUser,
    session: SessionDep,
) -> QuestTemplateOut:
    try:
        template = await quest_templates_service.patch_template(
            session,
            user_id=user.id,
            quest_id=id,
            title=payload.title,
            notes=payload.notes,
            xp_reward=payload.xp_reward,
        )
    except QuestTemplateInvalidData as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=messages.QUEST_TEMPLATES_INVALID_DATA,
        ) from exc
    except QuestTemplateNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=messages.TEMPLATE_NOT_FOUND,
        ) from exc

    return QuestTemplateOut.model_validate(template)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    id: UUID,
    user: CurrentUser,
    session: SessionDep,
) -> None:
    try:
        await quest_templates_service.delete_template(
            session,
            quest_id=id,
            user_id=user.id,
        )
    except QuestTemplateNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=messages.TEMPLATE_NOT_FOUND,
        ) from exc
