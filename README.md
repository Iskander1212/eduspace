# EduSpace — платформа онлайн-курсов и вебинаров

Учебный стенд по дисциплине «Сетевые технологии»: пять микросервисов FastAPI
с собственными базами SQLite, веб-интерфейс на Jinja2, автотесты pytest и
Docker-описание.

| Сервис | Порт | Ответственность | База данных |
|---|---|---|---|
| User Service | 8001 | регистрация, вход, профиль, роли | `eduspace_users.db` |
| Course Service | 8002 | каталог, модули, уроки, записи на курс | `eduspace_courses.db` |
| Webinar Service | 8003 | расписание, регистрация, проведение | `eduspace_webinars.db` |
| Payment Service | 8004 | платежи, возвраты, идемпотентность | `eduspace_payments.db` |
| Progress Service | 8005 | уроки, задания, тесты, статистика | `eduspace_progress.db` |
| Web UI Service | 8006 | страницы Jinja2, HTML-формы | без своей БД |

Варианты использования: UC-01 каталог, UC-02 аккаунт, UC-03 запись на курс,
UC-04 оплата, UC-05 участие в вебинаре, UC-06 сдача задания, UC-07 создание
курса, UC-08 проведение вебинара, UC-09 проверка заданий, UC-10 модерация и
статистика. Подробности — в отчёте по ЛР №1 и в общем отчёте.

## Локальный запуск

```bash
pip install -r requirements.txt
for s in user:8001 course:8002 webinar:8003 payment:8004 progress:8005; do
  name=${s%%:*}; port=${s##*:}
  python -m uvicorn services.${name}_service.main:app --port $port &
done
python -m uvicorn services.ui_service.main:app --port 8006
```

Swagger UI каждого сервиса — `http://127.0.0.1:<порт>/docs`,
веб-интерфейс — `http://127.0.0.1:8006/ui/catalog`.

Переменные окружения (необязательные, значения по умолчанию — локальные):
`DATABASE_DIR` (каталог файлов баз), `USER_URL`, `COURSE_URL`, `PAYMENT_URL`,
`PROGRESS_URL` (адреса соседних сервисов; в Compose — имена служб).

## Сквозной прогон и сбор доказательств

```bash
python run_scenario.py     # сценарий по всем пяти сервисам -> scenario_log.txt
python -m pytest -q --cov=services
```

## Контейнеризация

```bash
docker compose up -d --build     # шесть служб в сети eduspace-net
docker compose ps
docker compose down
```

Один `Dockerfile` собирает все образы: сервис и порт задаются аргументами
`SERVICE` и `PORT`. Файлы баз вынесены в именованные тома, приложение
работает от непривилегированного пользователя.

## Тестовые карты

`4276 5000 1234 5678` — успешная оплата, `4000 0000 0000 0002` — отказ
платёжного шлюза (альтернативный поток A1 сценария UC-04).
