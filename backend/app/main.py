"""
SESHAT — FastAPI Application
Point d'entrée de l'API backend.

Lance avec : uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router

app = FastAPI(
    title="SESHAT",
    description="Agentic AI Governance Scanner — Évaluation de la posture de sécurité IA",
    version="1.0.0",
)

# CORS — permet au frontend React (port 3000) de communiquer avec le backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
def root():
    return {
        "name": "SESHAT",
        "tagline": "Agentic AI Governance Scanner",
        "version": "1.0.0",
        "docs": "/docs",
    }
