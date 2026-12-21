from dotenv import load_dotenv
load_dotenv()

from fastapi import Request , HTTPException , Depends
from fastapi.security import HTTPBearer
import jwt
import os

bearer_scheme = HTTPBearer(auto_error=False)

SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM')

def get_current_user_id(request: Request, _ = Depends(bearer_scheme)) -> int:
    header = request.headers.get('Authorization')
    if not header:
        raise HTTPException(status_code=401 , detail='No token provided')
    
    parts = header.split()
    if len(parts) != 2 or parts[0] != 'Bearer':
        raise HTTPException(status_code=401, detail='Invalid token format')
    
    try:
        payload = jwt.decode(
            parts[1],
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={'require' : ['exp' , 'sub']}
        )
        return int(payload['sub'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token expired')
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail='Invalid token')