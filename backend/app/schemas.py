import re
from typing import Optional

from pydantic import BaseModel, Field, field_validator

USERNAME_PATTERN = r"^[A-Za-z0-9_.-]+$"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=8, max_length=72)
    email: Optional[str] = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = value.strip().lower()
        if not normalized:
            return None
        if len(normalized) > 100 or not EMAIL_PATTERN.match(normalized):
            raise ValueError("Format email tidak valid")
        return normalized

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password maksimal 72 byte")
        return value


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=72)


class GoogleIn(BaseModel):
    id_token: str = Field(min_length=1, max_length=8192)


class RunCreate(BaseModel):
    level_code: str = Field(min_length=1, max_length=50)


class RunFinish(BaseModel):
    time_ms: int = Field(ge=0, le=86_400_000)
    coins: int = Field(ge=0, le=100_000)
    # Dipertahankan agar kompatibel dengan klien lama; server menghitung ulang skor.
    score: int = Field(default=0, ge=0, le=10_000_000)
