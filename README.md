# Pomana Backend

FastAPI backend for managing fundraising causes with user authentication.

## Project Structure

```
pomana_backend/
├── pomana_backend/
│   ├── main.py                 # Application entry point
│   │
│   ├── api/                    # API layer
│   │   ├── deps.py             # Authentication dependencies
│   │   └── routes/             # API routes by feature
│   │       ├── auth/           # Authentication (login, register)
│   │       ├── home/           # Home page (GET /causes)
│   │       └── causes/         # Cause management (POST, DELETE, GET /causes/{id})
│   │
│   ├── core/                   # Core functionality
│   │   ├── config.py           # JWT configuration
│   │   ├── database.py         # Database connection
│   │   └── security.py         # Password hashing
│   │
│   ├── models/                 # Database models
│   │   ├── cause.py
│   │   └── user.py
│   │
│   ├── schemas/                # Pydantic schemas
│   │   ├── cause.py
│   │   └── user.py
│   │
│   ├── services/               # Business logic
│   │   ├── cause_service.py
│   │   └── user_service.py
│   │
│   └── scripts/                # Utility scripts
│       └── create_admin.py     # Create admin user
│
├── docker-compose.yml          # PostgreSQL setup
├── requirements.txt            # Dependencies
└── .env                        # Environment variables
```

## Setup

1. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure environment:**
```bash
cp .env.example .env
```

4. **Start database:**
```bash
docker-compose up -d
```

5. **Create admin user (optional):**
```bash
python pomana_backend/scripts/create_admin.py
```

## Run Server

**Development:**
```bash
uvicorn pomana_backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Production:**
```bash
uvicorn pomana_backend.main:app --host 0.0.0.0 --port 8000
```

Server will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
