"""Маршруты User Service (MongoDB): регистрация, вход, профиль, роли."""
import hashlib
from typing import List

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException

from services.user_service.database.connection import Database
from services.user_service.models.users import (
    RoleAssign, User, UserSignIn, UserSignUp, UserUpdate,
)

user_router = APIRouter(tags=["User Service (MongoDB)"])
user_database = Database(User)


def hash_pw(raw: str) -> str:
    """Учебный хеш пароля (SHA-256) — как в образце ПЗ №8."""
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@user_router.post("/signup", status_code=201)
async def register_user(payload: UserSignUp) -> dict:
    existing = await User.find_one(User.email == payload.email)
    if existing:
        raise HTTPException(status_code=409,
                            detail="Пользователь с таким email уже существует.")
    doc = User(
        email=payload.email,
        password_hash=hash_pw(payload.password),
        display_name=payload.display_name,
        roles=[payload.role_code],
    )
    await user_database.save(doc)
    return {"message": "Пользователь сохранён в MongoDB!",
            "user_id": str(doc.id), "roles": doc.roles}


@user_router.post("/signin")
async def login_user(payload: UserSignIn) -> dict:
    user = await User.find_one(User.email == payload.email)
    if not user or user.password_hash != hash_pw(payload.password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль.")
    return {"message": "Вход выполнен успешно!", "user_id": str(user.id),
            "roles": user.roles}


@user_router.get("/", response_model=List[User])
async def get_all_users() -> List[User]:
    return await user_database.get_all()


@user_router.get("/{id}", response_model=User)
async def get_user(id: PydanticObjectId) -> User:
    user = await user_database.get(id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден в MongoDB.")
    return user


@user_router.put("/edit/{id}", response_model=User)
async def update_user(id: PydanticObjectId, body: UserUpdate) -> User:
    user = await user_database.get(id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден в MongoDB.")
    updates = {}
    if body.display_name is not None:
        updates["display_name"] = body.display_name
    if body.status is not None:
        updates["status"] = body.status
    if body.new_password:
        if not body.old_password or hash_pw(body.old_password) != user.password_hash:
            raise HTTPException(status_code=400,
                                detail="Старый пароль введён неверно (A1).")
        updates["password_hash"] = hash_pw(body.new_password)
    if updates:
        await user.update({"$set": updates})
    return await user_database.get(id)


@user_router.put("/roles/{id}", response_model=User)
async def assign_role(id: PydanticObjectId, body: RoleAssign) -> User:
    """Назначение роли: роль добавляется в список roles документа."""
    user = await user_database.get(id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден в MongoDB.")
    if body.role_code not in user.roles:
        user.roles.append(body.role_code)
        await user.save()
    return user


@user_router.delete("/delete/{id}")
async def delete_user(id: PydanticObjectId) -> dict:
    if not await user_database.delete(id):
        raise HTTPException(status_code=404, detail="Пользователь не найден в MongoDB.")
    return {"message": "Пользователь успешно удалён из MongoDB."}
