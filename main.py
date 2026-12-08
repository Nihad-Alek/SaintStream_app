from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import endpoints , auth
import os

app = FastAPI()

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(endpoints.router)
app.include_router(auth.router)