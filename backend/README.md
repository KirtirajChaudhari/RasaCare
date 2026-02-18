# RasaCare Backend

FastAPI backend for RasaCare Ayurvedic Portal.

## Setup

1.  Navigate to `backend` directory: `cd backend`
2.  Create virtual environment (optional but recommended): `python -m venv venv`
3.  Activate venv: `.\venv\Scripts\activate`
4.  Install dependencies: `pip install -r requirements.txt`
5.  Set up environment variables in `.env`.

## Running the Server

```bash
uvicorn app.main:app --reload
```

## Database Migrations

```bash
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```
