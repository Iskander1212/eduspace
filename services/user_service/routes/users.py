"""Маршруты User Service: регистрация, вход, профиль, роли (UC-02)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select, Session

from services.user_service.database.connection import get_session
from services.user_service.models.users import (
    User, UserCreate, UserSignIn, UserUpdate, hash_password,
)

user_router = APIRouter(tags=["Users"])

VALID_ROLES = {"student", "teacher", "admin"}


@user_router.post("/signup", status_code=status.HTTP_201_CREATED)
async def sign_user_up(new_user: UserCreate,
                       session: Session = Depends(get_session)) -> dict:
    """Регистрация. Альтернативный сценарий A1: e-mail уже занят (409)."""
    if "@" not in new_user.email:
        raise HTTPException(status_code=422, detail="Некорректный формат e-mail.")
    if len(new_user.password) < 6:
        raise HTTPException(status_code=422,
                            detail="Пароль должен содержать не менее 6 символов.")
    exists = session.exec(select(User).where(User.email == new_user.email)).first()
    if exists:
        raise HTTPException(status_code=409, detail="Пользователь уже существует!")

    user = User(
        email=new_user.email,
        password_hash=hash_password(new_user.password),
        display_name=new_user.display_name,
        roles=[new_user.role if new_user.role in VALID_ROLES else "student"],
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"message": "Пользователь зарегистрирован!", "user_id": user.user_id}


@user_router.post("/signin")
async def sign_user_in(credentials: UserSignIn,
                       session: Session = Depends(get_session)) -> dict:
    """Вход. A1: неверный пароль (401)."""
    user = session.exec(select(User).where(User.email == credentials.email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    if user.status == "blocked":
        raise HTTPException(status_code=403, detail="Учётная запись заблокирована.")
    if user.password_hash != hash_password(credentials.password):
        raise HTTPException(status_code=401, detail="Неверный пароль!")
    return {"message": "Вход выполнен успешно!", "user_id": user.user_id,
            "roles": user.roles}


@user_router.get("/{user_id}", response_model=User)
async def retrieve_user(user_id: int,
                        session: Session = Depends(get_session)) -> User:
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    return user


@user_router.put("/edit/{user_id}", response_model=User)
async def update_user(user_id: int, new_data: UserUpdate,
                      session: Session = Depends(get_session)) -> User:
    """UC-02. A1: неверный старый пароль проверяется отдельным эндпоинтом /password."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    data = new_data.model_dump(exclude_unset=True, exclude_none=True)
    if "password" in data:
        if len(data["password"]) < 6:
            raise HTTPException(status_code=422,
                                detail="Пароль должен содержать не менее 6 символов.")
        user.password_hash = hash_password(data["password"])
    if "display_name" in data:
        user.display_name = data["display_name"]
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@user_router.put("/roles/{user_id}")
async def assign_role(user_id: int, role: str,
                      session: Session = Depends(get_session)) -> dict:
    """Управление ролями — доступно администратору."""
    if role not in VALID_ROLES:
        raise HTTPException(status_code=422, detail="Неизвестная роль.")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден.")
    if role not in user.roles:
        user.roles = user.roles + [role]
    session.add(user)
    session.commit()
    return {"message": "Роль назначена.", "roles": user.roles}
