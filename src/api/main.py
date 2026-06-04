from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import (
    aggregates,
    aircraft,
    analytics,
    audit,
    auth,
    ai_explanations,
    failures,
    flights,
    llm,
    maintenance,
    operations,
    predictions,
    system,
    tasks,
)
from src.core.config import settings


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(aircraft.router, prefix=f"{settings.api_prefix}/aircraft", tags=["aircraft"])
app.include_router(auth.router, prefix=f"{settings.api_prefix}/auth", tags=["auth"])
app.include_router(aggregates.router, prefix=f"{settings.api_prefix}/aggregates", tags=["aggregates"])
app.include_router(analytics.router, prefix=f"{settings.api_prefix}/analytics", tags=["analytics"])
app.include_router(audit.router, prefix=f"{settings.api_prefix}/audit", tags=["audit"])
app.include_router(ai_explanations.router, prefix=f"{settings.api_prefix}/ai-explanations", tags=["ai-explanations"])
app.include_router(failures.router, prefix=f"{settings.api_prefix}/failures", tags=["failures"])
app.include_router(maintenance.router, prefix=f"{settings.api_prefix}/maintenance", tags=["maintenance"])
app.include_router(flights.router, prefix=f"{settings.api_prefix}/flights", tags=["flights"])
app.include_router(llm.router, prefix=f"{settings.api_prefix}/llm", tags=["llm"])
app.include_router(predictions.router, prefix=f"{settings.api_prefix}/predictions", tags=["predictions"])
app.include_router(operations.router, prefix=f"{settings.api_prefix}/operations", tags=["operations"])
app.include_router(system.router, prefix=f"{settings.api_prefix}/system", tags=["system"])
app.include_router(tasks.router, prefix=f"{settings.api_prefix}/tasks", tags=["tasks"])


@app.get("/")
def read_root() -> dict[str, str]:
    return {
        "message": "Intelligent Aircraft Monitoring System API",
        "version": settings.app_version,
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
