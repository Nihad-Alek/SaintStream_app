from fastapi import APIRouter , HTTPException , Depends
from sqlalchemy .orm import Session
from sqlalchemy import select
from data.database_models import get_db

router = APIRouter(prefix='/api/auth')

@router.post('/register')
def register():
    pass