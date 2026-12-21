from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import endpoints , auth , support , subscriptions , profile
import os
from data.database_models import engine , Base

app = FastAPI()

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET" , "POST" , 'DELETE'],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(endpoints.router)
app.include_router(auth.router)
app.include_router(support.router)
app.include_router(subscriptions.router)
app.include_router(profile.router)