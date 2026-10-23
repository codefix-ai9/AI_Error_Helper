from fastapi import APIRouter
from pydantic import BaseModel
from backend.app.models.envelope import Envelope
from backend.app.core.config import settings

router = APIRouter(tags=["health"])

class HealthStatus(BaseModel):
    status: str
    version: str
    ai_provider: str
    ai_configured: bool
    db_ok: bool

@router.get("/health", response_model=Envelope[HealthStatus])
def get_health():
    provider = settings.LLM_PROVIDER
    if provider == "disabled":
        configured = False
    elif provider == "mock":
        configured = True
    else:
        configured = bool(settings.LLM_API_KEY)

    return Envelope(
        success=True,
        data=HealthStatus(
            status="ok",
            version="1.0.0",
            ai_provider=provider,
            ai_configured=configured,
            db_ok=True
        )
    )
