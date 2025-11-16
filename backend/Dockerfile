FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps (optional but useful)
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

# Copy app
COPY . /app

# Install deps (replace with pinned requirements when you freeze them)
RUN pip install --no-cache-dir fastapi uvicorn[standard] pydantic-settings sqlalchemy psycopg[binary] redis alembic pandas python-jose[cryptography]

EXPOSE 8000

# Default CMD is provided by docker-compose (uvicorn --reload)
