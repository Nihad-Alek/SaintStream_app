from fastapi import APIRouter , HTTPException , Depends
from .dependencies import get_current_user_id
from pydantic import BaseModel
from typing import Literal
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from data.database_models import get_db , PricingPlans , UserSubscriptions , PlanFeatures , SubscriptionHistory
from datetime import timedelta , timezone , datetime

router = APIRouter(prefix='/api/subscriptions' , dependencies=[Depends(get_current_user_id)])

class PlansQuerySchema(BaseModel):
    billing: Literal['monthly', 'yearly'] = 'monthly'

class SubscribeRequsetSchema(BaseModel):
    planId: int
    billingCycle: str
    isTrial: bool

@router.get('/plans')
def plnas(data: PlansQuerySchema = Depends(), db: Session = Depends(get_db)):
    rows = db.execute(
        select(PricingPlans, PlanFeatures)
        .outerjoin(PlanFeatures, PlanFeatures.plan_id == PricingPlans.id)
        .order_by(PricingPlans.id, PlanFeatures.order_number)
    ).all()

    result = {}

    for plan, feature in rows:
        item = result.setdefault(plan.id, {
            'id': plan.id,
            'name': plan.name,
            'description': plan.description,
            'price': plan.price_yearly if data.billing == 'yearly' else plan.price_monthly,
            'is_popular': plan.is_popular,
            'billing_cycle': data.billing,
            'features': [],
        })
        if feature is not None:
            item['features'].append({
                'feature_name': feature.feature_name,
                'feature_value': feature.feature_value,
                'order_number': feature.order_number,
            })

    return list(result.values())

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

@router.get('/my')
def my(current_user: int = Depends(get_current_user_id) , db: Session = Depends(get_db)):
    stmt = (
        select(PricingPlans , UserSubscriptions)
        .join(UserSubscriptions , UserSubscriptions.plan_id == PricingPlans.id)
        .where(UserSubscriptions.user_id == current_user)
        .where(UserSubscriptions.status.in_(['active' , 'trial']))
        .order_by(UserSubscriptions.id.desc())
        .limit(1)
    )
    
    result = db.execute(stmt).first()

    if not result:
        raise HTTPException(status_code=404 , detail='No active subscription')
    
    subscription , plan = result

    price = (plan.price_yearly if subscription.billing_cycle == 'yearly' else plan.price_monthly)

    return {
        'success': True,
        'data': {
            'id': subscription.id,
            'billing_cycle': subscription.billing_cycle,
            'is_trial': subscription.is_trial,
            'status': subscription.status,
            'started_at': subscription.started_at,
            'expires_at': subscription.expires_at
        },
        'plan': {
            'id': plan.id,
            'name': plan.name,
            'description': plan.description,
            'price': price
        }
    }

@router.delete('/cancel')
def delete_my(current_user: int = Depends(get_current_user_id) , db: Session = Depends(get_db)):
    stmt = (
        select(UserSubscriptions)
        .where(UserSubscriptions.user_id == current_user)
        .where(UserSubscriptions.status == 'active')
        .order_by(UserSubscriptions.id.desc())
        .limit(1)
    )

    user_sub = db.scalar(stmt)

    if not user_sub:
        raise HTTPException(status_code=404 , detail='No active subscription found')


    user_sub.status = 'cancelled'

    sub_to_his = SubscriptionHistory(
        user_id = current_user,
        plan_id = user_sub.plan_id,
        billing_cycle = user_sub.billing_cycle,
        status = user_sub.status,
        started_at = user_sub.started_at,
        expired_at = user_sub.expires_at
    )
    db.add(sub_to_his)

    db.delete(user_sub)

    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=500 , detail='Failed to cancel subscription')
        
    db.commit()

    return {
        'success': True,
        'message': 'Subscription cancelled successfully'
    }