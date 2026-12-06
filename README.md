# SaintStream Backend API

Backend API for **SaintStream**, a streaming platform for discovering movies and TV series. The project provides homepage endpoints that retrieve and organize content from a relational database.

## 🚀 Technologies

- **Python** – Backend programming language
- **FastAPI** – REST API framework
- **SQLAlchemy 2.0** – Database ORM
- **SQLite / SQL database** – Data storage (configured through `DATABASE_URL`)
- **Python-dotenv** – Environment variable management
- **Uvicorn** – ASGI server

## 📁 Project Structure

```text
SaintStream_app/
│
├── data/
│   └── database_models.py
│
├── routers/
│   └── endpoints.py
│
├── main.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## ✨ Features

The API provides homepage content through several endpoints:

- **Hero** – Retrieves featured content for the homepage hero section.
- **Platforms** – Returns active streaming platforms ordered by display priority.
- **Featured** – Retrieves featured movies and series with ratings, genres, descriptions, and images.
- **Sections** – Dynamically retrieves content based on the requested section.

### Supported Sections

| Section | Description |
|---|---|
| `just-release` | Recently released content |
| `popular-week` | Popular content of the week, including ranking |
| `movies` | Movies |
| `series` | TV series |
| `korean-series` | Korean TV series |
| `awards` | Award-related content |
| `fast` | Fast collection |
| `live` | Live collection |

## 🔗 API Endpoints

Base URL:

```text
http://127.0.0.1:8000
```

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/home/hero` | Get hero content |
| GET | `/api/home/platforms` | Get active platforms |
| GET | `/api/home/featured` | Get featured content |
| GET | `/api/home/sections` | Get homepage section content |

### Sections Endpoint

The sections endpoint supports query parameters:

- `section` – Specifies the requested content section.
- `limit` – Specifies the maximum number of returned items (default: 10, maximum: 20).

Example:

```http
GET /api/home/sections?section=movies&limit=10
```

Another example:

```http
GET /api/home/sections?section=popular-week&limit=5
```

Invalid section names or limits return HTTP 400 errors.

## 🗄️ Database Structure

The project uses SQLAlchemy ORM to define and interact with database models.

Main database entities include:

- **Contents** – Stores movies and TV series information.
- **Genres** – Stores available content genres.
- **Platforms** – Stores streaming platform information.
- **ContentsGenres** – Implements the many-to-many relationship between content and genres.
- **Collections** – Defines homepage content collections.
- **CollectionItems** – Connects content with collections and determines display order.
- **Watchlist** – Stores user watchlist relationships.

Relationships between models are managed using SQLAlchemy ORM.

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Nihad-Alek/SaintStream_app.git
```

### 2. Navigate to the project directory

```bash
cd SaintStream_app
```

### 3. Create a virtual environment

```bash
python3 -m venv venv
```

### 4. Activate the virtual environment

**macOS / Linux:**

```bash
source venv/bin/activate
```

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure environment variables

Create a `.env` file in the root directory:

```env
DATABASE_URL=sqlite:///./saintstream.db
CORS_ORIGINS=http://localhost:3000
```

Replace the database URL with your actual database connection string if necessary.

Make sure the database and required tables are created and populated before starting the application.

### 7. Run the application

```bash
uvicorn main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

## 📚 API Documentation

FastAPI automatically generates interactive API documentation.

After starting the server, open:

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

## 🔒 CORS Configuration

The application uses FastAPI's `CORSMiddleware` to configure cross-origin requests.

Allowed origins are loaded from the `CORS_ORIGINS` environment variable.

The API currently allows GET requests.

## 👨‍💻 Author

**Nihad Alekberov**

GitHub: [@Nihad-Alek](https://github.com/Nihad-Alek)

---

*SaintStream Backend API – Built with Python, FastAPI, and SQLAlchemy.*