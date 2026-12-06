from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import SessionDep
from app.models import Event, Registration, User
from app.schemas import ErrorResponse

router = APIRouter(prefix="/api/events/{event_id}/registrations", tags=["Записи"])

NOT_FOUND = {
    404: {
        "model": ErrorResponse,
        "description": "Мероприятие, пользователь или активная запись не найдены",
    }
}
CONFLICT = {
    409: {
        "model": ErrorResponse,
        "description": "Нарушено бизнес-правило записи/отмены",
    }
}


def _get_event(session: Session, event_id: int) -> Event:
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Мероприятие не найдено")
    return event


def _get_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Пользователь не найден")
    return user


def _active_registration(
    session: Session, event_id: int, user_id: int
) -> Registration | None:
    return session.scalar(
        select(Registration).where(
            Registration.event_id == event_id,
            Registration.user_id == user_id,
            Registration.status == "active",
        )
    )


@router.post(
    "/{user_id}",
    status_code=status.HTTP_201_CREATED,
    responses={**NOT_FOUND, **CONFLICT},
    summary="Записаться на мероприятие",
)
def create_registration(event_id: int, user_id: int, session: SessionDep):
    """Путь временный: когда появится вход, станет POST .../registrations/me."""
    event = _get_event(session, event_id)
    _get_user(session, user_id)

    now = datetime.now(timezone.utc)
    if event.starts_at <= now:
        raise HTTPException(status.HTTP_409_CONFLICT, "Мероприятие уже началось")

    if _active_registration(session, event_id, user_id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Активная запись уже есть")

    active_count = session.scalar(
        select(func.count())
        .select_from(Registration)
        .where(Registration.event_id == event_id, Registration.status == "active")
    )
    if active_count >= event.capacity:
        raise HTTPException(status.HTTP_409_CONFLICT, "Свободных мест нет")

    registration = Registration(event_id=event_id, user_id=user_id, status="active")
    session.add(registration)
    session.commit()
    return {"event_id": event_id, "user_id": user_id, "status": "active"}


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT},
    summary="Отменить запись (BR-5)",
)
def cancel_registration(event_id: int, user_id: int, session: SessionDep):
    event = _get_event(session, event_id)

    registration = _active_registration(session, event_id, user_id)
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Активная запись не найдена")

    now = datetime.now(timezone.utc)
    if event.starts_at <= now:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Мероприятие уже началось, отмена невозможна"
        )

    registration.status = "cancelled"
    session.commit()
