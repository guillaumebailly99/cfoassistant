# 13. Development Workflow

## 13.1 Prerequisites

```bash
node --version      # v20.x+
pnpm --version      # v8.x+
python --version    # v3.11+
poetry --version    # v1.7+
docker --version    # v24.x+
```

## 13.2 Initial Setup

```bash
# Clone and configure
git clone https://github.com/company/cfo-assistant.git
cd cfo-assistant
cp .env.example .env
# Add OPENAI_API_KEY to .env

# Backend setup
cd backend
poetry install
poetry run python -m app.db.schema
poetry run python -m app.db.seed

# Frontend setup
cd ../frontend
pnpm install
```

## 13.3 Development Commands

```bash
# Start backend
cd backend && poetry run uvicorn app.main:app --reload --port 8000

# Start frontend
cd frontend && pnpm dev

# Or use Docker
docker-compose up

# Run tests
cd backend && poetry run pytest
cd frontend && pnpm test
```

## 13.4 Environment Variables

```bash
# Backend
OPENAI_API_KEY=sk-your-key
DATABASE_PATH=./data/cfo_assistant.duckdb
CONFIG_PATH=./config
UPLOAD_PATH=./data/uploads

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---
