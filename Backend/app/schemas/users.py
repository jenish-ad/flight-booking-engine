import uuid

from pydantic import BaseModel, EmailStr, Field, model_validator

MIN_PASSWORD_LENGTH = 8


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr


class CurrentUserRead(UserRead):
    is_admin: bool = Field(description="Can open the admin dashboard")


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class NewPassword(BaseModel):
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=72)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class ResetPasswordRequest(NewPassword):
    token: str = Field(min_length=1, max_length=200)


class ChangePasswordRequest(NewPassword):
    old_password: str = Field(min_length=1, max_length=72)


class ResetTokenStatus(BaseModel):
    valid: bool
    message: str


class Message(BaseModel):
    message: str
