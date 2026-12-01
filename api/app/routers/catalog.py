from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ClubUpdate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

CLUB_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
CLUB_NAME_TAKEN = {
    409: {"model": ErrorResponse, "description": "Название уже занято другим клубом"}
}


def _find_by_name(name: str, exclude_id: int | None = None) -> dict | None:
    for club in storage.CLUBS.values():
        if club["id"] != exclude_id and club["name"].casefold() == name.casefold():
            return club
    return None


@router.get(
    "/clubs",
    response_model=list[Club],
    summary="Клубы",
    description="Список всех клубов.",
)
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses=CLUB_NOT_FOUND,
    summary="Один клуб",
    description="Возвращает клуб по id.",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses=CLUB_NAME_TAKEN,
    summary="Создать клуб",
    description="Создаёт клуб с уникальным названием (без учёта регистра).",
)
def create_club(payload: ClubCreate):
    if _find_by_name(payload.name) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Клуб «{payload.name}» уже существует"
        )
    club = {"id": storage.next_club_id(), "name": payload.name}
    storage.CLUBS[club["id"]] = club
    return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**CLUB_NOT_FOUND, **CLUB_NAME_TAKEN},
    summary="Переименовать клуб",
    description="Меняет название клуба. Новое название тоже должно быть уникальным.",
)
def rename_club(club_id: int, payload: ClubUpdate):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    if _find_by_name(payload.name, exclude_id=club_id) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Клуб «{payload.name}» уже существует"
        )
    club["name"] = payload.name
    return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **CLUB_NOT_FOUND,
        409: {
            "model": ErrorResponse,
            "description": "У клуба есть мероприятия — сначала удалите их",
        },
    },
    summary="Удалить клуб",
    description="Удаляет клуб, если за ним не числится ни одного мероприятия.",
)
def delete_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    linked = sum(1 for event in storage.EVENTS.values() if event["club_id"] == club_id)
    if linked:
        word = (
            "мероприятие"
            if linked == 1
            else "мероприятия"
            if linked < 5
            else "мероприятий"
        )
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"У клуба запланировано {linked} {word}. Сначала удалите или перенесите их",
        )
    del storage.CLUBS[club_id]


@router.get(
    "/rooms",
    response_model=list[Room],
    summary="Аудитории",
    description="Список всех аудиторий.",
)
def list_rooms():
    return list(storage.ROOMS.values())
