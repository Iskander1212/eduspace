from pathlib import Path
from sqlmodel import SQLModel, Session, create_engine
from models.users import User, UserRole

BASE_DIR = Path(__file__).resolve().parent.parent
engine_url = create_engine(
    f"sqlite:///{BASE_DIR / 'eduspace_users.db'}",
    echo=True,
    connect_args={"check_same_thread": False},
)

def conn():
    SQLModel.metadata.create_all(engine_url)

def get_session():
    with Session(engine_url) as session:
        yield session
