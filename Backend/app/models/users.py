import uuid
from datetime import datetime

from pydantic import EmailStr
from sqlmodel import Field, SQLModel


class UserInDB(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: EmailStr = Field(index=True, unique=True)
    password: str
    # sha256 of the emailed reset token: the token itself is never stored, and
    # the hash can be looked up directly (it's random, so no salt is needed).
    reset_token_hash: str | None = Field(default=None, index=True, unique=True)
    reset_token_expires: datetime | None = None
    # A deactivated user can't sign in, and their existing token stops working.
    is_active: bool = True
    # Passes every permission check without belonging to any group.
    is_superuser: bool = False
