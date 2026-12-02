#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сквозной сценарий проверки пяти микросервисов EduSpace на MongoDB.

Запуск (сервер mongod и все сервисы уже подняты на портах 8001–8005):
    python run_scenario.py

Печатает строки «метод — адрес — код ответа — тело» и сохраняет журнал
в файл scenario_log.txt (используется в отчёте по ЛР №3).
"""
import json

import httpx

USER = "http://127.0.0.1:8001"
COURSE = "http://127.0.0.1:8002"
WEBINAR = "http://127.0.0.1:8003"
PAYMENT = "http://127.0.0.1:8004"
PROGRESS = "http://127.0.0.1:8005"

MAX_BODY = 200
lines = []
errors = 0


def head(title):
    bar = "=" * 78
    print(bar, title, bar, sep="\n")
    lines.extend([bar, title, bar])


def call(method, url, payload=None, note="", expect=None):
    """Выполняет запрос, печатает код и тело ответа, возвращает JSON-тело."""
    global errors
    with httpx.Client(timeout=15.0) as client:
        response = client.request(method, url, json=payload)
    body = response.text.replace("\n", " ")
    if len(body) > MAX_BODY:
        body = body[:MAX_BODY] + "…"
    ok = "" if expect is None or response.status_code == expect else "  <-- ОЖИДАЛСЯ %s" % expect
    if ok:
        errors += 1
    print(f"{method:6} {url:46} {response.status_code} OK{ok}")
    print(f"       {note} → {body}")
    lines.append(f"{method:6} {url:46} {response.status_code} OK{ok}")
    lines.append(f"       {note} → {body}")
    try:
        return response.json()
    except json.JSONDecodeError:
        return None


head("1. USER SERVICE — регистрация, вход, профиль (UC-02)")
student = call("POST", f"{USER}/users/signup",
               {"email": "student201@eduspace.ru", "password": "se12345",
                "display_name": "Студент", "role_code": "student"},
               "регистрация студента", 201)
user_id = student["user_id"]
call("POST", f"{USER}/users/signup",
     {"email": "student201@eduspace.ru", "password": "se12345",
      "display_name": "Студент", "role_code": "student"},
     "A1: повторная регистрация (e-mail занят)", 409)
teacher = call("POST", f"{USER}/users/signup",
               {"email": "teacher201@eduspace.ru", "password": "se12345",
                "display_name": "Искандер Заманов", "role_code": "teacher"},
               "регистрация преподавателя", 201)
teacher_id = teacher["user_id"]
admin = call("POST", f"{USER}/users/signup",
             {"email": "admin201@eduspace.ru", "password": "se12345",
              "display_name": "Администратор", "role_code": "admin"},
             "регистрация администратора", 201)
call("POST", f"{USER}/users/signin",
     {"email": "student201@eduspace.ru", "password": "se12345"},
     "вход с верным паролем", 200)
call("POST", f"{USER}/users/signin",
     {"email": "student201@eduspace.ru", "password": "wrong"},
     "A1: неверный пароль", 401)
call("GET", f"{USER}/users/{user_id}", None, "чтение документа по ObjectId", 200)
call("PUT", f"{USER}/users/edit/{user_id}",
     {"display_name": "Заманов Искандер"},
     "редактирование профиля", 200)
call("PUT", f"{USER}/users/edit/{user_id}",
     {"old_password": "wrong", "new_password": "se12345"},
     "A1: старый пароль введён неверно", 400)
call("PUT", f"{USER}/users/roles/{user_id}", {"role_code": "teacher"},
     "назначение дополнительной роли", 200)
call("GET", f"{USER}/users/", None, "список документов коллекции users", 200)

head("2. COURSE SERVICE — каталог, карточка, запись (UC-01, UC-03)")
course = call("POST", f"{COURSE}/courses/new",
              {"owner_user_id": teacher_id, "title": "Python с нуля",
               "description": "Базовый курс по программированию",
               "price_minor": 499900, "currency": "RUB"},
              "создание платного курса", 201)
course_id = course["course_id"]
free = call("POST", f"{COURSE}/courses/new",
            {"owner_user_id": teacher_id, "title": "Введение в веб",
             "description": "Бесплатный вводный курс", "price_minor": 0},
            "создание бесплатного курса", 201)
free_id = free["course_id"]
call("GET", f"{COURSE}/courses/", None, "каталог после создания", 200)
call("GET", f"{COURSE}/courses/?q=Python", None, "поиск по названию", 200)
call("GET", f"{COURSE}/courses/{course_id}", None, "карточка курса", 200)
call("PUT", f"{COURSE}/courses/edit/{course_id}", {"status": "published"},
     "UC-10: публикация курса", 200)
call("POST", f"{COURSE}/courses/{course_id}/lessons",
     {"title": "Урок 1. Переменные", "content_url": "https://cdn.eduspace.ru/l1.mp4",
      "position": 1}, "добавление урока в документ курса", 200)
call("POST", f"{COURSE}/courses/{course_id}/lessons",
     {"title": "Урок 2. Циклы", "content_url": "https://cdn.eduspace.ru/l2.mp4",
      "position": 2}, "второй урок вложенным элементом", 200)
call("POST", f"{COURSE}/courses/{course_id}/enroll", {"user_id": user_id},
     "UC-03: запись на курс", 200)
call("POST", f"{COURSE}/courses/{course_id}/enroll", {"user_id": user_id},
     "A1: повторная запись на курс", 409)
call("POST", f"{COURSE}/courses/{free_id}/enroll", {"user_id": user_id},
     "UC-03: запись на бесплатный курс", 200)

head("3. WEBINAR SERVICE — вебинар, регистрация, участие (UC-05)")
webinar = call("POST", f"{WEBINAR}/webinars/new",
               {"course_id": course_id, "host_user_id": teacher_id,
                "title": "Вебинар: первые шаги в Python",
                "starts_at": "2026-12-20T18:00:00", "ends_at": "2026-12-20T19:30:00",
                "capacity": 2},
               "создание вебинара (2 места)", 201)
webinar_id = webinar["webinar_id"]
call("GET", f"{WEBINAR}/webinars/", None, "расписание вебинаров", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/register", {"user_id": user_id},
     "регистрация студента", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/register", {"user_id": user_id},
     "A1: повторная регистрация (дубликат)", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/register", {"user_id": teacher_id},
     "регистрация второго участника", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/register", {"user_id": admin["user_id"]},
     "A1: свободных мест нет", 409)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/join", {"user_id": user_id},
     "A2: вход до начала трансляции", 409)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/start", None,
     "запуск трансляции", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/join", {"user_id": user_id},
     "UC-05: вход в трансляцию", 200)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/join", {"user_id": admin["user_id"]},
     "A3: вход без регистрации", 403)
call("POST", f"{WEBINAR}/webinars/{webinar_id}/finish", None,
     "завершение вебинара", 200)

head("4. PAYMENT SERVICE — оплата, идемпотентность, возврат (UC-04)")
declined = call("POST", f"{PAYMENT}/payments/create",
                {"user_id": user_id, "order_id": "order-301", "amount_minor": 499900,
                 "card_number": "4000 0000 0000 0002", "idempotency_key": "order-301"},
                "A1: карта отклонена провайдером", 402)
payment = call("POST", f"{PAYMENT}/payments/create",
               {"user_id": user_id, "order_id": "order-302", "amount_minor": 499900,
                "card_number": "4276 5000 1234 5678", "idempotency_key": "order-302"},
               "успешная оплата тестовой картой", 201)
payment_id = payment["payment_id"]
call("POST", f"{PAYMENT}/payments/create",
     {"user_id": user_id, "order_id": "order-302", "amount_minor": 499900,
      "card_number": "4276 5000 1234 5678", "idempotency_key": "order-302"},
     "A2: идемпотентный повтор запроса", 201)
call("GET", f"{PAYMENT}/payments/history/{user_id}", None,
     "история платежей пользователя", 200)
call("POST", f"{PAYMENT}/payments/{payment_id}/refund", {"reason": "Отмена курса"},
     "оформление возврата", 200)
call("POST", f"{PAYMENT}/payments/{payment_id}/refund", {"reason": "Отмена курса"},
     "A3: повторный возврат", 409)

head("5. PROGRESS SERVICE — прогресс, задания, тесты (UC-06, UC-09, UC-10)")
call("POST", f"{PROGRESS}/progresss/lesson/complete",
     {"user_id": user_id, "course_id": course_id, "lesson_id": "lesson-1",
      "total_lessons": 2}, "UC-06: первый урок завершён", 200)
call("POST", f"{PROGRESS}/progresss/lesson/complete",
     {"user_id": user_id, "course_id": course_id, "lesson_id": "lesson-2",
      "total_lessons": 2}, "UC-06: второй урок завершён", 200)
call("POST", f"{PROGRESS}/progresss/lesson/complete",
     {"user_id": user_id, "course_id": course_id, "lesson_id": "lesson-2",
      "total_lessons": 2}, "A1: повторное завершение урока", 200)
call("GET", f"{PROGRESS}/progresss/{user_id}/{course_id}", None,
     "просмотр прогресса студента", 200)
assignment = call("POST", f"{PROGRESS}/progresss/assignment/submit",
                  {"user_id": user_id, "course_id": course_id,
                   "lesson_id": "lesson-2", "answer_text": "Ответ на задание 2"},
                  "сдача задания", 201)
assignment_id = assignment["assignment_id"]
call("POST", f"{PROGRESS}/progresss/assignment/submit",
     {"user_id": user_id, "course_id": course_id, "lesson_id": "lesson-2",
      "answer_text": "большой файл", "file_url": "video.iso"},
     "A1: файл больше 10 МБ", 413)
call("GET", f"{PROGRESS}/progresss/assignments/{course_id}", None,
     "список сданных работ для преподавателя", 200)
call("PUT", f"{PROGRESS}/progresss/assignment/{assignment_id}/check",
     {"grade": 92, "comment": "Хорошая работа"}, "UC-09: проверка задания", 200)
call("PUT", f"{PROGRESS}/progresss/assignment/{assignment_id}/check",
     {"grade": 120, "comment": ""}, "A2: оценка вне диапазона 0…100", 422)
call("POST", f"{PROGRESS}/progresss/quiz/result",
     {"user_id": user_id, "course_id": course_id, "score": 88, "passed": True},
     "сохранение результата теста", 201)
call("GET", f"{PROGRESS}/progresss/stats/{course_id}", None,
     "UC-10: сводная статистика по курсу", 200)

head("ИТОГ")
summary = (f"Сценарий выполнен: {len([l for l in lines if l[:6] in ('POST  ', 'GET   ',
           'PUT   ', 'DELETE')])} запросов, ошибок: {errors}.")
print(summary)
lines.append(summary)

with open("scenario_log.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("журнал сохранён: scenario_log.txt")
