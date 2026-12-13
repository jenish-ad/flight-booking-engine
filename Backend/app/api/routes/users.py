from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, SessionDep, SettingsDep
from app.crud.users import (
    authenticate_user,
    create_user,
    get_user_by_email,
    get_user_by_reset_token,
    set_reset_token,
    update_password,
)
from app.schemas.auth import Token
from app.schemas.users import (
    ForgotPasswordRequest,
    Message,
    ResetPasswordRequest,
    ResetTokenStatus,
    UserCreate,
    UserRead,
)
from app.services.email import send_email_async, send_password_reset_email
from app.utils.log_manager import get_app_logger
from app.utils.security import create_access_token, create_reset_token, is_expired

router = APIRouter(tags=["auth"])
logger = get_app_logger(__name__)


@router.post("/register/", response_model=UserRead)
def register(
    background_task: BackgroundTasks,
    user_in: UserCreate,
    session: SessionDep,
):
    # It verifies that user is not already registered
    user = get_user_by_email(session, user_in.email)
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email Already registered!!"
        )

    # It saves user in the database
    user = create_user(session, email=user_in.email, password=user_in.password)
    logger.info("Registered user_id=%s", user.id)

    # For sending email

    subject = "Welcome to flight booking engine"
    recipient = [user_in.email]
    body_text = f"Hello {user_in.email},\n\n Thankyou for registering."
    background_task.add_task(send_email_async, subject, recipient, body_text)

    return user


@router.post("/token")
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    settings: SettingsDep,
) -> Token:
    user = authenticate_user(session, form_data.username, form_data.password)

    if not user:
        logger.warning("Failed login attempt")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    access_token = create_access_token(data={"sub": user.email}, settings=settings)
    return Token(access_token=access_token)


@router.get("/users/me", response_model=UserRead)
def read_current_user(current_user: CurrentUser):
    return current_user


FORGOT_PASSWORD_MESSAGE = (
    "If an account exists for that email, we've sent a link to reset the password."
)
INVALID_RESET_LINK = "This reset link is invalid or has expired. Request a new one."


@router.post("/forgot-password", response_model=Message)
def forgot_password(
    request: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    session: SessionDep,
    settings: SettingsDep,
) -> Message:
    """Email a one-hour, single-use password reset link.

    Always returns the same message, whether or not the email is registered,
    so this endpoint can't be used to find out who has an account.
    """
    user = get_user_by_email(session, str(request.email).lower())
    if user is None:
        logger.info("Password reset requested for an unknown email")
        return Message(message=FORGOT_PASSWORD_MESSAGE)

    token, token_hash, expires = create_reset_token()
    set_reset_token(session, user, token_hash, expires)
    link = f"{str(settings.frontend_url).rstrip('/')}/reset-password?token={token}"
    background_tasks.add_task(send_password_reset_email, user.email, link)
    logger.info("Password reset link sent to user_id=%s", user.id)
    return Message(message=FORGOT_PASSWORD_MESSAGE)


@router.get("/verify-reset-token/{token}", response_model=ResetTokenStatus)
def verify_reset_token(token: str, session: SessionDep) -> ResetTokenStatus:
    """Check a reset link before showing the new-password form. Doesn't use it up."""
    user = get_user_by_reset_token(session, token)
    if user is None or is_expired(user.reset_token_expires):
        return ResetTokenStatus(valid=False, message=INVALID_RESET_LINK)
    return ResetTokenStatus(valid=True, message="Reset link is valid.")


@router.post("/reset-password", response_model=Message)
def reset_password(request: ResetPasswordRequest, session: SessionDep) -> Message:
    """Set a new password using the emailed token. The token stops working afterwards."""
    user = get_user_by_reset_token(session, request.token)
    if user is None or is_expired(user.reset_token_expires):
        logger.warning("Password reset with an invalid or expired token")
        raise HTTPException(status_code=400, detail=INVALID_RESET_LINK)

    update_password(session, user, request.new_password)
    logger.info("Password reset for user_id=%s", user.id)
    return Message(message="Your password has been reset. You can now sign in.")
