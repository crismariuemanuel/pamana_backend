import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes.admin import router as admin_router
from .api.routes.auth import router as auth_router
from .api.routes.home import router as home_router
from .api.routes.causes import router as causes_router
from .api.routes.me import router as me_router
from .core.database import Base, engine

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

# Get configuration from environment variables
app_title = os.getenv("APP_TITLE", "Pomana Backend")
app_version = os.getenv("APP_VERSION", "0.1.0")
cors_origins_env = os.getenv("CORS_ORIGINS", "*")
if cors_origins_env == "*":
    cors_origins = ["*"]
else:
    cors_origins = [origin.strip() for origin in cors_origins_env.split(",")]

app = FastAPI(title=app_title, version=app_version)

# Configure CORS from environment variables
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(home_router)
app.include_router(causes_router)
app.include_router(admin_router)
app.include_router(me_router)


@app.on_event("startup")
async def startup_event():
    """Create database tables on startup."""
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        print("   Server will continue, but database operations may fail")
