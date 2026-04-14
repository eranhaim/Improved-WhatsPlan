import asyncio
import logging
import os

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from services import session_manager

logger = logging.getLogger(__name__)

router = APIRouter()

_templates_dir = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=_templates_dir)


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    sessions = session_manager.get_all_sessions()
    return templates.TemplateResponse(
        "dashboard.html", {"request": request, "sessions": sessions}
    )


@router.get("/connect", response_class=HTMLResponse)
async def connect_page(request: Request):
    return templates.TemplateResponse("connect.html", {"request": request})


@router.post("/api/connect")
async def api_connect():
    session_id = session_manager.create_session()
    return {"session_id": session_id}


@router.get("/api/sessions")
async def api_sessions():
    sessions = session_manager.get_all_sessions()
    return {"sessions": sessions}


@router.post("/api/sessions/{user_id}/disconnect")
async def api_disconnect(user_id: str):
    ok = session_manager.disconnect_session(user_id)
    return {"success": ok}


@router.websocket("/ws/qr/{session_id}")
async def ws_qr(websocket: WebSocket, session_id: str):
    await websocket.accept()
    q = session_manager.get_qr_queue(session_id)
    if q is None:
        await websocket.send_json({"type": "error", "data": "Unknown session"})
        await websocket.close()
        return

    loop = asyncio.get_event_loop()
    try:
        while True:
            try:
                data = await asyncio.wait_for(
                    loop.run_in_executor(None, q.get, True, 120), timeout=125
                )
            except (asyncio.TimeoutError, Exception):
                await websocket.send_json({"type": "timeout"})
                break

            if data == "CONNECTED":
                await websocket.send_json({"type": "connected"})
                break
            elif data == "ERROR":
                await websocket.send_json({"type": "error", "data": "Connection failed"})
                break
            else:
                await websocket.send_json({"type": "qr", "data": data})
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected for session %s", session_id)
    finally:
        session_manager.cleanup_qr_queue(session_id)
