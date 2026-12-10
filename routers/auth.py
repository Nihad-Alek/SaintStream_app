from dotenv import load_dotenv
load_dotenv()

from fastapi import APIRouter , HTTPException , Depends , status
from sqlalchemy .orm import Session
from sqlalchemy .exc import IntegrityError
from data.database_models import get_db , Users , RefreshToken
from pydantic import BaseModel , EmailStr , Field , ConfigDict , StringConstraints
from datetime import datetime
from pwdlib import PasswordHash
from typing import Annotated
import os
import jwt 
from datetime import datetime , timezone , timedelta
import secrets
import hashlib

router = APIRouter(prefix='/api/auth')

SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITM = os.getenv('ALGORITM')

class UserCreateSchema(BaseModel):

    username: Annotated[str , StringConstraints(strip_whitespace=True , min_length=3 , max_length=20)]
    email: EmailStr
    password: str = Field(min_length=8 , max_length=20)

class LoginSchema(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8 , max_length=20)

class UserResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime

class UserDataSchema(BaseModel):
    user: UserResponseSchema

class AuthResponseSchema(BaseModel):
    success: bool
    message: str
    data: UserDataSchema
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'

password_hasher = PasswordHash.recommended()

def create_token(user: Users , db: Session):
    now = datetime.now(timezone.utc)
    access_token = jwt.encode(
        {'sub': str(user.id) , 'exp': now + timedelta(minutes=15)},
        SECRET_KEY,
        ALGORITM
    )
    refresh_token = secrets.token_urlsafe(48)
    expires_at = now + timedelta(days=30)
    db.add(RefreshToken(
        user_id=user.id,
        token=hashlib.sha256(refresh_token.encode()).hexdigest(),
        expires_at=expires_at.replace(tzinfo=None)
    ))
    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'bearer',
        'expires_at': expires_at,
    }

@router.post('/register' , response_model=AuthResponseSchema , status_code=status.HTTP_201_CREATED)
def register(user: UserCreateSchema , db: Session = Depends(get_db)):
    if db.query(Users).filter(Users.email == user.email).first():
        raise HTTPException(status_code=409 , detail='Email already is use')
    if db.query(Users).filter(Users.username == user.username).first():
        raise HTTPException(status_code=409 , detail='Username already is use')
    
    new_user = Users(
        username = user.username,
        email = user.email,
        password_hash = password_hasher.hash(user.password)
    )
    db.add(new_user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409 , detail='Email or username already in use')

    token = create_token(new_user , db)
    db.commit()

    return {
        'success': True,
        'message': "Registration successful",
        'data': {
            'user': new_user
        },
        **token
    }

@router.post('/login' , response_model=AuthResponseSchema)
def login(data: LoginSchema , db: Session = Depends(get_db)):
    user = db.query(Users).filter(Users.email == data.email).first()

    if not data.email:
        raise HTTPException(status_code=400 , detail='Email place is empty')
    if not data.password:
        raise HTTPException(status_code=400 , detail='Password place is empty')
    if not user or not password_hasher.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Invalid email or password')
    if not user.is_active:
        raise HTTPException(status_code=403 , detail='Account is deactivated')
    
    token = create_token(user , db)
    
    return {
        'success': True,
        'message': 'Login successful',
        'data': {'user': user},
        **token
    }