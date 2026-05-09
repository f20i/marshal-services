import os
import asyncio
import websockets
from fastapi import APIRouter, Request, WebSocket, Depends, Query, WebSocketDisconnect
from marshal_data import DeviceDataService
from marshal_database import make_engine, make_session_factory

engine = make_engine(os.getenv("DATABASE_URL"))
session_factory = make_session_factory(engine)

router = APIRouter()

@router.websocket("/websockify")
async def proxy_vnc_ws(
    websocket: WebSocket,
    device_id: str = Query(...),
) -> None:
    await websocket.accept()

    session = session_factory()
    device_data_service = DeviceDataService()

    device = await asyncio.to_thread(device_data_service.get_device_by_id, session, device_id)
    session.close()

    if device is None:
        await websocket.close(code=1008, reason="Device not found")
        return

    job_id = device.meta.get("job_id", None)
    namespace = device.meta.get("namespace", None)

    target_url = f"ws://{job_id}.{namespace}.svc.cluster.local:6080/websockify"
    # target_url = f"ws://192.168.5.192:30169/websockify"

    async with websockets.connect(target_url) as target_ws:
        async def client_to_upstream() -> None:
            try:
                while True:
                    msg = await websocket.receive()
                    if msg["type"] == "websocket.disconnect":
                        break
                    if msg["type"] != "websocket.receive":
                        continue    
                    if "bytes" in msg and msg.get("bytes") is not None:
                        await target_ws.send(msg["bytes"])
                    elif "text" in msg and msg.get("text") is not None:
                        await target_ws.send(msg["text"])
            except WebSocketDisconnect:
                pass

        async def upstream_to_client() -> None:
            async for message in target_ws:
                if isinstance(message, bytes):
                    await websocket.send_bytes(message)
                else:
                    await websocket.send_text(message)

        client_task = asyncio.create_task(client_to_upstream())
        upstream_task = asyncio.create_task(upstream_to_client())
        try:
            _, pending = await asyncio.wait(
                (client_task, upstream_task),
                return_when=asyncio.FIRST_COMPLETED,
            )
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
        finally:
            for t in (client_task, upstream_task):
                if not t.done():
                    t.cancel()
