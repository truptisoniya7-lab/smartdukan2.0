import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import bcrypt
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

# Matches Node.js argon2 defaults used in the original backend/seed
_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
)


def _resolve_key_path(raw_path: str) -> Path:
    backend_dir = Path(__file__).resolve().parents[2]
    repo_root = backend_dir.parent
    candidates = [
        Path(raw_path),
        Path.cwd() / raw_path,
        backend_dir / raw_path,
        repo_root / raw_path,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    checked = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(f"RSA key file not found at {raw_path}. Checked: {checked}")


@lru_cache
def get_private_key() -> str:
    return _resolve_key_path(settings.JWT_PRIVATE_KEY_PATH).read_text(encoding="utf-8")


@lru_cache
def get_public_key() -> str:
    return _resolve_key_path(settings.JWT_PUBLIC_KEY_PATH).read_text(encoding="utf-8")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def hash_otp(otp: str) -> str:
    return bcrypt.hashpw(otp.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def verify_otp_hash(otp: str, otp_hash: str) -> bool:
    try:
        return bcrypt.checkpw(otp.encode("utf-8"), otp_hash.encode("utf-8"))
    except ValueError:
        return False


def generate_opaque_token() -> str:
    return secrets.token_hex(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_access_token(*, user_id: str, role: str, name: str) -> str:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(seconds=settings.access_expiry_seconds)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "name": name,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, get_private_key(), algorithm="RS256")


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, get_public_key(), algorithms=["RS256"])


def utc_now_naive() -> datetime:
    """UTC datetime without tzinfo to match Prisma's PostgreSQL TIMESTAMP(3) columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
