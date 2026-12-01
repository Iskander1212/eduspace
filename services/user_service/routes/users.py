import hashlib
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from database.connection import get_session
from models.users import User, UserRole, UserCreate, UserSignIn, UserUpdate, utc_now_iso

user_router = APIRouter(tags=["User Service"])

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

@user_router.post("/signup", status_code=201)
async def register_user(data: UserCreate, session=Depends(get_session)) -> dict:
    if session.exec(select(User).where(User.email == data.email)).first():
        raise HTTPException(status_code=409, detail="Email уже зарегистрирован.")
    user = User(email=data.email, password_hash=hash_pw(data.password), display_name=data.display_name)
    session.add(user)
    session.commit()
    session.refresh(user)
    session.add(UserRole(user_id=user.user_id, role_code=data.role_code))
    session.commit()
    return {"message": "Пользователь создан в User Service!", "user_id": user.user_id, "role": data.role_code}

@user_router.post("/signin")
async def sign_in_user(data: UserSignIn, session=Depends(get_session)) -> dict:
    user = session.exec(select(User).where(User.email == data.email)).first()
    if not user or user.password_hash != hash_pw(data.password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль.")
    roles = session.exec(select(UserRole).where(UserRole.user_id == user.user_id)).all()
    return {"message": "Вход выполнен!", "user_id": user.user_id, "roles": [r.role_code for r in roles]}

@user_router.get("/", response_model=List[User])
async def retrieve_all_users(session=Depends(get_session)) -> List[User]:
    return session.exec(select(User)).all()

@user_router.get("/{user_id}")
async def retrieve_user(user_id: int, session=Depends(get_session)) -> dict:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    roles = session.exec(select(UserRole).where(UserRole.user_id == user_id)).all()
    return {"user": user, "roles": [r.role_code for r in roles]}

@user_router.put("/edit/{user_id}")
async def update_user(user_id: int, new_data: UserUpdate, session=Depends(get_session)) -> dict:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    if new_data.new_password:
        if not new_data.old_password or user.password_hash != hash_pw(new_data.old_password):
            raise HTTPException(status_code=400, detail="Неверный старый пароль.")
        user.password_hash = hash_pw(new_data.new_password)
    if new_data.display_name is not None:
        user.display_name = new_data.display_name
    if new_data.email is not None:
        user.email = new_data.email
    user.updated_at = utc_now_iso()
    session.add(user)
    session.commit()
    return {"message": "Аккаунт обновлён (UC-02).", "user_id": user.user_id}

@user_router.delete("/delete/{user_id}")
async def delete_user(user_id: int, session=Depends(get_session)) -> dict:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    for r in session.exec(select(UserRole).where(UserRole.user_id == user_id)).all():
        session.delete(r)
    session.delete(user)
    session.commit()
    return {"message": "Пользователь удалён из базы User Service."}
