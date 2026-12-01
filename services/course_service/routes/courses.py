from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from database.connection import get_session
from models.courses import Course, CourseModule, Lesson, Enrollment, CourseUpdate, EnrollRequest

course_router = APIRouter(tags=["Course Service"])

@course_router.post("/new", status_code=201)
async def create_course(new_course: Course, session=Depends(get_session)) -> dict:
    session.add(new_course)
    session.commit()
    session.refresh(new_course)
    return {"message": "Курс создан и отправлен на модерацию (UC-07)!", "course_id": new_course.course_id}

@course_router.get("/", response_model=List[Course])
async def retrieve_catalog(q: Optional[str] = None, session=Depends(get_session)) -> List[Course]:
    courses = session.exec(select(Course)).all()
    if q:
        courses = [c for c in courses if q.lower() in c.title.lower()]
    return courses

@course_router.get("/{course_id}")
async def retrieve_course(course_id: int, session=Depends(get_session)) -> dict:
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс с таким ID не найден.")
    modules = session.exec(select(CourseModule).where(CourseModule.course_id == course_id)).all()
    return {"course": course, "modules": modules}

@course_router.put("/edit/{course_id}", response_model=Course)
async def update_course(course_id: int, new_data: CourseUpdate, session=Depends(get_session)) -> Course:
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс с таким ID не найден.")
    for key, value in new_data.model_dump(exclude_unset=True).items():
        setattr(course, key, value)
    session.add(course)
    session.commit()
    session.refresh(course)
    return course

@course_router.post("/{course_id}/modules", status_code=201)
async def add_module(course_id: int, module: CourseModule, session=Depends(get_session)) -> CourseModule:
    if not session.get(Course, course_id):
        raise HTTPException(status_code=404, detail="Курс с таким ID не найден.")
    module.course_id = course_id
    session.add(module)
    session.commit()
    session.refresh(module)
    return module

@course_router.post("/{course_id}/enroll", status_code=201)
async def enroll_student(course_id: int, req: EnrollRequest, session=Depends(get_session)) -> dict:
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс с таким ID не найден.")
    existing = session.exec(
        select(Enrollment).where(Enrollment.course_id == course_id, Enrollment.user_id == req.user_id)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Студент уже записан на этот курс.")
    st = "pending_payment" if course.price_minor > 0 else "active"
    enr = Enrollment(course_id=course_id, user_id=req.user_id, status=st)
    session.add(enr)
    session.commit()
    session.refresh(enr)
    return {"message": "Запись на курс оформлена (UC-03)!", "enrollment_id": enr.enrollment_id, "status": enr.status}

@course_router.delete("/delete/{course_id}")
async def delete_course(course_id: int, session=Depends(get_session)) -> dict:
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс с таким ID не найден.")
    session.delete(course)
    session.commit()
    return {"message": "Курс успешно удалён из базы Course Service."}
