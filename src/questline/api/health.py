from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from questline import strings
from questline.api.deps import SessionDep

router = APIRouter(tags=["ops"])


@router.get("/health")
async def health(session: SessionDep) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - any DB failure means unhealthy
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=strings.DATABASE_UNAVAILABLE,
        ) from exc
    return {"status": "ok"}
