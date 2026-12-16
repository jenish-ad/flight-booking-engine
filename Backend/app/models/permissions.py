"""Roles: a user gets permissions directly or through groups such as "Admins".

A group is a named role. Permissions are identified by a codename like
"users.view_user"; routes ask for codenames, never for group names, so a new
role is just a new group with a different set of permissions.
"""

import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Permission(SQLModel, table=True):
    __tablename__ = "permissions"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    codename: str = Field(unique=True, index=True)
    description: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Group(SQLModel, table=True):
    __tablename__ = "groups"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(unique=True, index=True)
    description: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# Link tables. The two ids together are the primary key, so the database itself
# refuses a duplicate link, and deleting a user, group or permission removes its links.


class GroupPermission(SQLModel, table=True):
    __tablename__ = "group_permissions"

    group_id: uuid.UUID = Field(
        foreign_key="groups.id", primary_key=True, ondelete="CASCADE"
    )
    permission_id: uuid.UUID = Field(
        foreign_key="permissions.id", primary_key=True, ondelete="CASCADE"
    )


class UserGroup(SQLModel, table=True):
    __tablename__ = "user_groups"

    user_id: uuid.UUID = Field(
        foreign_key="userindb.id", primary_key=True, ondelete="CASCADE"
    )
    group_id: uuid.UUID = Field(
        foreign_key="groups.id", primary_key=True, ondelete="CASCADE"
    )
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class UserPermission(SQLModel, table=True):
    """A permission given to one user directly, outside any group."""

    __tablename__ = "user_permissions"

    user_id: uuid.UUID = Field(
        foreign_key="userindb.id", primary_key=True, ondelete="CASCADE"
    )
    permission_id: uuid.UUID = Field(
        foreign_key="permissions.id", primary_key=True, ondelete="CASCADE"
    )
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
