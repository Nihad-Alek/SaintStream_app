from fastapi import APIRouter , HTTPException , Depends
from .dependencies import get_current_user_id
from data.database_models import get_db , PricingPlans , UserSubscriptions , Users
from sqlalchemy.orm import Session
from sqlalchemy import select

router = APIRouter(prefix='/api/users' , dependencies=[Depends(get_current_user_id)])

@router.get('/profile')
def profile(current_user: int = Depends(get_current_user_id) , db: Session = Depends(get_db)):
    user = db.get(Users, current_user)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    
    stmt = (
        select(UserSubscriptions , PricingPlans)
        .outerjoin(PricingPlans , UserSubscriptions.plan_id == PricingPlans.id)
        .where(UserSubscriptions.id == current_user)
        .order_by(UserSubscriptions.id.desc())
        .limit(1)
    )

    row = db.execute(stmt).first()

    sub , plan = row

    price = (plan.price_yearly if plan.billing_cycle == 'yearly' else plan.price_monthly)

    return {
        'success': True,
        'data': {
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'created_at': user.created_at,
            },
            'subscription': {
                'id': sub.id,
                'billing_cycle': sub.billing_cycle,
                'is_trial': sub.is_trial,
                'status': sub.status,
                'started_at': sub.started_at,
                'expires_at': sub.expires_at
            },
            'plan': {
                'id': plan.id,
                'name': plan.name,
                'price': price        
            }
        }
    }