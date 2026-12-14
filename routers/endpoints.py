from fastapi import APIRouter, Depends , HTTPException , Query
from sqlalchemy.orm import Session , joinedload , selectinload
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from data.database_models import get_db , Collections , CollectionItems , Contents , Platforms , RefreshToken , Watchlist , Users
from fastapi.encoders import jsonable_encoder
from .dependencies import get_current_user_id
from pydantic import BaseModel
import hashlib
from datetime import datetime , timezone

class WatchlistSchema(BaseModel):
    contentid: int
    token: str

router = APIRouter(prefix='/api/home' , 
                   dependencies=[Depends(get_current_user_id)]
                   )

allowed_sections = (
    "just-release", "popular-week", "movies", "series",
    "korean-series", "awards", "fast", "live",
)
collection_section = {"popular-week", "awards", "fast", "live"}
default_limit, max_limit = 10, 20


def parse_section(raw: str | None) -> str:
    if raw not in allowed_sections:
        raise HTTPException(status_code=400, detail=f"Invalid section.")
    return raw

def parse_limit(raw: str | None) -> int:
    if raw is None:
        return default_limit
    try:
        value = int(raw)
    except ValueError:
        raise HTTPException(400, f"Invalid limit: must be an integer between 1 and {max_limit}")
    if not 1 <= value <= max_limit:
        raise HTTPException(400, f"Invalid limit: must be between 1 and {max_limit}")
    return value

@router.get('/hero')
def get_hero(db: Session = Depends(get_db)):
    stmt = (
        select(CollectionItems)
        .join(CollectionItems.collection)
        .where(Collections.slug == "hero")
        .options(
            joinedload(CollectionItems.content)
            .selectinload(Contents.genres)
        )
        .order_by(CollectionItems.order_number.asc())
        .limit(5)
    )
    return {
        'success': True,
        'data': [item.content for item in db.execute(stmt).scalars().all()],
        'message': 'OK'
    }

@router.get('/platforms')
def get_platforms(db: Session = Depends(get_db)):
    stmt = (
        select(Platforms)
        .where(Platforms.is_active == True)
        .order_by(Platforms.order_number.asc())
    )
    return {
        'success': True,
        'data': db.execute(stmt).scalars().all(),
        'message': 'OK'
    }

@router.get('/featured')
def get_featured(db: Session = Depends(get_db)):
    stmt = (
        select(CollectionItems)
        .join(CollectionItems.collection)
        .where(Collections.slug == 'featured')
        .options(
            joinedload(CollectionItems.content)
            .selectinload(Contents.genres)
        )
        .order_by(CollectionItems.order_number.asc())
        )
    return {
        'success': True,
        'data': [
            {
                "id": i.content.id,
                "title": i.content.title,
                "tagline": i.label,
                "rating": float(i.content.rating) if i.content.rating is not None else None,
                "duration_minutes": i.content.duration_minutes,
                "release_year": i.content.release_year,
                "genres": [g.name for g in i.content.genres],
                "description": i.content.description,
                "poster_url": i.content.poster_url,
                "backdrop_url": i.content.backdrop_url,
            }
            for i in db.execute(stmt).scalars().all()
        ],
        'message': 'OK'
    }

@router.get('/sections')
def get_sections(section: str | None = Query(None), limit: str | None = Query(None), db: Session = Depends(get_db)):
    section = parse_section(section)
    
    if section in collection_section:
        content_load = joinedload(CollectionItems.content)
        options = [content_load.selectinload(Contents.genres)]
        if section == "awards":
            options.append(
                joinedload(CollectionItems.content).joinedload(Contents.platform)
            )

        stmt = (
            select(CollectionItems)
            .join(CollectionItems.collection)
            .where(Collections.slug == section)
            .options(*options)
            .order_by(CollectionItems.order_number.asc(), CollectionItems.id.asc())
            .limit(parse_limit(limit))
        )
        rows = (db.execute(stmt)).scalars().all()

        items = []
        for rank, row in enumerate(rows, start=1):
            data = jsonable_encoder(row.content)
            if section == "popular-week":
                data["rank"] = rank
            elif section == "awards":
                data["award"] = row.label
            items.append(data)

        return {
            'success': True,
            "data": {"section": section, "items": items},
            'messaage': 'OK'
            }

    stmt = select(Contents).options(selectinload(Contents.genres))

    if section == "just-release":
        stmt = stmt.order_by(Contents.release_date.desc().nulls_last(), Contents.id.desc())
    else:
        if section == "movies":
            stmt = stmt.where(Contents.type == "movie")
        elif section == "series":
            stmt = stmt.where(Contents.type == "series")
        elif section == "korean-series":
            stmt = stmt.where(Contents.type == "series", Contents.origin_country == "KR")
        stmt = stmt.order_by(Contents.id.desc())
        
    stmt = stmt.limit(parse_limit(limit))
    contents = (db.execute(stmt)).scalars().all()

    return {
        'success': True,
        "data": {"section": section, "items": [c for c in contents]},
        'message': 'OK'
    }

@router.post('/watchlist')
def watchlist(data: WatchlistSchema , db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    stored = db.query(RefreshToken).filter(RefreshToken.token == token_hash).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if data.token:
        raise HTTPException(status_code=400 , detail='Empty resfresh-token')
    if not stored:
        raise HTTPException(status_code=401 , detail='Invalid refresh token')
    if stored.expires_at <= now:
        db.delete(stored)
        db.commit()
        raise HTTPException(status_code=401 , detail='Refresh token expired')
    
    if not db.get(Contents , data.contentid):
        raise HTTPException(status_code=404 , detail='Content not found')
    
    exists = db.query(Watchlist).filter(Watchlist.user_id == stored.user_id, Watchlist.content_id == data.contentid,).first()
    if exists:
        raise HTTPException(status_code=409 , detail='Already in watchlist')
    
    new_film = Watchlist(user_id=stored.user_id, content_id=data.contentid)

    db.add(new_film)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409 , detail='Film already in watchlist')
    
    db.refresh(new_film)
    
    return {
        'data': {
            'id': new_film.id,
            'content_id': new_film.content_id,
            'added_at': new_film.added_at
        }
    }