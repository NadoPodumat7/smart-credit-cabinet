"""Вход, профиль, каталог продуктов, калькулятор и реквизиты компании по ИНН."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit, policy
from app.config import settings
from app.db import get_session
from app.errors import ApiError, field_error, not_found, validation
from app.models import OrgRole, Product, User, UserRole
from app.pipeline.sources import Sources, get_sources
from app.schemas import CalculationRequest, LoginRequest, ProductCode
from app.security import CurrentUser, create_token, current_user, verify_password
from app.views import company_view, product_view
from risk.calc import calculate
from shared.validators import inn_error

router = APIRouter()


async def _company(sources: Sources, inn: str) -> dict[str, Any] | None:
    result = await sources.fetch("EGRUL", inn)
    if result.status == "OK":
        return company_view(result.data or {}, inn)
    if result.not_found:
        return None
    raise ApiError(503, "SOURCE_UNAVAILABLE", "ЕГРЮЛ сейчас не отвечает, попробуйте через минуту")


async def _me(user: CurrentUser, sources: Sources) -> dict[str, Any]:
    organization = None
    if user.role == UserRole.CLIENT and user.org_inn:
        try:
            organization = await _company(sources, user.org_inn)
        except ApiError:
            organization = None  # профиль не должен падать из-за ЕГРЮЛ
    return {
        "id": str(user.id),
        "login": user.login,
        "full_name": user.full_name,
        "role": user.role,
        "org_role": user.org_role,
        "organization": organization,
    }


@router.post("/auth/login", tags=["auth"])
async def login(
    body: LoginRequest, session: Session = Depends(get_session), sources: Sources = Depends(get_sources)
) -> dict[str, Any]:
    user = session.scalars(select(User).where(User.login == body.login)).first()
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "Неверный логин или пароль")
    audit.log(
        session,
        actor_type=user.role,
        actor_id=user.id,
        action="auth.login",
        entity_type="user",
        entity_id=str(user.id),
    )
    session.commit()
    me = CurrentUser(
        user.id,
        user.login,
        user.full_name,
        UserRole(user.role),
        user.org_inn,
        OrgRole(user.org_role) if user.org_role else None,
    )
    return {
        "access_token": create_token(user),
        "token_type": "Bearer",
        "expires_in": settings.jwt_ttl_seconds,
        "me": await _me(me, sources),
    }


@router.get("/me", tags=["me"])
async def get_me(user: CurrentUser = Depends(current_user), sources: Sources = Depends(get_sources)) -> dict:
    return await _me(user, sources)


@router.get("/products", tags=["products"])
def list_products(
    session: Session = Depends(get_session), _: CurrentUser = Depends(current_user)
) -> list[dict]:
    products = session.scalars(select(Product).where(Product.is_active).order_by(Product.min_amount_rub))
    key_rate = policy.active(session)[1]["key_rate_pct"]
    return [product_view(p, key_rate) for p in products]


@router.post("/products/{code}/calculate", tags=["products"])
def calculate_payment(
    code: ProductCode,
    body: CalculationRequest,
    session: Session = Depends(get_session),
    _: CurrentUser = Depends(current_user),
) -> dict:
    product = session.scalars(select(Product).where(Product.code == code, Product.is_active)).first()
    if product is None:
        raise not_found("Продукт")
    errors = []
    if body.amount_rub < product.min_amount_rub:
        errors.append(field_error("amount_rub", "AMOUNT_BELOW_MIN", min=product.min_amount_rub))
    if body.amount_rub > product.max_amount_rub:
        errors.append(field_error("amount_rub", "AMOUNT_ABOVE_MAX", max=product.max_amount_rub))
    if body.term_months < product.min_term_months:
        errors.append(field_error("term_months", "TERM_BELOW_MIN", min=product.min_term_months))
    if body.term_months > product.max_term_months:
        errors.append(field_error("term_months", "TERM_ABOVE_MAX", max=product.max_term_months))
    if errors:
        raise validation(errors)
    key_rate = policy.active(session)[1]["key_rate_pct"]
    rate = body.rate_pct or product_view(product, key_rate)["base_rate_pct"]
    return calculate(body.amount_rub, body.term_months, rate, date.today())


@router.get("/companies/{inn}", tags=["companies"])
async def get_company(
    inn: str, _: CurrentUser = Depends(current_user), sources: Sources = Depends(get_sources)
) -> dict:
    code = inn_error(inn)
    if code:
        raise validation([field_error("inn", code)])
    company = await _company(sources, inn)
    if company is None:
        raise not_found("Компания")
    return company
