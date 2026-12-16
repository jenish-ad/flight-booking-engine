import uuid
from datetime import datetime

from sqlmodel import Session, func, select

from app.models.orders import Order
from app.models.users import UserInDB
from app.utils.security import hash_password, hash_reset_token, verify_password


def get_user_by_email(session: Session, email: str):
    return session.exec(select(UserInDB).where(UserInDB.email == email)).first()


def create_user(session: Session, email: str, password: str):
    hashed_password = hash_password(password)
    user = UserInDB(email=email, password=hashed_password)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def authenticate_user(session: Session, email: str, password: str):
    user = get_user_by_email(session, email)
    if not user:
        return False
    if not verify_password(password, user.password):
        return False
    return user


def set_reset_token(
    session: Session, user: UserInDB, token_hash: str, expires: datetime
) -> None:
    # A new request replaces any earlier link: only the latest one works.
    user.reset_token_hash = token_hash
    user.reset_token_expires = expires
    session.add(user)
    session.commit()


def get_user_by_reset_token(session: Session, token: str) -> UserInDB | None:
    return session.exec(
        select(UserInDB).where(UserInDB.reset_token_hash == hash_reset_token(token))
    ).first()


def update_password(session: Session, user: UserInDB, new_password: str) -> None:
    """Set a new password and invalidate any outstanding reset link."""
    user.password = hash_password(new_password)
    user.reset_token_hash = None
    user.reset_token_expires = None
    session.add(user)
    session.commit()


def list_users(
    session: Session, query: str | None, limit: int, offset: int
) -> tuple[list[UserInDB], int]:
    """One page of users sorted by email, optionally only emails containing query."""
    statement = select(UserInDB)
    if query:
        # autoescape: a "%" or "_" typed in the search box is matched literally.
        statement = statement.where(UserInDB.email.icontains(query, autoescape=True))
    total = session.exec(select(func.count()).select_from(statement.subquery())).one()
    users = session.exec(
        statement.order_by(UserInDB.email).offset(offset).limit(limit)
    ).all()
    return list(users), total


def count_orders(session: Session, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
    """Orders per user in one grouped query; users with none are left out."""
    rows = session.exec(
        select(Order.user_id, func.count())
        .where(Order.user_id.in_(user_ids))
        .group_by(Order.user_id)
    ).all()
    return dict(rows)


def count_users(session: Session) -> int:
    return session.exec(select(func.count()).select_from(UserInDB)).one()
