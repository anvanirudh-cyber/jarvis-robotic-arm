
import os
import secrets
import threading
import json
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.config import LLM_BACKEND
from src.runtime import build_brain
from src.integrations.gmail_oauth import begin_authorization, status as gmail_status

app = FastAPI(title="JARVIS API")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CHAT_UI_FILE = STATIC_DIR / "index.html"
PIPER_MODEL = BASE_DIR.parent / "models" / "piper" / "en_GB-alan-medium.onnx"
PIPER_MODEL_DIR = PIPER_MODEL.parent

trusted_tailnet_user = os.environ.get("JARVIS_TAILSCALE_USER", "").strip().casefold()
if not trusted_tailnet_user:
    raise RuntimeError(
        "JARVIS_TAILSCALE_USER is not set. Start JARVIS from the Mac app while Tailscale is connected."
    )

brain = build_brain()
brain_lock = threading.Lock()

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
# The native iPhone app downloads this voice model and synthesizes speech on-device.
# The Mac only serves the model file; it does not perform speech synthesis.
if PIPER_MODEL_DIR.is_dir():
    app.mount("/piper-models", StaticFiles(directory=PIPER_MODEL_DIR), name="piper-models")


class MessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class MessageResponse(BaseModel):
    response: str
    response_time_ms: float | int | None = None


def require_tailnet_user(
    tailscale_user_login: str | None = Header(default=None, alias="Tailscale-User-Login"),
):
    identity = (tailscale_user_login or "").strip().casefold()
    if not identity or not secrets.compare_digest(identity, trusted_tailnet_user):
        raise HTTPException(
            status_code=401,
            detail="This Tailscale user is not authorized to use JARVIS.",
        )


@app.get("/", include_in_schema=False)
def chat_interface():
    return FileResponse(CHAT_UI_FILE)


@app.get("/integrations/gmail/status")
def gmail_connection_status(_: None = Depends(require_tailnet_user)):
    return gmail_status()


@app.post("/integrations/gmail/connect")
def gmail_connect(_: None = Depends(require_tailnet_user)):
    return begin_authorization()


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "JARVIS"}


@app.get("/auth-check")
def auth_check(_: None = Depends(require_tailnet_user)):
    """Verify the requester's Tailscale identity without starting a chat request."""
    return {"authorized": True, "service": "JARVIS", "backend": LLM_BACKEND}


@app.post("/chat", response_model=MessageResponse)
def chat(
    request: MessageRequest,
    _: None = Depends(require_tailnet_user),
):
    message = request.message.strip()
    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty or whitespace.",
        )

    try:
        with brain_lock:
            result = brain.think(message)
        return MessageResponse(
            response=result.text,
            response_time_ms=result.metadata.get("response_time_ms"),
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="JARVIS could not process the message.",
        )


@app.post("/chat/stream")
def chat_stream(
    request: MessageRequest,
    _: None = Depends(require_tailnet_user),
):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message cannot be empty or whitespace.")

    def events():
        try:
            with brain_lock:
                for sentence in brain.stream_reply(message):
                    yield f"event: sentence\ndata: {json.dumps({'text': sentence})}\n\n"
                yield "event: done\ndata: {}\n\n"
        except Exception:
            yield f"event: error\ndata: {json.dumps({'error': 'JARVIS could not process the message.'})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
