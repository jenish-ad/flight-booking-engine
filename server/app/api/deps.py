from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from jwt.exceptions import InvalidTokenError
from pydantic import ValidationError
from sqlmodel import Session

from app.core.config import Settings, get_settings
from app.core.db import get_session
from app.core.roles import ADMIN_PERMISSION
from app.crud.permissions import user_has_permissions
from app.crud.users import get_user_by_email
from app.models.users import UserInDB
from app.schemas.auth import TokenPayload
from app.services.cache import RedisCache
from app.services.duffel import DuffelService
from app.services.esewa import EsewaService
from app.services.khalti import KhaltiService
from app.utils.log_manager import get_app_logger
from app.utils.security import oauth2_scheme

logger = get_app_logger(__name__)

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


def get_current_user(
    session: SessionDep, settings: SettingsDep, token: TokenDep
) -> UserInDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )

        token_data = TokenPayload(**payload)
    except (InvalidTokenError, ValidationError):
        raise credentials_exception from None

    user = get_user_by_email(session, token_data.sub)
    # A deactivated account's token stops working at once, not when it expires.
    if user is None or not user.is_active:
        raise credentials_exception
    return user


CurrentUser = Annotated[UserInDB, Depends(get_current_user)]


def require_permissions(*codenames: str):
    """Dependency that lets the request through only if the user holds every codename.

    Use it as a parameter type to get the user back:
        admin: Annotated[UserInDB, Depends(require_permissions(Perm.VIEW_USERS))]
    """

    def check(user: CurrentUser, session: SessionDep) -> UserInDB:
        if not user_has_permissions(session, user, codenames):
            logger.warning("user_id=%s lacks %s", user.id, ", ".join(codenames))
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to do this.",
            )
        return user

    return check


# Anyone who can open the admin dashboard. Routes that need more ask for it too.
AdminUser = Annotated[UserInDB, Depends(require_permissions(ADMIN_PERMISSION))]


def get_duffel_service(request: Request, settings: SettingsDep) -> DuffelService:
    return DuffelService(settings, request.app.state.http_client)


DuffelServiceDep = Annotated[DuffelService, Depends(get_duffel_service)]


def get_esewa_service(request: Request, settings: SettingsDep) -> EsewaService:
    return EsewaService(settings, request.app.state.http_client)


EsewaServiceDep = Annotated[EsewaService, Depends(get_esewa_service)]


def get_khalti_service(request: Request, settings: SettingsDep) -> KhaltiService:
    return KhaltiService(settings, request.app.state.http_client)


KhaltiServiceDep = Annotated[KhaltiService, Depends(get_khalti_service)]


def get_cache(request: Request) -> RedisCache:
    return request.app.state.cache


CacheDep = Annotated[RedisCache, Depends(get_cache)]
