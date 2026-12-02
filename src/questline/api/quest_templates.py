from fastapi import APIRouter, Response, status

from questline.api.schemas import QuestTemplateCreate, QuestTemplateOut
from questline.api.deps import CurrentUser

router = APIRouter(prefix="/quest-templates", tags=["quest-templates"])

@router.post("/", response_model=QuestTemplateOut, status_code=status.HTTP_201_CREATED)
async def create(payload: QuestTemplateCreate, response: Response, user: CurrentUser) -> QuestTemplateOut:
    