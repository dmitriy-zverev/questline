"""Request and response bodies.

Field constraints are declared once as `Annotated` aliases at the top of this module and reused by
every model that shares the rule. A constraint written inline in a class is a copy: it drifts the
moment the second model needs the same field.

Aliases describe the value, not the endpoint: `QuestTitle` is "a quest title", whatever it is used
for. Endpoint-specific models only say which aliases they take and whether a field is optional.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
)

# --- field aliases ------------------------------------------------------------


def _strip(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


def _fold_case(value: str) -> str:
    return value.lower()


# Normalisation happens here, once: whitespace is transport, case is identity.
# Anything downstream — services, queries, the database — sees the canonical form.
Email = Annotated[
    EmailStr,
    BeforeValidator(_strip),
    AfterValidator(_fold_case),
    Field(max_length=254),
]

NewPassword = Annotated[str, StringConstraints(min_length=8, max_length=128)]
# Login only checks presence: the minimum length belongs to registration, and telling
# a caller "too short" on sign-in leaks that the password exists.
LoginPassword = Annotated[str, StringConstraints(min_length=1, max_length=128)]

# strip_whitespace runs before the length check, so "   " is rejected, not trimmed to "".
QuestTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
QuestNotes = Annotated[str, StringConstraints(max_length=2000)]
XpReward = Annotated[int, Field(ge=1, le=200)]

PageLimit = Annotated[int, Field(ge=1, le=100)]
PageOffset = Annotated[int, Field(ge=0)]


# --- auth ---------------------------------------------------------------------


class RegisterRequest(BaseModel):
    email: Email
    password: NewPassword


class LoginRequest(BaseModel):
    email: Email
    password: LoginPassword


class TokenPair(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- users --------------------------------------------------------------------


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: Email
    timezone: str
    daily_target_xp: int
    created_at: datetime


# --- quest templates ----------------------------------------------------------


class QuestTemplateCreate(BaseModel):
    title: QuestTitle
    notes: QuestNotes | None = None
    xp_reward: XpReward


class QuestTemplateUpdate(BaseModel):
    title: QuestTitle | None = None
    notes: QuestNotes | None = None
    xp_reward: XpReward | None = None


class QuestTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    notes: str | None
    xp_reward: int
    created_at: datetime
    updated_at: datetime


class QuestTemplateList(BaseModel):
    items: list[QuestTemplateOut]
    total: int
