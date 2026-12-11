from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response, status
from fastapi.responses import JSONResponse

from questline import messages
from questline.api.cookies import REFRESH_COOKIE, clear_refresh_cookie, set_refresh_cookie
from questline.api.deps import CurrentUser, SessionDep
from questline.api.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
)
from questline.application import auth as auth_service
from questline.domain.errors import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRefreshToken,
    RefreshTokenReuse,
)

router = APIRouter(prefix="/auth", tags=["auth"])

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


def _rejected(detail: str) -> JSONResponse:
    """A 401 that also drops the cookie: an httpOnly cookie can only be cleared here."""
    response = JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED, content={"detail": detail})
    clear_refresh_cookie(response)
    return response


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, response: Response, session: SessionDep) -> TokenPair:
    try:
        user = await auth_service.register_user(
            session, email=payload.email, password=payload.password
        )
    except EmailAlreadyRegistered as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=messages.EMAIL_ALREADY_REGISTERED,
        ) from exc
    access, refresh = await auth_service.issue_tokens(session, user)
    set_refresh_cookie(response, refresh)
    return TokenPair(access_token=access)


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, response: Response, session: SessionDep) -> TokenPair:
    try:
        user = await auth_service.authenticate(
            session, email=payload.email, password=payload.password
        )
    except InvalidCredentials as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=messages.INVALID_CREDENTIALS,
        ) from exc
    access, refresh = await auth_service.issue_tokens(session, user)
    set_refresh_cookie(response, refresh)
    return TokenPair(access_token=access)


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    session: SessionDep,
    response: Response,
    refresh_token: RefreshCookie = None,
) -> TokenPair | JSONResponse:
    if refresh_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=messages.MISSING_REFRESH_TOKEN,
        )
    try:
        access, new_refresh = await auth_service.rotate_tokens(session, refresh_token)
    except RefreshTokenReuse:
        return _rejected(messages.REFRESH_REUSE_DETECTED)
    except InvalidRefreshToken:
        return _rejected(messages.INVALID_REFRESH_TOKEN)
    set_refresh_cookie(response, new_refresh)
    return TokenPair(access_token=access)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    session: SessionDep,
    response: Response,
    refresh_token: RefreshCookie = None,
) -> None:
    if refresh_token is not None:
        await auth_service.revoke_refresh_token(session, refresh_token)
    clear_refresh_cookie(response)


@router.get("/me", response_model=UserOut, tags=["users"])
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
