"""Админка кредитной политики: пороги и ставки меняются без релиза, каждая правка — новая версия."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import policy
from app.db import get_session
from app.models import UserRole
from app.schemas import PolicyUpdate
from app.security import CurrentUser, require_role

router = APIRouter(prefix="/admin", tags=["admin"])
readers = require_role(UserRole.ADMIN, UserRole.UNDERWRITER)
admin = require_role(UserRole.ADMIN)


@router.get("/policy")
def get_policy(session: Session = Depends(get_session), _: CurrentUser = Depends(readers)) -> dict:
    row = policy.active_row(session)
    session.commit()
    return policy.view(row)


@router.put("/policy")
def update_policy(
    body: PolicyUpdate, session: Session = Depends(get_session), user: CurrentUser = Depends(admin)
) -> dict:
    policy.active_row(session)  # гарантируем v1 до первой правки
    row = policy.create_version(session, user, body.params, body.comment)
    session.commit()
    return policy.view(row)
