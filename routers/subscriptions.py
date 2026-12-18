from fastapi import APIRouter , HTTPException , Depends
from .dependencies import get_current_user_id
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from data.database_models import get_db , PricingPlans , UserSubscriptions
from datetime import timedelta , timezone , datetime

router = APIRouter(prefix='/api/subscriptions' , dependencies=[Depends(get_current_user_id)])

class PlansQuerySchema(BaseModel):
    billing: str

class SubscribeRequsetSchema(BaseModel):
    planId: int
    billingCycle: str
    isTrial: bool

@router.get('/plans')
def plnas(data: PlansQuerySchema):
    if not data.billing:
        data.billing = 'monthly'

    return

@router.post('/subscribe')
def subscribe(data: SubscribeRequsetSchema , user_get_id: int = Depends(get_current_user_id) , db: Session = Depends(get_db)):
    if not data.planId:
        raise HTTPException(status_code=400 , detail='You do not choose plan')
    if not db.scalar(select(PricingPlans).where(PricingPlans.id == data.planId)):
        raise HTTPException(status_code=404 , detail='Plan not found')
    
    has_active = (
        select(UserSubscriptions.id)
        .where(
            UserSubscriptions.user_id == user_get_id,
            UserSubscriptions.status.in_(['active' , 'trial'])
        )
        .limit(1)
    )
    if has_active is None:
        raise HTTPException(status_code=409, detail='You already have an active subscription')
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    
    if data.billingCycle == 'monthly':
        expires_at_new = now + timedelta(days=30)
    elif data.billingCycle == 'yearly':
        expires_at_new = now + timedelta(days=365)
    else:
        expires_at_new = now + timedelta(days=7)
    

    new_user_sub = UserSubscriptions(
        user_id = user_get_id,
        plan_id = data.planId,
        billing_cycle = data.billingCycle,
        is_trial = data.isTrial,
        expires_at = expires_at_new
    )

    try:
        db.add(new_user_sub)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409 , detail='You already have an active subscription')
    db.commit()

    db.refresh(new_user_sub)

    return {
        'success': True,
        'message': 'Subscription activated successfully',
        'data': {
            'id': new_user_sub.id,
            'plan_id': new_user_sub.plan_id,
            'billing_cycle': new_user_sub.billing_cycle,
            'is_trial': new_user_sub.is_trial,
            'status': new_user_sub.status,
            'started_at': new_user_sub.started_at,
            'expires_at': new_user_sub.expires_at
        }
    }