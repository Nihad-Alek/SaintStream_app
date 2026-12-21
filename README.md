# SaintStream Backend API

**Created by Nihad Alekberov**

Backend API for **SaintStream**, a streaming platform for movies and TV series: homepage content, authentication, watchlist, subscriptions, user profile and support messages.

## Technologies

Python 3.10+, FastAPI, SQLAlchemy 2.0, SQLite, Pydantic, PyJWT, pwdlib (Argon2), python-dotenv.

## Project Structure

```text
SaintStream_app/
├── data/
│   ├── __init__.py
│   └── database_models.py
├── routers/
│   ├── __init__.py
│   ├── auth.py
│   ├── dependencies.py
│   ├── endpoints.py
│   ├── profile.py
│   ├── subscriptions.py
│   └── support.py
├── main.py
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

```bash
git clone https://github.com/Nihad-Alek/SaintStream_app.git
cd SaintStream_app
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
```

Fill in `.env`:

```env
DATABASE_URL=sqlite:///./saintstream.db
SECRET_KEY=replace_with_your_own_secret_key
ALGORITHM=HS256
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Run the server:

```bash
fastapi dev main.py
```

API: `http://127.0.0.1:8000`, interactive docs: `http://127.0.0.1:8000/docs`.

Tables are created automatically on startup. They are empty: add content, collections and pricing plans to the database yourself.

## Authentication

Protected endpoints require the header:

```http
Authorization: Bearer <access_token>
```

The access token lives 15 minutes, the refresh token 30 days. A refresh token is replaced each time it is used.

## Endpoints

### Home

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/home/hero` | No | Hero content |
| GET | `/api/home/platforms` | No | Active platforms |
| GET | `/api/home/featured` | No | Featured content |
| GET | `/api/home/sections?section=movies&limit=10` | No | Section content |
| POST | `/api/home/watchlist` | Yes | Add to watchlist: `{"contentid": 1}` |

Sections: `just-release`, `popular-week`, `movies`, `series`, `korean-series`, `awards`, `fast`, `live`. `limit` is 1–20, default 10.

### Auth

| Method | Endpoint | Auth | Body |
|---|---|---|---|
| POST | `/api/auth/register` | No | `username`, `email`, `password` (8–20 characters) |
| POST | `/api/auth/login` | No | `email`, `password` |
| POST | `/api/auth/refresh-token` | No | `refresh_token` |
| POST | `/api/auth/logout` | No | `token` (the refresh token) |
| GET | `/api/auth/me` | Yes | — |

### Profile and Subscriptions

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/users/profile` | Yes | User, subscription and plan (`null` if none) |
| GET | `/api/subscriptions/plans?billing=monthly` | Yes | Plans (`monthly` or `yearly`) |
| POST | `/api/subscriptions/subscribe` | Yes | `planId`, `billingCycle`, `isTrial` |
| GET | `/api/subscriptions/my` | Yes | Active or trial subscription |
| DELETE | `/api/subscriptions/cancel` | Yes | Cancel subscription |

The trial lasts 7 days and is available once per user.

### Support

| Method | Endpoint | Auth | Body |
|---|---|---|---|
| POST | `/api/support/contact` | Yes | `firstName`, `lastName`, `email`, `phoneCountryCode` (`+91` or `+994`), `phoneNumber` (7–15 digits), `message` (at least 20 characters) |