"""Read and grant roles. Functions that change data don't commit: the caller does,
so creating a user and making them an admin is saved together or not at all."""

import uuid
from collections.abc import Iterable

from sqlmodel import Session, select

from app.models.permissions import (
    Group,
    GroupPermission,
    Permission,
    UserGroup,
    UserPermission,
)
from app.models.users import UserInDB


def get_user_permissions(session: Session, user_id: uuid.UUID) -> set[str]:
    """Codenames the user holds through their groups or directly."""
    via_groups = (
        select(Permission.codename)
        .join(GroupPermission, GroupPermission.permission_id == Permission.id)
        .join(UserGroup, UserGroup.group_id == GroupPermission.group_id)
        .where(UserGroup.user_id == user_id)
    )
    direct = (
        select(Permission.codename)
        .join(UserPermission, UserPermission.permission_id == Permission.id)
        .where(UserPermission.user_id == user_id)
    )
    return set(session.exec(via_groups).all()) | set(session.exec(direct).all())


def user_has_permissions(
    session: Session, user: UserInDB, codenames: Iterable[str]
) -> bool:
    """True if the user holds every codename. Superusers hold them all."""
    if not user.is_active:
        return False
    if user.is_superuser:
        return True
    return set(codenames) <= get_user_permissions(session, user.id)


def users_with_permission(
    session: Session, codename: str, user_ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    """Which of user_ids hold codename: one query per source, not one per user."""
    via_groups = (
        select(UserGroup.user_id)
        .join(GroupPermission, GroupPermission.group_id == UserGroup.group_id)
        .join(Permission, Permission.id == GroupPermission.permission_id)
        .where(Permission.codename == codename, UserGroup.user_id.in_(user_ids))
    )
    direct = (
        select(UserPermission.user_id)
        .join(Permission, Permission.id == UserPermission.permission_id)
        .where(Permission.codename == codename, UserPermission.user_id.in_(user_ids))
    )
    superusers = select(UserInDB.id).where(
        UserInDB.is_superuser, UserInDB.id.in_(user_ids)
    )
    found: set[uuid.UUID] = set()
    for query in (via_groups, direct, superusers):
        found |= set(session.exec(query).all())
    return found


def get_group_by_name(session: Session, name: str) -> Group | None:
    return session.exec(select(Group).where(Group.name == name)).first()


def ensure_group(
    session: Session, name: str, description: str, permissions: dict[str, str]
) -> Group:
    """Create the group and its permissions if missing, and link any that aren't.

    Safe to run again: it only adds what's missing, so it also brings an
    existing group up to date when a permission is added to the code.
    """
    group = get_group_by_name(session, name)
    if group is None:
        group = Group(name=name, description=description)
        session.add(group)

    for codename, text in permissions.items():
        permission = session.exec(
            select(Permission).where(Permission.codename == codename)
        ).first()
        if permission is None:
            permission = Permission(codename=codename, description=text)
            session.add(permission)
        if session.get(GroupPermission, (group.id, permission.id)) is None:
            session.add(GroupPermission(group_id=group.id, permission_id=permission.id))
    return group


def add_user_to_group(session: Session, user: UserInDB, group: Group) -> bool:
    """Returns False if the user was already in the group."""
    if session.get(UserGroup, (user.id, group.id)) is not None:
        return False
    session.add(UserGroup(user_id=user.id, group_id=group.id))
    return True


def remove_user_from_group(session: Session, user: UserInDB, group: Group) -> bool:
    """Returns False if the user wasn't in the group."""
    link = session.get(UserGroup, (user.id, group.id))
    if link is None:
        return False
    session.delete(link)
    return True
