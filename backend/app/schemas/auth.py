from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.schemas.base import CamelModel

PHONE_REGEX = r"^\+91[6-9]\d{9}$"


class RegisterRequest(CamelModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(pattern=PHONE_REGEX)
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: Literal["CUSTOMER", "SHOPKEEPER", "RIDER"] = "CUSTOMER"

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not any(ch.isupper() for ch in v):
            raise ValueError("Must contain an uppercase letter")
        if not any(ch.isdigit() for ch in v):
            raise ValueError("Must contain a number")
        return v


class RegisterResponse(CamelModel):
    user_id: str
    message: str


class LoginRequest(CamelModel):
    identifier: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenResponse(CamelModel):
    access_token: str
    expires_in: int


class RequestOtpRequest(CamelModel):
    phone: str = Field(pattern=PHONE_REGEX)
    purpose: Literal["LOGIN", "REGISTER", "DELIVERY_VERIFY"]


class RequestOtpResponse(CamelModel):
    message: str
    expires_in: int


class VerifyOtpRequest(CamelModel):
    phone: str = Field(pattern=PHONE_REGEX)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    purpose: Literal["LOGIN", "REGISTER", "DELIVERY_VERIFY"]
