from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import (
    achievements,
    auth,
    career_preferences,
    career_roles,
    certifications,
    evidence,
    github,
    integrations,
    profile,
    projects,
    roadmap,
    skill_gap,
    skills,
)
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    openapi_url="/openapi.json",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(profile.router, prefix=settings.API_PREFIX)
app.include_router(skills.router, prefix=settings.API_PREFIX)
app.include_router(projects.router, prefix=settings.API_PREFIX)
app.include_router(certifications.router, prefix=settings.API_PREFIX)
app.include_router(achievements.router, prefix=settings.API_PREFIX)
app.include_router(career_preferences.router, prefix=settings.API_PREFIX)
app.include_router(evidence.router, prefix=settings.API_PREFIX)
app.include_router(integrations.router, prefix=settings.API_PREFIX)
app.include_router(career_roles.router, prefix=settings.API_PREFIX)
app.include_router(skill_gap.router, prefix=settings.API_PREFIX)
app.include_router(roadmap.router, prefix=settings.API_PREFIX)
app.include_router(github.router, prefix=settings.API_PREFIX)


@app.get("/")
def root():
    return {
        "application": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "running",
        "docs_url": "/docs",
    }


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {"status": "ok", "phase": "Phase 1 - Student Intelligence Profile (M1)"}
