from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from .db import create_pool

from .assistant import router as assistant_router
from .family import router as family_router
from .tasks import router as tasks_router
from .today import router as today_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await create_pool()
    yield
    await app.state.pool.close()


app = FastAPI(title="CareCircle Lite", lifespan=lifespan)


@app.get("/health")
async def health(request: Request):
    await request.app.state.pool.fetchval("SELECT 1")
    return {"status": "ok"}

app.include_router(tasks_router)
app.include_router(today_router)
app.include_router(family_router)
app.include_router(assistant_router)