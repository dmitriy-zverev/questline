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
