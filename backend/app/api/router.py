"""Main API router aggregating all route modules."""

from fastapi import APIRouter

from app.api.routes import health, upload, operations, aggregates, chat, files

api_router = APIRouter()

# Include route modules
api_router.include_router(health.router, tags=["health"])
api_router.include_router(upload.router, prefix="/upload", tags=["upload"])
api_router.include_router(operations.router)
api_router.include_router(aggregates.router)
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(files.router, prefix="/files", tags=["files"])

