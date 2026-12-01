# EduSpace — микросервисная платформа (ЛР №2)

Отчёт по лабораторной работе №2 «Проектирование структуры на основе микросервисов»
по дисциплине «Сетевые технологии».

Выполнил: Заманов И. А., гр. ИВТ-ПО-401Б

Платформа онлайн-курсов и вебинаров «EduSpace» (домен и варианты использования —
из ЛР №1) разбита на пять микросервисов. Каждый сервис имеет собственную базу
данных SQLite и построен по образцу практического занятия №7: пакеты
`models`, `database`, `routes` и точка входа `main.py`.

## Состав сервисов

| Сервис | Порт | База данных | Варианты использования |
|---|---|---|---|
| User Service | 8001 | `eduspace_users.db` | UC-02 — аккаунты, роли, вход |
| Course Service | 8002 | `eduspace_courses.db` | UC-01, UC-03, UC-07 — каталог, модули, уроки, запись |
| Webinar Service | 8003 | `eduspace_webinars.db` | UC-05, UC-08 — вебинары и регистрация |
| Payment Service | 8004 | `eduspace_payments.db` | UC-04 — платежи, возвраты |
| Progress Service | 8005 | `eduspace_progress.db` | UC-06, UC-09, UC-10 — прогресс, задания, тесты |

## Установка

```bash
git clone https://github.com/Iskander1212/eduspace.git
cd eduspace
python -m venv venv
source venv/Scripts/activate        # Windows (Git Bash)
# source venv/bin/activate          # Linux / macOS
pip install -r requirements.txt
```

## Запуск

Из корня проекта (каталог, где лежит `services/`) — каждый сервис в своём терминале:

```bash
python -m uvicorn services.user_service.main:app     --port 8001
python -m uvicorn services.course_service.main:app   --port 8002
python -m uvicorn services.webinar_service.main:app  --port 8003
python -m uvicorn services.payment_service.main:app  --port 8004
python -m uvicorn services.progress_service.main:app --port 8005
```

Альтернативно каждый сервис запускается как отдельная программа:

```bash
python services/user_service/main.py
python services/course_service/main.py
python services/webinar_service/main.py
python services/payment_service/main.py
python services/progress_service/main.py
```

Swagger UI: `http://127.0.0.1:8001/docs` (аналогично для остальных портов).
При старте сервис создаёт таблицы в своей базе; SQL-запросы выводятся в консоль
(`echo=True`), что удобно показывать на защите.

## Проверка работы

Сквозной сценарий из 57 запросов (основные и альтернативные ветки всех вариантов
использования). Запускать при поднятых сервисах и пустых базах:

```bash
rm -f services/*/*.db          # при необходимости начать с чистых БД
python run_scenario.py
```

Скрипт печатает журнал «метод — адрес — код ответа — тело» и сохраняет его в
`scenario_log.txt`.

## Структура проекта

```
eduspace/
├── README.md
├── requirements.txt
├── run_scenario.py                  # сквозной сценарий проверки
└── services/
    ├── user_service/                # порт 8001, eduspace_users.db
    │   ├── main.py
    │   ├── database/connection.py
    │   ├── models/users.py
    │   └── routes/users.py
    ├── course_service/              # порт 8002, eduspace_courses.db
    ├── webinar_service/             # порт 8003, eduspace_webinars.db
    ├── payment_service/             # порт 8004, eduspace_payments.db
    └── progress_service/            # порт 8005, eduspace_progress.db
```

## Проектные решения

* **Database-per-Service.** Внешние ключи (FOREIGN KEY) объявлены только внутри
  одной базы; между сервисами передаются целочисленные идентификаторы
  (`user_id`, `course_id`), согласованность которых обеспечивается на уровне API.
* **Деньги — в копейках.** Поля `price_minor` и `amount_minor` целочисленные,
  это исключает ошибки округления.
* **Идемпотентность платежей.** Поле `idempotency_key` с ограничением UNIQUE:
  повторный запрос из-за сетевого сбоя не создаёт второе списание.
* **Защита от дубликатов.** Уникальные пары `(course_id, user_id)` в enrollments,
  `(user_id, lesson_id)` в lesson_completions и `(user_id, course_id)` в
  course_progress: повторная операция не создаёт новую запись и не увеличивает
  процент прохождения.
* **JSON-колонки.** Роли пользователя и список участников вебинара хранятся как
  JSON — в ЛР №1 это были вложенные документы MongoDB, структура сохранена.
* **Современный API SQLModel.** Инициализация БД через `lifespan` вместо
  устаревшего `@app.on_event("startup")`, сериализация через `model_dump()`.

## Переход на PostgreSQL

Модели SQLModel не зависят от СУБД. Достаточно изменить строку подключения в
`services/<имя>_service/database/connection.py`:

```python
database_connection_string = "postgresql+psycopg://user:password@localhost:5432/eduspace_users"
```

## Тестовые данные платёжного шлюза

| Номер карты | Результат |
|---|---|
| 4276 5000 1234 5678 | успешная оплата |
| 4242 4242 4242 4242 | успешная оплата |
| 4000 0000 0000 0002 | отказ шлюза (код 402) |

Платёжный шлюз и сервис видеоконференций эмулируются: реальные провайдеры в
рамках лабораторной работы не подключаются.
