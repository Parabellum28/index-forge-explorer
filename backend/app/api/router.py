from fastapi import APIRouter

from app.api.routes import documents, embeddings, health, search

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(documents.router)
api_router.include_router(embeddings.router)
api_router.include_router(search.router)
