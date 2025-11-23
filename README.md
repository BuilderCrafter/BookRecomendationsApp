# Book Recommendation App

![Frontend Screenshot](docs/homepage.png)

A full-stack application for exploring books, searching titles, and getting personalized recommendations.  
Built with **FastAPI**, **React (Vite)**, **PostgreSQL**, and **Docker Compose**, with data ingestion and rating-based recommendation logic.

---

## 🚀 Features

- Backend API using **FastAPI**
- Book catalog and ratings stored in **PostgreSQL**
- Automatic DB migration and seeding (books + ratings)
- Admin endpoint for refreshing recommendation data
- Frontend built with **React + Vite**
- Infrastructure managed via **Docker Compose**

---

## 🗂 Repository Structure

```text
.
├─ backend/                 # FastAPI application
│  ├─ app/                  # API source code
│  ├─ database/             # Seed scripts + seed data
│  └─ requirements.txt
├─ frontend/                # React/Vite frontend
├─ infra/                   # docker-compose + infra services
│  └─ ...
├─ .env.example             # Template environment variables
├─ README.md
└─ ...
```

> The exact structure may differ slightly, but this is the intended layout.

---

## 🧩 Prerequisites

- **Docker & Docker Compose**
- (Optional) Python 3.12+ for local backend development
- (Optional) Node.js (if running the frontend manually)

---

# ▶️ Running the Full Stack (recommended)

### 1. Create your `.env`

From the repo root:

```bash
cp .env.example .env
```

This configures:

- PostgreSQL users (superuser, migration user, app user)
- Redis connection URL
- Backend admin credentials
- Frontend API base URL

You can change any of these values as needed.

---

### 2. Start services with Docker

From the project root:

```bash
cd infra
docker compose up -d
```

This will typically start:

- PostgreSQL  
- Redis  
- Backend (FastAPI)  
- Frontend (served via the infra setup, if configured)  
- Migration / seeding containers (if you created them in `docker-compose.yml`)

Check container status:

```bash
docker compose ps
```

Wait until the database and backend are healthy before running admin tasks.

---

### 3. Seed the Database

All seed scripts and seed data live in:

```text
backend/database/
```

Depending on how you wired it in `infra/docker-compose.yml`, seeding may:

- Run automatically via a dedicated `seed` service, **or**
- Need to be run manually.

Example manual run (adapt this to your service name):

```bash
cd infra
docker compose run --rm seed
```

This step should:

- Create the required schemas/tables (if not covered by migrations)
- Load the books and ratings data into the database
- Create the default admin user

If your migrations are separate, remember to run them first (e.g. via a `migrate` service).

---

### 4. Load / Refresh Recommendation Data (`/admin/refresh`)

After the DB is ready and seeded, refresh the recommendation engine.

#### Via cURL

```bash
curl -X POST http://localhost:8000/admin/refresh
```

#### Via Swagger UI

1. Open: `http://localhost:8000/docs`
2. Find the endpoint: `POST /admin/refresh`
3. Click **Try it out** → **Execute**

This endpoint will read data from the DB and build/refresh whatever internal structures the recommender uses.

You should re-run this endpoint whenever you significantly change the underlying data.

---

## 🔐 Admin Login

A default admin user is configured via environment variables.

With the default `.env.example`, it is:

```text
username: admin
password: pass
```

Change these values in `.env` for any real deployment.

---

# 🧪 Backend Development (Local, without Docker)

If you want to run the backend directly on your machine:

```bash
cd backend
python -m venv .venv
# Windows:
# .venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt

# Make sure BOOKREC_DATABASE_URL and other env vars are set,
# either via .env or your shell.

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will now be available at:

```text
http://localhost:8000
```

---

# 🎨 Frontend Development (Local, without Docker)

To run the React/Vite frontend directly:

```bash
cd frontend
npm install
npm run dev
```

By default, Vite serves the app at:

```text
http://localhost:5173
```

The frontend uses `VITE_API_BASE_URL` from the environment to talk to the backend  
(e.g. `http://localhost:8000` in development).

---

# 🗄 Environment Variables

All configuration lives in `.env`.  
You should not commit `.env` to version control, only `.env.example`.

See `.env.example` in this repository for the full list of variables and their default values.

