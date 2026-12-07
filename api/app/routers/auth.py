from datetime import datetime, timedelta, timezone
from math import ceil

from fastapi import APIRouter, status, HTTPException, Response, Request
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import CurrentUser
from app.schemas import ErrorResponse, UserRead, RegisterRequest, LoginRequest, ChangePasswordRequest
from app.db import SessionDep, violated_constraint
from app.models import User, AuthSession, LoginAttempt
from app.security import (
    hash_password,
    verify_password,
    new_session_token,
    token_digest,
    SESSION_TTL, SESSION_COOKIE, COOKIE_SECURE
)

router = APIRouter(prefix="/api/auth", tags=["Вход"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}

LOGIN_ATTEMPTS_WINDOW = timedelta(minutes=15)
LOGIN_ATTEMPTS_LIMIT = 5


def _check_login_rate_limit(session: Session, email: str) -> None:
    """BR: не больше 5 неудачных попыток входа на email за 15 минут (часть 3 ДЗ-5).

    Считаем попытки строго по времени, без сброса задним числом: успешный вход
    не удаляет и не "прощает" предыдущие неудачные попытки в этом окне.
    """
    window_start = datetime.now(timezone.utc) - LOGIN_ATTEMPTS_WINDOW
    attempts = session.scalars(
        select(LoginAttempt.created_at)
        .where(LoginAttempt.email == email, LoginAttempt.created_at > window_start)
        .order_by(LoginAttempt.created_at)
    ).all()
    if len(attempts) >= LOGIN_ATTEMPTS_LIMIT:
        retry_after = attempts[0] + LOGIN_ATTEMPTS_WINDOW - datetime.now(timezone.utc)
        minutes = max(1, ceil(retry_after.total_seconds() / 60))
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Слишком много попыток, попробуйте через {minutes} минут",
        )

@router.post(
    "/resister",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email уже зарегистрирован"}},
    summary="Регистрация студента",
)
def register(payload: RegisterRequest, session: SessionDep):
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "users_email_key":
            raise HTTPException(status.HTTP_409_CONFLICT, "Этот email уже зарегистрирован") from exc
        raise
    return user

@router.post(
    "/login",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Неверный логин или пароль"},
        429: {"model": ErrorResponse, "description": "Слишком много неудачных попыток входа"},
    },
    summary="Вход",
)
def login(payload: LoginRequest, response: Response, session: SessionDep):
    email = payload.email.strip().lower()
    # Проверяем лимит до пароля и независимо от него: даже с верным паролем
    # шестая попытка за 15 минут должна получить 429, а не "пароль верный".
    # Иначе сам факт разного ответа (429 вместо 401) выдал бы, что пароль угадан.
    _check_login_rate_limit(session, email)

    user = session.scalars(select(User).where(func.lower(User.email) == email)).first()
    if not verify_password(user.password_hash if user else None, payload.password) or (
        user is not None and not user.is_active
    ):
        session.add(LoginAttempt(email=email))
        session.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверный email или пароль")

    token = new_session_token()
    session.add(
        AuthSession(
            token_hash=token_digest(token),
            user=user,
            expires_at=datetime.now(timezone.utc) + SESSION_TTL,
        )
    )
    session.commit()

    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax"
    )

    return user

@router.post(
    "/loguot",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=UNAUTHORIZED,
    summary="Выход"
)
def logout(request: Request, response: Response, user: CurrentUser, session: SessionDep):
    token = request.cookies.get(SESSION_COOKIE, "")
    session.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    session.commit()
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=COOKIE_SECURE, samesite="lax")

@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED, summary="Кто я")
def me(user: CurrentUser):
    return user


@router.post(
    "/password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        400: {"model": ErrorResponse, "description": "Старый пароль неверен"},
    },
    summary="Сменить пароль",
)
def change_password(
    payload: ChangePasswordRequest, request: Request, user: CurrentUser, session: SessionDep
):
    if not verify_password(user.password_hash, payload.old_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Старый пароль неверен")

    user.password_hash = hash_password(payload.new_password)

    # Все ОСТАЛЬНЫЕ сессии пользователя удаляются, текущая (по которой пришёл
    # этот запрос) продолжает работать — поэтому исключаем её токен из удаления.
    current_token = request.cookies.get(SESSION_COOKIE, "")
    session.execute(
        delete(AuthSession).where(
            AuthSession.user_id == user.id,
            AuthSession.token_hash != token_digest(current_token),
        )
    )
    session.commit()
