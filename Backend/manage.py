"""Account admin from the terminal. Run from Backend/:

    uv run python manage.py --help
    uv run python manage.py create-superuser
    uv run python manage.py create-admin
    uv run python manage.py grant-admin someone@example.com

In Docker: docker compose exec fastapi-app python manage.py create-admin
"""

from typing import Annotated

import typer
from pydantic import ValidationError
from sqlmodel import Session, create_engine

from app.core.config import get_settings
from app.core.roles import (
    ADMIN_GROUP,
    ADMIN_GROUP_DESCRIPTION,
    ADMIN_PERMISSIONS,
    PERMISSION_DESCRIPTIONS,
)
from app.crud.permissions import (
    add_user_to_group,
    ensure_group,
    get_group_by_name,
    remove_user_from_group,
)
from app.crud.users import get_user_by_email
from app.models.users import UserInDB
from app.schemas.users import MIN_PASSWORD_LENGTH, UserCreate
from app.utils.security import hash_password

app = typer.Typer(help="Manage Voyage accounts and roles.", no_args_is_help=True)

# bcrypt ignores everything past 72 bytes, so the API refuses longer passwords too.
MAX_PASSWORD_LENGTH = 72

Email = Annotated[str, typer.Option(prompt=True, help="Email to sign in with")]
Password = Annotated[
    str,
    typer.Option(
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Leave out to be asked for it, so it stays out of your shell history",
    ),
]


def open_session() -> Session:
    # Its own engine without echo=True, so the output isn't buried in SQL logs.
    return Session(create_engine(get_settings().database_url))


def fail(message: str) -> typer.Exit:
    typer.secho(f"Error: {message}", fg=typer.colors.RED, err=True)
    return typer.Exit(code=1)


def new_user(session: Session, email: str, password: str) -> UserInDB:
    """Validate like POST /register, then add the user without committing."""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise fail(
            f"Password must be {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters."
        )
    try:
        email = UserCreate(email=email, password=password).email
    except ValidationError:
        raise fail(f"{email!r} isn't a valid email address.") from None
    if get_user_by_email(session, email):
        raise fail(f"A user with email {email} already exists.")
    user = UserInDB(email=email, password=hash_password(password))
    session.add(user)
    return user


def ensure_admin_group(session: Session):
    permissions = {code: PERMISSION_DESCRIPTIONS[code] for code in ADMIN_PERMISSIONS}
    return ensure_group(session, ADMIN_GROUP, ADMIN_GROUP_DESCRIPTION, permissions)


@app.command()
def create_superuser(email: Email, password: Password):
    """Create a user who passes every permission check, with no group needed."""
    with open_session() as session:
        user = new_user(session, email, password)
        user.is_superuser = True
        session.commit()
        typer.echo(f"Superuser created: {user.email}")


@app.command()
def create_admin(email: Email, password: Password):
    """Create a user in the Admins group, creating the group if needed."""
    with open_session() as session:
        user = new_user(session, email, password)
        add_user_to_group(session, user, ensure_admin_group(session))
        # One commit: the user and their role are saved together or not at all.
        session.commit()
        typer.echo(f"Admin created: {user.email} (in the {ADMIN_GROUP} group)")


@app.command()
def grant_admin(email: str):
    """Add an existing user, e.g. one who registered on the site, to Admins."""
    with open_session() as session:
        user = get_user_by_email(session, email)
        if user is None:
            raise fail(f"No user with email {email}.")
        added = add_user_to_group(session, user, ensure_admin_group(session))
        session.commit()
        if added:
            typer.echo(f"{email} is now in the {ADMIN_GROUP} group.")
        else:
            typer.echo(f"{email} was already in the {ADMIN_GROUP} group.")


@app.command()
def revoke_admin(email: str):
    """Take an existing user out of Admins. Superusers keep full access."""
    with open_session() as session:
        user = get_user_by_email(session, email)
        if user is None:
            raise fail(f"No user with email {email}.")
        group = get_group_by_name(session, ADMIN_GROUP)
        if group is None or not remove_user_from_group(session, user, group):
            raise fail(f"{email} isn't in the {ADMIN_GROUP} group.")
        session.commit()
        typer.echo(f"{email} is no longer in the {ADMIN_GROUP} group.")
        if user.is_superuser:
            typer.echo("They're still a superuser, so they keep full access.")


if __name__ == "__main__":
    app()
