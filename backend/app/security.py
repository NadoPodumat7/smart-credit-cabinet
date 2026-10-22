"""Аутентификация и авторизация.

JWT (HS256) выдаёт сам API: POST /auth/login. Keycloak/OIDC — roadmap: заменится только
проверка токена в current_user(), эндпоинты зависят лишь от CurrentUser и require_role().

Проверка «чужая заявка» (BOLA) — не здесь, а в сервисах: клиент видит только заявки
своей организации (org_inn), чужая для него не существует → 404.
"""

import hashlib
import hmac
import secrets
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.errors import ApiError
from app.models import ActorType, User, UserRole
from app.state_machine import Actor

ALGORITHM = "HS256"
_bearer = HTTPBearer(auto_error=False)

# scrypt из стандартной библиотеки: без новых зависимостей, устойчив к перебору.
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        _, n, r, p, salt, digest = stored.split("$")
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
    except ValueError:
        return False
    return hmac.compare_digest(actual.hex(), digest)


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    login: str
    full_name: str
    role: UserRole
    org_inn: str | None

    @property
    def actor(self) -> Actor:
        return Actor(ActorType(self.role), self.id, self.full_name)


def create_token(user: User) -> str:
    now = int(time.time())
    claims = {
        "sub": str(user.id),
        "login": user.login,
        "name": user.full_name,
        "role": user.role,
        "org_inn": user.org_inn,
        "iat": now,
        "exp": now + settings.jwt_ttl_seconds,
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM)


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> CurrentUser:
    if creds is None:
        raise ApiError(401, "UNAUTHORIZED", "Нет токена")
    try:
        claims = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=[ALGORITHM])
        return CurrentUser(
            id=uuid.UUID(claims["sub"]),
            login=claims["login"],
            full_name=claims["name"],
            role=UserRole(claims["role"]),
            org_inn=claims.get("org_inn"),
        )
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise ApiError(401, "UNAUTHORIZED", "Токен недействителен или истёк") from exc


def require_role(*roles: UserRole) -> Callable[..., CurrentUser]:
    """Зависимость FastAPI: пускает только перечисленные роли, иначе 403."""

    def dependency(user: CurrentUser = Depends(current_user)) -> CurrentUser:
        if user.role not in roles:
            raise ApiError(403, "FORBIDDEN", "Роль не позволяет это действие")
        return user

    return dependency


def mask_pd(value: str | None, keep_start: int = 2, keep_end: int = 2) -> str | None:
    """Маскирует ПД для ролей без доступа: 7743158819 → 77••••••19."""
    if not value or len(value) <= keep_start + keep_end:
        return value
    return value[:keep_start] + "•" * (len(value) - keep_start - keep_end) + value[-keep_end:]
