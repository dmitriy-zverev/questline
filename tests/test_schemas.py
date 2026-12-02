import pytest
from pydantic import ValidationError

from questline.api.schemas import (
    LoginRequest,
    QuestTemplateCreate,
    QuestTemplateUpdate,
    RegisterRequest,
)


def test_email_is_stripped_and_folded_before_anything_else_sees_it() -> None:
    request = RegisterRequest(email="  Tester@Example.COM  ", password="correct horse")

    assert request.email == "tester@example.com"


def test_the_same_address_in_any_case_is_the_same_value() -> None:
    first = RegisterRequest(email="Tester@Example.com", password="correct horse")
    second = RegisterRequest(email="tester@example.COM", password="correct horse")

    assert first.email == second.email


def test_login_normalises_the_email_too() -> None:
    assert LoginRequest(email=" TESTER@example.com ", password="x").email == "tester@example.com"


def test_an_invalid_email_is_still_rejected() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(email="not-an-email", password="correct horse")


def test_quest_title_is_stripped_and_bounded() -> None:
    assert QuestTemplateCreate(title="  Read  ", xp_reward=20).title == "Read"

    with pytest.raises(ValidationError):
        QuestTemplateCreate(title="   ", xp_reward=20)
    with pytest.raises(ValidationError):
        QuestTemplateCreate(title="x" * 121, xp_reward=20)


def test_xp_reward_is_bounded_on_both_sides() -> None:
    with pytest.raises(ValidationError):
        QuestTemplateCreate(title="Read", xp_reward=0)
    with pytest.raises(ValidationError):
        QuestTemplateCreate(title="Read", xp_reward=201)


def test_update_model_accepts_a_partial_payload() -> None:
    update = QuestTemplateUpdate()

    assert update.title is None
    assert update.notes is None
    assert update.xp_reward is None
