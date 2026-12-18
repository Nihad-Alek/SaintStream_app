from fastapi import APIRouter , HTTPException , Depends
from pydantic import BaseModel , EmailStr , Field
from data.database_models import get_db , ContactMessages
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .dependencies import get_current_user_id

class ContactSupportSchema(BaseModel):
    firstName: str
    lastName: str
    email: EmailStr
    phoneCountryCode: str
    phoneNumber: str
    message: str = Field(min_length=20)

router = APIRouter(prefix='/api/support' , dependencies=[Depends(get_current_user_id)])

@router.post('/contact')
def contact(user: ContactSupportSchema , db: Session = Depends(get_db)):
    if not user.firstName:
        raise HTTPException(status_code=400 , detail='First name is required')
    if not user.lastName:
        raise HTTPException(status_code=400 , detail='Last name is required')
    if not user.phoneCountryCode:
        raise HTTPException(status_code=400 , detail='Phone country code is required')
    if not user.phoneNumber:
        raise HTTPException(status_code=400 , detail='Phone number is required')
    try:
        value = int(user.phoneNumber)
    except ValueError:
        raise HTTPException(status_code=400 , detail='Phone number must contain only digits')
    if not user.message:
        raise HTTPException(status_code=400 , detail='Message is required')
    
    new_user = ContactMessages(
        first_name = user.firstName,
        last_name = user.lastName,
        email = user.email,
        phone_country_code = user.phoneCountryCode,
        phone_number = user.phoneNumber,
        message = user.message,
    )

    db.add(new_user)

    try:
        db.flush()

    except IntegrityError as e:
        db.rollback()

        error = str(e.orig)

        if 'UNIQUE constraint failed' in error:
            raise HTTPException(
                status_code=409,
                detail='This contact data already exists'
            )

        elif 'CHECK constraint failed' in error:
            raise HTTPException(
                status_code=422,
                detail='Phone country code does not meet the requirements'
            )

        elif 'NOT NULL constraint failed' in error:
            raise HTTPException(
                status_code=422,
                detail='A required field is missing'
            )

        raise HTTPException(
            status_code=400,
            detail='Database integrity error'
        )
        
    db.commit()
    db.refresh(new_user)

    return {
        'success': True,
        'message': 'Your message has been sent successfully',
        'data': {
            'id': new_user.id,
            'created_at': new_user.created_at
        }
    }