"""Every message the API sends to a person.

Rule: no literal text in routers, services or middleware. A message that an operator may want to
change per environment stays overridable through `Settings`, whose defaults point back here; every
other message is a constant in this module.

Keeping this in one place is not about i18n yet — it is about being able to read the whole product
surface in one file, and about grepping for a message instead of for the code that produces it.
"""

# --- application metadata ----------------------------------------------------

APP_TITLE = "questline"
APP_DESCRIPTION = "Life-RPG backend: quests, append-only XP ledger, weekly boss."


# --- authentication ----------------------------------------------------------

EMAIL_ALREADY_REGISTERED = "Email already registered"
INVALID_CREDENTIALS = "Invalid email or password"
MISSING_REFRESH_TOKEN = "Missing refresh token"
INVALID_REFRESH_TOKEN = "Invalid refresh token"
REFRESH_REUSE_DETECTED = "Refresh token reuse detected; session revoked"


# --- authorization -----------------------------------------------------------

NOT_AUTHENTICATED = "Not authenticated"
INVALID_OR_EXPIRED_TOKEN = "Invalid or expired token"
USER_NO_LONGER_EXISTS = "User no longer exists"


# --- quest templates ---------------------------------------------------------

TEMPLATE_LIMIT_REACHED = "Template limit reached"
TEMPLATE_NOT_FOUND = "Quest template not found"


# --- operations --------------------------------------------------------------

DATABASE_UNAVAILABLE = "database unavailable"

# --- quest templates ---------------------------------------------------------

QUEST_TEMPLATES_INVALID_DATA = "Invalid data. Check your payload"
