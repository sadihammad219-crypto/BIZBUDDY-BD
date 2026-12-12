# BizBuddy BD — Deployment and Operations Guide

## 1. Deployment Overview

Docker Compose defines two services:

- `api`: FastAPI backend.
- `frontend`: Streamlit dashboard.

Both services use the same Docker image.

The named volume `bizbuddy_bd_data` stores the SQLite business database and AI agent conversation memory.

## 2. Prerequisites

- Docker Engine or Docker Desktop.
- Docker Compose.
- Git.
- A Groq API key for AI assistant functionality.

## 3. Configure Environment Variables

Create the local environment file:

```bash
cp .env.example .env
```

Set:

```env
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b

API_PORT=8000
FRONTEND_PORT=8501
```

Do not commit `.env` or include the API key in the Dockerfile.

## 4. Build the Application

```bash
docker compose build
```

The Dockerfile:

1. Uses Python 3.13.
2. Installs the hash-locked runtime dependency set.
3. Copies backend and frontend code.
4. Copies source sample data and required runtime artifacts.
5. Executes the deployment artifact validation script.
6. Configures the application to run as a non-root user.

The web runtime does not install the complete ML training environment.

## 5. Start the Application

```bash
docker compose up -d --wait
```

On first startup, if the business database does not exist, the API entrypoint runs:

`python -m scripts.ingest_to_database`

The sample datasets are validated and inserted into SQLite.

If a database already exists, its record counts are checked. Existing records are not replaced during normal container startup.

The frontend waits for the API health check.

## 6. Verify the Application

Check container status:

```bash
docker compose ps
```

Check API health:

```bash
curl -fsS http://localhost:8000/health
```

Check API root:

```bash
curl -fsS http://localhost:8000/
```

Check Streamlit health:

```bash
curl -fsS http://localhost:8501/_stcore/health
```

Access:

- Dashboard: http://localhost:8501
- API documentation: http://localhost:8000/docs

## 7. Logs and Operations

API logs:

```bash
docker compose logs -f api
```

Frontend logs:

```bash
docker compose logs -f frontend
```

Restart services:

```bash
docker compose restart
```

Stop services:

```bash
docker compose down
```

Start again:

```bash
docker compose up -d
```

Normal shutdown preserves the persistent volume.

## 8. Persistent Storage

Named volume:

`bizbuddy_bd_data`

Container path:

`/app/data/database`

Files include:

- `bizbuddy.db`
- `agent_memory.sqlite3`
- SQLite WAL/SHM files when present.

Normal container recreation and `docker compose down` do not delete the named volume.

**Important:** `docker compose down -v` removes the named volume and deletes the persisted database and conversation memory.

Back up persistent data before destructive maintenance.

## 9. Windows and WSL

With Docker Desktop, the Docker Engine may be available through the Windows `desktop-linux` context while the WSL Linux Docker socket is unavailable.

From WSL, the following command can use the Windows Docker CLI:

```bash
powershell.exe -NoProfile -Command "Set-Location -LiteralPath 'D:\AI\ai\PROJECT1\BIZBUDDY BD\bizbuddy-bd'; docker --context desktop-linux compose up -d"
```

Check status:

```bash
powershell.exe -NoProfile -Command "Set-Location -LiteralPath 'D:\AI\ai\PROJECT1\BIZBUDDY BD\bizbuddy-bd'; docker --context desktop-linux compose ps"
```

When WSL Docker Desktop integration is configured, regular Docker Compose commands can also be used inside WSL.

## 10. Troubleshooting

### Docker daemon unavailable

Ensure Docker Desktop is running.

On Windows:

```cmd
docker --context desktop-linux version
```

Both Client and Server versions should be displayed.

### API unhealthy

Inspect:

```bash
docker compose logs --tail=200 api
```

Check the environment file and persistent database volume.

### Frontend cannot connect to API

Inspect:

```bash
docker compose logs --tail=200 frontend
docker compose ps
```

The frontend container must use:

`http://api:8000`

Inside a container, `localhost` refers to that same container, not the API service.

### AI Assistant cannot answer

Check that:

- `GROQ_API_KEY` is valid.
- `GROQ_MODEL` is available.
- The API container has internet connectivity.
- API logs contain no provider authentication or availability errors.

### Runtime artifact missing

The Docker build validates the required files.

After restoring an artifact, rebuild:

```bash
docker compose build --no-cache
```

## 11. Security

- Keep Groq credentials in `.env` or a managed secret store.
- Never commit credentials.
- Do not commit SQLite databases.
- Preserve and back up the persistent data volume.
- Use HTTPS and authentication before exposing the application publicly.

## 12. Deployment Scope

The current deployment is a single-host Compose setup.

It does not automatically provide HTTPS termination, user authentication, distributed database coordination, automated backups or horizontal scaling.
