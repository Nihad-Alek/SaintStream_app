import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, ForeignKey, String , Boolean, Text, DateTime , CheckConstraint, Integer , NUMERIC
from sqlalchemy import column , Numeric , UniqueConstraint , func , event
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column, relationship
from decimal import Decimal
from datetime import datetime

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    raise RuntimeError('DATABASE_URL is not set in .env')

engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})

@event.listens_for(engine, 'connect')
def enable_foreign_keys(dbapi_connection, connection_record):
    dbapi_connection.execute('PRAGMA foreign_keys=ON')

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class Base(DeclarativeBase):
    pass

GENRES = ["Action", "Drama", "Fantasy", "Horror", "Thriller", "Superhero", "Comedy", "Mystery"]
PLATFORMS = ["Disney", "Netflix", "HBO Max", "Pixar", "Marvel", "Star Wars", "National Geographic", "Prime Video"]
SLUG = ["hero", "featured", "popular-week", "awards", "fast", "live"]

class Genres(Base):
    __tablename__ = 'genres'
    __table_args__ = (
        CheckConstraint(column('name').in_(GENRES), name='check_genre_name'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20) , unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    contents: Mapped[list['ContentsGenres']] = relationship(back_populates='genre', cascade='all, delete-orphan', passive_deletes=True)

class Platforms(Base):
    __tablename__ = 'platforms'
    __table_args__ = (
        CheckConstraint(column('name').in_(PLATFORMS), name='check_platform_name'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50) , unique=True, nullable=False)
    logo_url: Mapped[str] = mapped_column(String(500) , nullable=False)
    order_number: Mapped[int] = mapped_column(nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    contents: Mapped[list['Contents']] = relationship(back_populates='platform', passive_deletes=True)


class Contents(Base):
    __tablename__ = 'contents'
    __table_args__ = (
        CheckConstraint(column('type').in_(['Movie' , 'Series']), name='check_content_type'),
        CheckConstraint("length(origin_country) = 2", name="ck_titles_origin_country_len"),
        CheckConstraint("origin_country = upper(origin_country)", name="ck_titles_origin_country_upper"),
        CheckConstraint('rating >= 0 AND rating <= 5', name='check_rating_range')
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300) , nullable=False)
    description: Mapped[str] = mapped_column(Text , nullable=False)
    poster_url: Mapped[str] = mapped_column(String(500) , nullable=False)
    backdrop_url: Mapped[str] = mapped_column(String(500) , nullable=False)
    trailer_url: Mapped[str] = mapped_column(String(500) , nullable=False)
    type: Mapped[str] = mapped_column(String(20) , nullable=False)
    origin_country: Mapped[str] = mapped_column(String(2) , nullable=False)
    release_year: Mapped[int] = mapped_column(nullable=False)
    release_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_minutes: Mapped[int | None]
    season_count: Mapped[int | None]
    rating: Mapped[Decimal] = mapped_column(Numeric(2, 1 , asdecimal=True) , nullable=False)
    age_rating: Mapped[str] = mapped_column(String(10) , nullable=False)
    platform_id: Mapped[int | None] = mapped_column(ForeignKey('platforms.id' , ondelete='SET NULL') , index=True)
    platform: Mapped['Platforms | None'] = relationship(back_populates='contents')
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now() , nullable=False)
    genres: Mapped[list['ContentsGenres']] = relationship(back_populates='content', cascade='all, delete-orphan', passive_deletes=True)
    collection_items: Mapped[list['CollectionItems']] = relationship(back_populates='content', cascade='all, delete-orphan', passive_deletes=True)
    watchlist: Mapped[list['Watchlist']] = relationship(back_populates='content', cascade='all, delete-orphan', passive_deletes=True)

class ContentsGenres(Base):
    __tablename__ = 'contents_genres'

    content_id: Mapped[int] = mapped_column(ForeignKey('contents.id' , ondelete='CASCADE') , primary_key=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey('genres.id' , ondelete='CASCADE') , primary_key=True , index=True)
    content: Mapped['Contents'] = relationship(back_populates='genres')
    genre: Mapped['Genres'] = relationship(back_populates='contents')

class Collections(Base):
    __tablename__ = 'collections'
    __table_args__ = (
        CheckConstraint(column('slug').in_(SLUG), name='check_collection_slug'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(50) , unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(100) , nullable=False)
    collection_items: Mapped[list['CollectionItems']] = relationship(back_populates='collection', cascade='all, delete-orphan', passive_deletes=True)

class CollectionItems(Base):
    __tablename__ = 'collection_items'
    __table_args__ = (UniqueConstraint('collection_id', 'content_id'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    collection_id: Mapped[int] = mapped_column(ForeignKey('collections.id' , ondelete='CASCADE') , index=True)
    content_id: Mapped[int] = mapped_column(ForeignKey('contents.id' , ondelete='CASCADE') , index=True)
    collection: Mapped['Collections'] = relationship(back_populates='collection_items')
    content: Mapped['Contents'] = relationship(back_populates='collection_items')
    order_number: Mapped[int] = mapped_column(nullable=False)
    label: Mapped[str | None] = mapped_column(String(100))

class Watchlist(Base):
    __tablename__ = 'watchlist'
    __table_args__ = (UniqueConstraint('user_id', 'content_id'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id' , ondelete='CASCADE') , index=True)
    content_id: Mapped[int] = mapped_column(ForeignKey('contents.id' , ondelete='CASCADE') , index=True)
    user: Mapped['Users'] = relationship(back_populates='watchlist')
    content: Mapped['Contents'] = relationship(back_populates='watchlist')
    added_at: Mapped[datetime] = mapped_column(DateTime, nullable=False , server_default=func.now())

class Users(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20) , unique=True , nullable=False)
    email: Mapped[str] = mapped_column(String(255) , nullable=False , unique=True)
    password_hash: Mapped[str] = mapped_column(String(255) , nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    watchlist: Mapped[list['Watchlist']] = relationship(back_populates='user', cascade='all, delete-orphan', passive_deletes=True)
    refresh_token: Mapped[list['RefreshToken']] = relationship(back_populates='user', cascade='all, delete-orphan', passive_deletes=True)
    password_reset_token: Mapped['PasswordResetToken | None'] = relationship(back_populates='user', cascade='all, delete-orphan', passive_deletes=True)

class RefreshToken(Base):
    __tablename__ = 'refresh_token'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id' , ondelete='CASCADE') , index=True)
    user: Mapped['Users'] = relationship(back_populates='refresh_token')
    token: Mapped[str] = mapped_column(String(500) , nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime , nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime , nullable=False , server_default=func.now())

class PasswordResetToken(Base):
    __tablename__ = 'password_reset_token'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), unique=True, index=True)
    user: Mapped['Users'] = relationship(back_populates='password_reset_token')
    token: Mapped[str] = mapped_column(String(255) , nullable=False , unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime , nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean , default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime , nullable=False , server_default=func.now())

class ContactMessages(Base):
    __tablename__ = 'contact_messages'
    __table_args__ = (
        CheckConstraint(column('phone_country_code').in_(['+91' , '+994']) , name='check_phone_country_code'),
        )

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100) , nullable=False)
    last_name: Mapped[str] = mapped_column(String(100) , nullable=False)
    email: Mapped[str] = mapped_column(String(255) , nullable=False)
    phone_country_code: Mapped[str] = mapped_column(String(10), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(20) , nullable=False)
    message: Mapped[str] = mapped_column(Text , nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean , default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime , server_default=func.now())

class PricingPlans(Base):
    __tablename__ = 'pricing_plans'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50) , nullable=False , unique=True)
    description: Mapped[str] = mapped_column(String(255) , nullable=False)
    price_monthly: Mapped[Decimal] = mapped_column(Numeric(10 , 2) , nullable=False)
    price_yearly:  Mapped[Decimal] = mapped_column(Numeric(10 , 2) , nullable=False)
    is_popular: Mapped[bool] = mapped_column(Boolean , default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime , nullable=False , server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime , nullable=False , server_default=func.now() , onupdate=func.now())

class UserSubscriptions(Base):
    __tablename__ = 'user_subscriptions'
    __table_args__ = (
        CheckConstraint(column('billing_cycle').in_(['monthly' , 'yearly']) , name='check_user_sub_billing_cycle'),
        CheckConstraint(column('status').in_(['active', 'trial', 'expired', 'cancelled']) , name='check_user_sub_status')
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id' , onupdate='CASCADE'), unique=True , index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey('pricing_plans.id' , ondelete='CASCADE') , index=True)
    billing_cycle: Mapped[str] = mapped_column(String(20) , nullable=False)
    is_trial: Mapped[bool] = mapped_column(Boolean , default=False)
    status: Mapped[str] = mapped_column(String(20) , nullable=False , default='active')
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False , server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

class SubscriptionHistory(Base):
    __tablename__ = 'subscription_history'
    __table_args__ = (
        CheckConstraint(column('billing_cycle').in_(['monthly', 'yearly']) , name='check_sub_his_billing_cycle'),
        CheckConstraint(column('status').in_(['expired', 'cancelled']) , name='check_sub_his_status')
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id' , ondelete='CASCADE') , index=True , nullable=False)
    plan_id: Mapped[int] = mapped_column(ForeignKey('pricing_plans.id' , ondelete='CASCADE') , index=True , nullable=False)
    billing_cycle: Mapped[str] = mapped_column(String(20) , nullable=False)
    is_trial: Mapped[bool] = mapped_column(Boolean , default=False)
    status: Mapped[str] = mapped_column(String(20) , nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    expired_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

class PlanFeatures(Base):
    __tablename__ = 'plan_features'
    __table_args__ = (UniqueConstraint('plan_id', 'feature_name', name='uq_plan_feature'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey('pricing_plans.id' , ondelete='CASCADE') , index=True , nullable=False)
    feature_name: Mapped[str] = mapped_column(String(100) , nullable=False)
    feature_value: Mapped[str] = mapped_column(String(255) , nullable=False)
    order_number: Mapped[int] = mapped_column(Integer , nullable=False)