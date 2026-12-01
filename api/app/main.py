from fastapi import FastAPI, HTTPException

app = FastAPI(title="WEB-ОИС API", description="API клубов", version="0.1.0")

CLUBS = [
    {
        "id": 1,
        "name": "IT-клуб",
        "description": "Лекции и воркшопы по программированию",
        "room": "Аудитория 203",
    },
    {
        "id": 2,
        "name": "Шахматный клуб",
        "description": "Турниры и разбор партий",
        "room": "Аудитория 311",
    },
    {
        "id": 3,
        "name": "Клуб настольных игр",
        "description": "Еженедельные игровые вечера",
        "room": "Аудитория 115",
    },
]

ROOMS = [
    {"id": 1, "name": "Аудитория 203", "building": "Главный корпус", "capacity": 40},
    {"id": 2, "name": "Аудитория 311", "building": "Главный корпус", "capacity": 25},
    {"id": 3, "name": "Аудитория 115", "building": "Корпус Б", "capacity": 60},
]


@app.get("/api/clubs")
def list_clubs():
    return CLUBS


@app.get("/api/clubs/{club_id}")
def get_club(club_id: int):
    for club in CLUBS:
        if club["id"] == club_id:
            return club
    raise HTTPException(status_code=404, detail="Клуб не найден")


@app.get("/api/rooms")
def list_rooms():
    return ROOMS

