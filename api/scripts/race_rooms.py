"""Гонка за аудиторию (BR-1, часть 4).

Три потока одновременно отправляют POST /api/events с одной и той же аудиторией
и одним и тем же временем. По правилам должно пройти ровно одно мероприятие —
остальные должны получить 409 (на уровне приложения или constraint
events_room_no_overlap в базе).

Запуск (API должен быть поднят, например `make up-d`):

    docker compose exec api python scripts/race_rooms.py

Переменная окружения API_BASE_URL задаёт адрес API (по умолчанию localhost:8000,
внутри контейнера api тот же http://localhost:8000, т.к. uvicorn слушает на всех
интерфейсах)
"""

from __future__ import annotations

import os
import threading
from datetime import datetime, timedelta, timezone

import httpx

BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
TOMSK = timezone(timedelta(hours=7))

CLUB_ID = 1
ROOM_ID = 1

START = datetime(2026, 12, 15, 10, 0, tzinfo=TOMSK)
END = START + timedelta(hours=2)

N = 3


def attempt(
    i: int, barrier: threading.Barrier, results: list, lock: threading.Lock
) -> None:
    payload = {
        "title": f"Гонка за аудиторию #{i}",
        "description": "Скрипт api/scripts/race_rooms.py",
        "club_id": CLUB_ID,
        "room_id": ROOM_ID,
        "starts_at": START.isoformat(),
        "ends_at": END.isoformat(),
        "capacity": 10,
    }
    barrier.wait()
    response = httpx.post(f"{BASE_URL}/api/events", json=payload, timeout=10)

    detail = ""
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", "")
        except ValueError:
            detail = response.text

    with lock:
        results.append((i, response.status_code, detail))


def main() -> None:
    barrier = threading.Barrier(N)
    lock = threading.Lock()
    results: list[tuple[int, int, str]] = []

    threads = [
        threading.Thread(target=attempt, args=(i, barrier, results, lock))
        for i in range(1, N + 1)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    results.sort(key=lambda row: row[0])
    for i, status_code, detail in results:
        print(f"поток {i}: {status_code}  {detail}")

    created = sum(1 for _, status_code, _ in results if status_code < 400)
    print(f"\nитого создано мероприятий: {created} из {N}")


if __name__ == "__main__":
    main()
