import asyncio
from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn

from .routers import healthz_router, websocket_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动 TCP 服务器，监听本地端口（如 9000）
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(healthz_router)
app.include_router(websocket_router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)