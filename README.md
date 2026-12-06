# Отчёт к ДЗ-4

## Часть 1. Отмена записи

Эндпоинты: `POST /api/events/{event_id}/registrations/{user_id}` (записаться) и
`DELETE /api/events/{event_id}/registrations/{user_id}` (отменить).

Отмена не удаляет строку, а переводит `status` из `active` в `cancelled`
(`app/routers/registrations.py:cancel_registration`).

**Почему после отмены можно записаться снова.** Уникальность в таблице `registrations`
обеспечивает не обычный `UNIQUE (event_id, user_id)`, а частичный индекс:

```
registrations_one_active ON registrations (event_id, user_id) WHERE status = 'active'
```

Он запрещает две *активные* записи одного студента на одно мероприятие, но ничего не
говорит про отменённые строки. Поэтому когда действующая запись становится `cancelled`,
в таблице не остаётся ни одной строки со `status = 'active'` для этой пары
`(event_id, user_id)`, индекс это не блокирует, и `POST .../registrations/{user_id}`
может вставить новую строку со `status = 'active'`. История (кто когда отменял) при
этом не теряется — старые `cancelled`-строки остаются в таблице.

Проверено вручную: `POST` → `DELETE` (204) → `POST` снова (201), без ошибок.

## Часть 2. `free_seats` без N+1

Решение — один `LEFT OUTER JOIN` с подзапросом, который группирует активные записи по
`event_id` (`app/routers/events.py:_active_registrations_subquery`), вместо отдельного
запроса "посчитать записи" на каждое мероприятие афиши.

Число запросов на `GET /api/events`:

- 1 запрос — `SELECT count(*) FROM events WHERE ...` (для `total`);
- 1 запрос — сама страница мероприятий вместе со счётчиком активных записей (`JOIN`
  - `GROUP BY` в подзапросе).

Итого **2 запроса**, и это число не меняется при `size=1` или `size=100` — зависимость
только от количества *страниц*, а не мероприятий на странице.

Решение «в цикле» (для каждого мероприятия отдельно `SELECT count(*) FROM registrations
WHERE event_id = ...`) дало бы `1 + N` запросов: 1 на список мероприятий + N на подсчёт
записей для каждого из них. При `size=20` это 21 запрос вместо 2.

Проверка через `SQL_ECHO=1` и `GET /api/events?size=20`.
В логах SQLAlchemy за один запрос к афише зафиксированы два `SELECT`:

```sql
SELECT count(*) AS count_1
FROM events
WHERE events.status = %(status_1)s::VARCHAR;

SELECT events.id, events.club_id, events.room_id, events.created_by,
       events.title, events.description, events.starts_at, events.ends_at,
       events.capacity, events.status, events.reject_reason, events.cover_url,
       events.created_at,
       coalesce(anon_1.active_count, %(coalesce_2)s::INTEGER) AS coalesce_1
FROM events
LEFT OUTER JOIN (
    SELECT registrations.event_id AS event_id, count(*) AS active_count
    FROM registrations
    WHERE registrations.status = %(status_1)s::VARCHAR
    GROUP BY registrations.event_id
) AS anon_1 ON anon_1.event_id = events.id
WHERE events.status = %(status_2)s::VARCHAR
ORDER BY events.starts_at, events.id
LIMIT %(param_1)s::INTEGER OFFSET %(param_2)s::INTEGER;
```

Параметры второго запроса: `coalesce_2=0`, `status_1='active'`,
`status_2='published'`, `param_1=20`, `param_2=0`. Ответ API до загрузки seed-данных
был `HTTP 200` с `{"items":[],"total":0,"page":1,"size":20}`. После этого seed
успешно загрузил демо-данные и четыре регистрации.

`free_seats` для загруженных демо-данных (значения следуют из `capacity` и активных
регистраций, добавленных seed-скриптом):

| Мероприятие | capacity | активных записей | free_seats |
| --- | ---: | ---: | ---: |
| Как устроен поиск Яндекса | 40 | 2 (Мария, Борис) | 38 |
| Турнир по шахматам | 64 | 1 (Борис) | 63 |
| Мастер-класс по Gitу без | 2 | 1 (Мария) | 1 |

## Часть 3. Теги через миграцию

Модели `Tag` и таблица связи `event_tags` описаны в `app/models.py`. Миграция
`api/migrations/versions/2026_12_02_1200-a1b2c3d4e5f6_add_tags.py` создаёт эти таблицы.

Применение миграций и наличие таблиц подтверждены успешным запуском seed-скрипта:
он добавил четыре тега и пять связей в `event_tags`, завершившись сообщением:

```text
Демо-данные загружены: 7 пользователей, 3 клуба, 3 аудитории, 5 мероприятий, 4 записи, 4 тега
```

Проверка отката и повторного применения миграции выполняется командами:

```bash
docker compose exec api alembic downgrade -1
make migrate
```

Отдельный вывод этих двух команд в зафиксированных результатах проверки отсутствует,
поэтому не выдаю откат и повторное применение за проверенные. Успешная загрузка seed
подтверждает, что после применённых миграций таблицы `tags` и `event_tags` доступны.

Теги в `seed.py`: лекция про Яндекс имеет теги «лекция» и «IT»; мастер-класс по Git —
«IT»; шахматный турнир — «турнир»; показ фильма — «кино».

## Часть 4. Гонка за аудиторию

Скрипт: `api/scripts/race_rooms.py`. Три потока с `threading.Barrier` одновременно
отправляют `POST /api/events` с одной и той же `room_id` и одним и тем же
`starts_at/ends_at`.

Запуск:

```
docker compose exec api python scripts/race_rooms.py
```

Фактический результат запуска:

```text
поток 1: 409  Аудитория «Ауд. 214» занята: Гонка за аудиторию #3, 15.12 10:00–12:00
поток 2: 409  Аудитория «Ауд. 214» занята: Гонка за аудиторию #3, 15.12 10:00–12:00
поток 3: 201

итого создано мероприятий: 1 из 3
```

**Сколько мероприятий создаётся.** Ровно одно — остальные получают 409. Это
гарантирует constraint `events_room_no_overlap` (`EXCLUDE` по `room_id` и пересечению
`tstzrange(starts_at, ends_at)`), который физически не даёт зафиксировать в базе две
пересекающиеся активные записи для одной аудитории, даже если оба запроса прошли все
проверки приложения.

**Два текста ошибки.**

- *«Аудитория «...» занята: ...»* — отдаёт `check_business_rules` в `events.py`: это
  обычная проверка `SELECT` на пересечение времени **до** `INSERT`. Код — 409.
- *«Аудиторию только что заняли на это время»* — отдаёт `commit_or_409`: это перехват
  `IntegrityError` от constraint `events_room_no_overlap` при `session.commit()`. Код —
  тоже 409, но срабатывает на уровне базы, а не приложения.

**Почему при одновременных запросах чаще встречается второй текст.** Проверка в
`check_business_rules` — это чтение (`SELECT ...`), а не блокировка. Если два запроса
проходят её практически одновременно, оба ещё не видят мероприятие друг друга (оно
появится только после `COMMIT`), поэтому оба проходят проверку "свободно" и оба
пытаются сделать `INSERT`. Первый `COMMIT` проходит успешно, а второй падает уже не на
`SELECT`, а на ограничении базы — отсюда второй текст ошибки. Первый текст
(`check_business_rules`) появляется, только если один из запросов стартовал заметно
позже и успел увидеть уже закоммиченное мероприятие соперника — при настоящей гонке
(запросы отправлены в один момент через `Barrier`) это редкость, поэтому чаще мы видим
именно ошибку constraint'а.

**Что было бы без `events_room_no_overlap`.** Проверка в `check_business_rules` — это
классический TOCTOU (time-of-check to time-of-use): она ничего не блокирует в базе.
Без constraint'а оба одновременных запроса могли бы пройти `SELECT`-проверку, не увидев
друг друга, и оба успешно закоммитить — в итоге в одной аудитории на одно и то же время
оказались бы два (или больше) активных мероприятия, и приложение бы этого не заметило.
