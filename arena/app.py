from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from arena.db import init_db
from arena.routes import tasks, arena, pipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Coding Agent Arena", version="0.1.0", lifespan=lifespan)

app.include_router(tasks.router)
app.include_router(arena.router)
app.include_router(pipeline.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def index():
    return FileResponse("static/index.html")
