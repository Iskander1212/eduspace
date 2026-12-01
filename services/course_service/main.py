import os, sys
from contextlib import asynccontextmanager
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
import uvicorn
from database.connection import conn
from routes.courses import course_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield

app = FastAPI(title="EduSpace — Course Service", version="1.0.0", lifespan=lifespan)
app.include_router(course_router, prefix="/courses")

@app.get("/")
async def home():
    return RedirectResponse(url="/docs")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8002, reload=True, app_dir=os.path.dirname(os.path.abspath(__file__)))
