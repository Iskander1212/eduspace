#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сквозной сценарий проверки пяти сервисов EduSpace.

Запуск (все сервисы уже подняты на портах 8001–8005):
    python3 run_scenario.py

Печатает таблицу «запрос → код ответа → тело» и сохраняет журнал
в файл scenario_log.txt — он используется в отчёте по ЛР №2.
"""
import json
from datetime import datetime

import httpx

USER = "http://127.0.0.1:8001"
COURSE = "http://127.0.0.1:8002"
WEBINAR = "http://127.0.0.1:8003"
PAYMENT = "http://127.0.0.1:8004"
PROGRESS = "http://127.0.0.1:8005"

TICK = "—"
lines = []


def head(title):
    bar = "=" * 78
    print(bar)
    print(title)
    print(bar)
    lines.append(bar)
    lines.append(title)
    lines.append(bar)


def call(method, url, payload=None, note="", expect=None):
    """Выполняет запрос и печатает результат в виде, пригодном для отчёта."""
    with httpx.Client(timeout=10.0) as client:
        response = client.request(method, url, json=payload)
    body = response.text
    try:
        parsed = response.json()
        if isinstance(parsed, dict):
            body = json.dumps(parsed, ensure_ascii=False)
    except json.JSONDecodeError:
        pass
    if len(body) > 200:
        body = body[:197] + "..."
    mark = ""
    if expect is not None:
        mark = " OK" if response.status_code == expect else " !! ожидался %d" % expect
    row = f"{method:6} {url:<52} {response.status_code}{mark}"
    print(row)
    print("       " + (note or "") + (" → " + body if body else ""))
    lines.append(row)
    lines.append("       " + (note or "") + (" → " + body if body else ""))
    return response


head("1. USER SERVICE — регистрация, вход, профиль (UC-02)")

stamp = datetime.now().strftime("%H%M%S")
student_email = f"student{stamp}@eduspace.ru"
teacher_email = f"teacher{stamp}@eduspace.ru"
admin_email = f"admin{stamp}@eduspace.ru"

r = call("POST", f"{USER}/user/signup",
         {"email": student_email, "password": "123456",
          "display_name": "Заманов И. А.", "role": "student"},
         "регистрация студента", expect=201)
student_id = r.json()["user_id"]

call("POST", f"{USER}/user/signup",
     {"email": student_email, "password": "123456",
      "display_name": "Дубликат", "role": "student"},
     "A1: повторная регистрация того же e-mail", expect=409)
call("POST", f"{USER}/user/signup",
     {"email": "без-собаки", "password": "123456",
      "display_name": "Ошибка", "role": "student"},
     "A1: некорректный формат e-mail", expect=422)
call("POST", f"{USER}/user/signup",
     {"email": f"weak{stamp}@eduspace.ru", "password": "123",
      "display_name": "Слабый пароль", "role": "student"},
     "A1: пароль короче 6 символов", expect=422)

r = call("POST", f"{USER}/user/signup",
         {"email": teacher_email, "password": "123456",
          "display_name": "Насыров Р. В.", "role": "teacher"},
         "регистрация преподавателя", expect=201)
teacher_id = r.json()["user_id"]

r = call("POST", f"{USER}/user/signup",
         {"email": admin_email, "password": "123456",
          "display_name": "Администратор", "role": "admin"},
         "регистрация администратора", expect=201)
admin_id = r.json()["user_id"]

call("POST", f"{USER}/user/signin",
     {"email": student_email, "password": "123456"},
     "вход с верным паролем", expect=200)
call("POST", f"{USER}/user/signin",
     {"email": student_email, "password": "wrong"},
     "A1: неверный пароль", expect=401)
call("POST", f"{USER}/user/signin",
     {"email": "nobody@eduspace.ru", "password": "123456"},
     "A1: пользователь не найден", expect=404)
call("PUT", f"{USER}/user/edit/{student_id}",
     {"display_name": "Заманов Искандер"},
     "UC-02: изменение профиля", expect=200)
call("PUT", f"{USER}/user/edit/{student_id}",
     {"password": "123"},
     "A1: новый пароль слишком короткий", expect=422)
call("PUT", f"{USER}/user/roles/{teacher_id}?role=admin", None,
     "назначение роли администратора", expect=200)

head("2. COURSE SERVICE — каталог, карточка, запись (UC-01, UC-03, UC-07)")

r = call("POST", f"{COURSE}/course/new",
         {"owner_user_id": teacher_id, "title": "Python с нуля",
          "description": "Базовый курс по Python", "price_minor": 499000},
         "UC-07: создание платного курса", expect=201)
paid_course = r.json()["course_id"]

r = call("POST", f"{COURSE}/course/new",
         {"owner_user_id": teacher_id, "title": "Введение в веб",
          "description": "Бесплатный вводный курс", "price_minor": 0},
         "UC-07: создание бесплатного курса", expect=201)
free_course = r.json()["course_id"]

call("POST", f"{COURSE}/course/new",
     {"owner_user_id": teacher_id, "title": "   ", "price_minor": 1000},
     "A1: не заполнено название курса", expect=422)

call("GET", f"{COURSE}/course/", None,
     "UC-01: каталог до публикации (пусто — курсы в статусе draft)", expect=200)
call("PUT", f"{COURSE}/course/publish/{paid_course}", None,
     "UC-10: модерация — публикация курса", expect=200)
call("PUT", f"{COURSE}/course/publish/{free_course}", None,
     "UC-10: модерация — публикация второго курса", expect=200)
call("GET", f"{COURSE}/course/", None,
     "UC-01: каталог после публикации", expect=200)
call("GET", f"{COURSE}/course/?search=Python", None,
     "UC-01: поиск по названию", expect=200)
call("GET", f"{COURSE}/course/?search=Kotlin", None,
     "A1: курсы не найдены", expect=200)
call("GET", f"{COURSE}/course/{paid_course}", None,
     "карточка курса (extend)", expect=200)
call("GET", f"{COURSE}/course/9999", None,
     "A1: курс не найден", expect=404)

call("POST", f"{COURSE}/course/{paid_course}/module?title=Модуль 1. Основы&position=1",
     None, "добавление модуля курса", expect=200)

r = call("POST", f"{COURSE}/course/enroll",
         {"course_id": free_course, "user_id": student_id},
         "UC-03: запись на бесплатный курс", expect=201)
free_enrollment = r.json()["enrollment_id"]

call("POST", f"{COURSE}/course/enroll",
     {"course_id": free_course, "user_id": student_id},
     "A1: повторная запись на тот же курс", expect=409)

r = call("POST", f"{COURSE}/course/enroll",
         {"course_id": paid_course, "user_id": student_id},
         "UC-03 → include UC-04: запись на платный курс с оплатой", expect=201)
paid_enrollment = r.json()["enrollment_id"]

call("PUT", f"{COURSE}/course/enroll/{paid_enrollment}/activate", None,
     "событие PaymentSucceeded: активация записи", expect=200)

head("3. WEBINAR SERVICE — расписание, регистрация, участие (UC-05, UC-08)")

r = call("POST", f"{WEBINAR}/webinar/new",
         {"course_id": paid_course, "host_user_id": teacher_id,
          "title": "Вебинар: первые шаги в Python",
          "starts_at": "2026-11-20T18:00:00", "ends_at": "2026-11-20T19:30:00",
          "capacity": 2},
         "создание вебинара с лимитом 2 места", expect=201)
webinar_id = r.json()["webinar_id"]

call("POST", f"{WEBINAR}/webinar/new",
     {"course_id": paid_course, "host_user_id": teacher_id, "title": "  ",
      "starts_at": "2026-11-21T10:00:00"},
     "A1: не заполнено название вебинара", expect=422)
call("GET", f"{WEBINAR}/webinar/", None, "просмотр расписания", expect=200)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/register",
     {"user_id": student_id}, "регистрация студента на вебинар", expect=200)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/register",
     {"user_id": student_id}, "A1: повторная регистрация (дубликат не создаётся)",
     expect=200)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/register",
     {"user_id": teacher_id}, "регистрация второго участника", expect=200)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/register",
     {"user_id": admin_id}, "A1: свободных мест нет", expect=409)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/join",
     {"user_id": student_id}, "A1: участие до запуска трансляции", expect=409)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/start", None,
     "UC-08: запуск трансляции", expect=200)
r = call("POST", f"{WEBINAR}/webinar/{webinar_id}/join",
         {"user_id": student_id},
         "UC-05: участие включает регистрацию (include)", expect=200)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/join",
     {"user_id": admin_id}, "A1: участие без регистрации", expect=403)
call("POST", f"{WEBINAR}/webinar/{webinar_id}/finish", None,
     "завершение вебинара", expect=200)

head("4. PAYMENT SERVICE — оплата, отказ, возврат (UC-04)")

call("POST", f"{PAYMENT}/payment/create",
     {"user_id": student_id, "order_id": "order-manual-1",
      "amount_minor": 499000, "card_number": "4000 0000 0000 0002"},
     "A1: платёж отклонён провайдером", expect=402)

r = call("POST", f"{PAYMENT}/payment/create",
         {"user_id": student_id, "order_id": "order-manual-2",
          "amount_minor": 499000, "card_number": "4276 5000 1234 5678"},
         "успешная оплата тестовой картой", expect=201)
payment_id = r.json()["payment_id"]

call("POST", f"{PAYMENT}/payment/create",
     {"user_id": student_id, "order_id": "order-manual-2",
      "amount_minor": 499000, "card_number": "4276 5000 1234 5678"},
     "идемпотентность: повтор того же заказа", expect=201)
call("GET", f"{PAYMENT}/payment/history/{student_id}", None,
     "история платежей студента", expect=200)
call("POST", f"{PAYMENT}/payment/refund",
     {"payment_id": payment_id, "reason": "Отмена записи"},
     "оформление возврата (include: возврат у провайдера)", expect=201)
call("POST", f"{PAYMENT}/payment/refund",
     {"payment_id": payment_id, "reason": "Повторно"},
     "A1: повторный возврат по тому же платежу", expect=409)

head("5. PROGRESS SERVICE — уроки, задания, тесты, статистика (UC-06, UC-09)")

call("POST", f"{PROGRESS}/progress/lesson/complete",
     {"user_id": student_id, "course_id": paid_course,
      "lesson_id": 1, "total_lessons": 4},
     "UC-06: завершение урока (include: отметка урока)", expect=200)
call("POST", f"{PROGRESS}/progress/lesson/complete",
     {"user_id": student_id, "course_id": paid_course,
      "lesson_id": 2, "total_lessons": 4},
     "завершение второго урока", expect=200)
call("POST", f"{PROGRESS}/progress/lesson/complete",
     {"user_id": student_id, "course_id": paid_course,
      "lesson_id": 2, "total_lessons": 4},
     "A1: повторное завершение того же урока", expect=200)
call("GET", f"{PROGRESS}/progress/{student_id}/{paid_course}", None,
     "просмотр прогресса", expect=200)

r = call("POST", f"{PROGRESS}/progress/assignment/submit",
         {"user_id": student_id, "course_id": paid_course,
          "lesson_id": 3, "answer_text": "Ответ на задание 3"},
         "сдача задания", expect=201)
assignment_id = r.json()["assignment_id"]
call("POST", f"{PROGRESS}/progress/assignment/submit",
     {"user_id": student_id, "course_id": paid_course, "lesson_id": 4,
      "file_url": "huge_archive.zip"},
     "A1: файл превышает лимит 10 МБ", expect=413)
call("GET", f"{PROGRESS}/progress/assignments/{paid_course}", None,
     "список сданных работ для преподавателя", expect=200)
call("PUT", f"{PROGRESS}/progress/assignment/{assignment_id}/check",
     {"grade": 90, "comment": "Хорошая работа"},
     "UC-09: проверка задания преподавателем (extend)", expect=200)
call("PUT", f"{PROGRESS}/progress/assignment/{assignment_id}/check",
     {"grade": 150, "comment": "Некорректная оценка"},
     "A1: оценка вне диапазона 0–100", expect=422)
call("POST", f"{PROGRESS}/progress/quiz/result",
     {"user_id": student_id, "course_id": paid_course,
      "score": 85, "passed": True},
     "сохранение результата теста", expect=200)
call("GET", f"{PROGRESS}/progress/stats/{paid_course}", None,
     "UC-10: сводная статистика по курсу", expect=200)

head("ИТОГ")
lines.append("Сценарий выполнен полностью: 5 сервисов, все основные и "
             "альтернативные ветки.")

with open("scenario_log.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\nжурнал сохранён: scenario_log.txt")
