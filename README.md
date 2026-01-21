# CFO Assistant

A conversational AI platform that helps CFOs get instant answers to financial questions during meetings, with full data traceability and intelligent explanations.

## Overview

CFO Assistant ingests FEC (Fichier des Écritures Comptables) accounting data, normalizes it into a unified model with full audit trail, and provides a natural language interface where CFOs can ask questions and receive both answers and intelligent explanations of what drove financial changes.

## Prerequisites

- **Node.js** 20+ with **pnpm** 8+
- **Python** 3.11+ with **Poetry** 1.7+ (or pip)
- **Docker** 24+ with **Docker Compose** 2.x

## Project Structure

```
cfo-assistant/
├── frontend/          # Next.js 14+ application
├── backend/           # Python FastAPI service
├── config/            # Shared configuration (mappings, aggregates)
├── data/              # Local data storage (gitignored)
├── docs/              # Documentation
├── scripts/           # Utility scripts
├── docker-compose.yaml
└── README.md
```

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
# Clone the repository
git clone <repo-url>
cd cfo-assistant

# Create environment file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Start both services
docker-compose up --build

# Access the application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Local Development

#### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --port 8000
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
pnpm install

# Run development server
pnpm dev
```

## Environment Variables

### Backend (.env)

```bash
DATABASE_PATH=./data/cfo_assistant.duckdb
CONFIG_PATH=./config
UPLOAD_PATH=./data/uploads
OPENAI_API_KEY=sk-your-api-key  # Required for LLM features
```

### Frontend (.env.local)

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Running Tests

### Backend Tests

```bash
cd backend
source .venv/bin/activate
pytest tests/ -v
```

### Frontend Tests

```bash
cd frontend
pnpm test
```

## API Documentation

When the backend is running, access the interactive API documentation at:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14+, TypeScript, Tailwind CSS, Shadcn/ui |
| Backend | Python 3.11+, FastAPI, Pydantic |
| Database | DuckDB (embedded) |
| LLM | OpenAI GPT-4o |
| Charts | Recharts |

## License

Proprietary - All rights reserved.

