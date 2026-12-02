# EduSpace на MongoDB — ЛР №3 «Подключение базы данных к проекту»

Микросервисный проект «EduSpace» (пять сервисов, порты 8001–8005), переведённый
с SQLite/SQLModel на документную СУБД **MongoDB** с ODM **Beanie**.

Выполнил: Заманов И. А., гр. ИВТ-ПО-401Б.

## Состав сервисов и баз данных

| Сервис | Порт | База MongoDB | Коллекции |
|---|---|---|---|
| User Service | 8001 | `eduspace_users` | `users` |
| Course Service | 8002 | `eduspace_courses` | `courses` |
| Webinar Service | 8003 | `eduspace_webinars` | `webinars` |
| Payment Service | 8004 | `eduspace_payments` | `payments` |
| Progress Service | 8005 | `eduspace_progress` | `course_progress`, `assignments`, `quiz_attempts` |

## Установка и запуск

```bash
python -m venv venv
source venv/Scripts/activate        # Windows (Git Bash); Linux/macOS: source venv/bin/activate
pip install -r requirements.txt

# сервер MongoDB (локально, порт 27017)
mongod --dbpath /c/data/db

# пять сервисов — каждый в своём терминале, из корня проекта
python -m uvicorn services.user_service.main:app     --port 8001
python -m uvicorn services.course_service.main:app   --port 8002
python -m uvicorn services.webinar_service.main:app  --port 8003
python -m uvicorn services.payment_service.main:app  --port 8004
python -m uvicorn services.progress_service.main:app --port 8005
```

Строка подключения задаётся переменной окружения `DATABASE_URL`, по умолчанию
`mongodb://localhost:27017/eduspace_<сервис>`.

Swagger UI: `http://127.0.0.1:8001/docs`. Просмотр сохранённых документов в
табличном виде: `http://127.0.0.1:8001/db-view` (аналогично для остальных портов).

## Проверка

```bash
# чистые базы: в mongosh выполнить db.getSiblingDB('eduspace_users').dropDatabase() и т.д.
python run_scenario.py      # 50 запросов, журнал в scenario_log.txt
```

## Отличия от ЛР №2 (SQLite)

* модели `SQLModel(table=True)` заменены документами `beanie.Document` с ключом ObjectId;
* связи (уроки курса, записанные слушатели, участники вебинара, возвраты платежа)
  хранятся вложенными списками внутри документа, отдельных таблиц связей нет;
* вместо `conn()`/`get_session()` — `init_db()` с `init_beanie()` в `lifespan`
  и универсальный класс `Database` (`save/get/get_all/update/delete`);
* добавлены страницы `/db-view` для наглядного просмотра коллекций.
