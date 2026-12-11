class DomainError(Exception):
    """Base class for errors the application layer raises deliberately."""


class EmailAlreadyRegistered(DomainError):
    pass


class InvalidCredentials(DomainError):
    pass


class InvalidRefreshToken(DomainError):
    """The token is unknown, expired, or already rotated."""


class RefreshTokenReuse(InvalidRefreshToken):
    """A revoked token was presented: the whole family has been revoked."""


class QuestTemplateLimitReached(DomainError):
    """The account already holds as many templates as it is allowed to."""


class QuestTemplateNotFound(DomainError):
    """No such template for this account."""


class QuestTemplateInvalidData(DomainError):
    """Invalid body payload. Check the data."""
