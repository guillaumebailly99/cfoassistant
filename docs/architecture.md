# CFO Assistant — Fullstack Architecture Document

## 1. Introduction

This document outlines the complete fullstack architecture for **CFO Assistant**, including backend systems, frontend implementation, and their integration. It serves as the single source of truth for AI-driven development, ensuring consistency across the entire technology stack.

This unified approach combines what would traditionally be separate backend and frontend architecture documents, streamlining the development process for modern fullstack applications where these concerns are increasingly intertwined.

### 1.1 Starter Template or Existing Project

**N/A — Greenfield project**

The PRD specifies a new monorepo build with:
- **Frontend:** Next.js 14+ with App Router
- **Backend:** Python + FastAPI
- **Database:** DuckDB (embedded)

No starter template is mandated. This is a clean-slate implementation.

### 1.2 Change Log

| Date | Version | Description | Author |
|------|---------|-------------|--------|
| 2026-01-06 | 1.0 | Initial architecture document | Winston (Architect) |

---

## 2. High Level Architecture

### 2.1 Technical Summary

CFO Assistant is a **monorepo fullstack application** with a conversational AI interface for financial data analysis. The architecture follows a **traditional client-server pattern** with a Next.js frontend communicating via REST API to a Python FastAPI backend. 

The backend embeds **DuckDB** as an analytical database — no external database server required — enabling fast columnar queries over FEC accounting data. **OpenAI GPT-4o** powers the natural language interface through function calling, with the LLM acting as an intelligent orchestrator that invokes deterministic calculation tools.

This architecture prioritizes **simplicity and auditability**: every financial number traces back to its source file, and all calculations happen in the backend (not the LLM) to ensure reproducibility. The MVP is designed for single-user local deployment with a clear migration path to cloud hosting.

### 2.2 Platform and Infrastructure Choice

**Platform:** Local Docker Compose (MVP)  
**Key Services:** Next.js container, FastAPI container, shared volume for DuckDB + file uploads  
**Deployment Regions:** Local (production cloud deployment deferred to post-MVP)

**Rationale:**
- PRD explicitly states MVP is single-user, single-entity (NFR7)
- DuckDB is embedded — cloud deployment would require persistent volume management
- CFO data is sensitive; local-first reduces compliance concerns
- Docker Compose provides reproducible dev environment
- Clear upgrade path: containerized services can later deploy to any cloud

### 2.3 Repository Structure

**Structure:** Monorepo  
**Monorepo Tool:** None (simple folder structure)  
**Package Organization:** Sibling directories with shared config folder

```
cfo-assistant/
├── frontend/          # Next.js 14+ application
├── backend/           # Python FastAPI service
├── config/            # Shared JSON configuration (mappings, aggregates)
├── data/              # Local data storage (DuckDB file, uploaded FEC files)
└── docs/              # Documentation (PRD, architecture)
```

### 2.4 High Level Architecture Diagram

```mermaid
graph TB
    subgraph "Frontend (Next.js)"
        UI[Chat Interface]
        Upload[File Upload UI]
        Trace[Traceability Panel]
    end

    subgraph "Backend (FastAPI)"
        API[REST API]
        LLM[LLM Orchestrator]
        Calc[Calculation Engine]
        Parser[FEC Parser]
    end

    subgraph "Data Layer"
        DuckDB[(DuckDB)]
        Files[(File Storage)]
        Config[(JSON Config)]
    end

    subgraph "External"
        OpenAI[OpenAI GPT-4o]
    end

    UI --> API
    Upload --> API
    Trace --> API
    
    API --> LLM
    API --> Calc
    API --> Parser
    
    LLM --> OpenAI
    LLM --> Calc
    
    Calc --> DuckDB
    Parser --> DuckDB
    Parser --> Files
    Calc --> Config
    
    Files --> Config
```

### 2.5 Architectural Patterns

| Pattern | Description | Rationale |
|---------|-------------|-----------|
| **Monolith with Module Boundaries** | Single FastAPI app with clear internal modules (parser, calculator, LLM) | MVP simplicity; microservices overhead unjustified for single-user |
| **Tool-Augmented LLM** | LLM calls predefined tools rather than direct DB access | Ensures deterministic calculations, security, auditability (FR16, NFR3, NFR6) |
| **Repository Pattern** | Data access abstracted behind repository classes | Enables testing, future DB migration if needed |
| **Component-Based UI** | React components with Shadcn/ui primitives | Maintainability, accessibility, rapid iteration |
| **Server-Sent Events (SSE)** | Streaming chat responses from backend | Real-time UX for LLM responses without WebSocket complexity |
| **Configuration-as-Code** | JSON files for column mappings and aggregate definitions | Version-controllable, no admin UI needed (NFR9) |

---

## 3. Tech Stack

This is the **DEFINITIVE technology selection** for CFO Assistant. All development must use these exact technologies and versions.

| Category | Technology | Version | Purpose | Rationale |
|----------|------------|---------|---------|-----------|
| **Frontend Language** | TypeScript | 5.3+ | Type-safe frontend development | Catch errors at compile time, better DX |
| **Frontend Framework** | Next.js | 14.x (App Router) | React framework with SSR | PRD specifies; fast dev, great DX, SSR capability |
| **UI Component Library** | Shadcn/ui | latest | Accessible, customizable components | PRD specifies; beautiful, copy-paste components |
| **CSS Framework** | Tailwind CSS | 3.4+ | Utility-first styling | PRD specifies; rapid styling, consistent design |
| **Charts** | Recharts | 2.x | Data visualization | PRD specifies; React-native, simple API |
| **State Management** | React Query (TanStack) | 5.x | Server state + cache | Perfect for API-heavy app; handles loading/error states |
| **Backend Language** | Python | 3.11+ | Backend logic, data processing | PRD specifies; strong data ecosystem |
| **Backend Framework** | FastAPI | 0.109+ | Async REST API | PRD specifies; modern, excellent OpenAPI docs |
| **Data Validation** | Pydantic | 2.x | Request/response validation | PRD specifies; critical for financial data integrity |
| **Database** | DuckDB | 0.10+ | Analytical queries, embedded | PRD specifies; fast columnar analytics, no server |
| **LLM Provider** | OpenAI | GPT-4o | Natural language interface | PRD specifies; reliable function calling |
| **LLM SDK** | openai-python | 1.x | OpenAI API client | Official SDK, async support |
| **File Storage** | Local filesystem | - | FEC file storage | MVP simplicity; S3 migration path clear |
| **Authentication** | None (MVP) | - | Single-user assumption | PRD Section 4.4: auth deferred |
| **Frontend Testing** | Vitest + RTL | 1.x / 14.x | Component & unit tests | PRD specifies; fast, React Testing Library |
| **Backend Testing** | pytest | 8.x | API & unit tests | PRD specifies; Python standard |
| **E2E Testing** | Playwright | 1.x | Critical user journeys | Modern, reliable, cross-browser |
| **Build Tool (FE)** | Next.js built-in | - | Frontend bundling | Integrated with Next.js |
| **Package Manager (FE)** | pnpm | 8.x | Fast, efficient deps | Disk efficient, strict |
| **Package Manager (BE)** | Poetry | 1.7+ | Python dependency management | Lock files, virtual envs |
| **Containerization** | Docker | 24+ | Dev environment, deployment | Reproducible environments |
| **Container Orchestration** | Docker Compose | 2.x | Multi-service local dev | Simple multi-container setup |
| **Linting (FE)** | ESLint + Prettier | 8.x / 3.x | Code quality | Industry standard |
| **Linting (BE)** | Ruff | 0.2+ | Python linting + formatting | Fast, replaces flake8/black |
| **API Documentation** | OpenAPI (auto) | 3.1 | API spec generation | FastAPI generates automatically |

---

## 4. Data Models

### 4.1 SourceFile

**Purpose:** Tracks every imported FEC file with full provenance metadata for audit trail.

```typescript
interface SourceFile {
  file_id: string;
  filename: string;
  source_type: 'FEC' | 'SAP' | 'EXCEL';
  period: string;
  version: number;
  imported_at: string;
  imported_by: string;
  status: 'pending' | 'success' | 'failed' | 'superseded';
  operations_count: number;
}
```

### 4.2 Operation

**Purpose:** A single journal entry (écriture comptable) from an FEC file.

```typescript
interface Operation {
  operation_id: string;
  source_file_id: string;
  journal_code: string;
  journal_label: string;
  operation_date: string;
  account_number: string;
  account_label: string;
  aux_account_number?: string;
  aux_account_label?: string;
  document_ref: string;
  document_date: string;
  operation_label: string;
  debit: number;
  credit: number;
  currency: string;
  amount_currency?: number;
}
```

### 4.3 Account

**Purpose:** French PCG (Plan Comptable Général) reference data.

```typescript
interface Account {
  account_number: string;
  account_label: string;
  account_class: 1 | 2 | 3 | 4 | 5 | 6 | 7;
  account_type: 'asset' | 'liability' | 'equity' | 'expense' | 'revenue';
}
```

### 4.4 OperationHistory

**Purpose:** Audit trail tracking changes when new file versions are imported.

```typescript
interface OperationHistory {
  history_id: string;
  operation_id: string;
  previous_debit: number;
  previous_credit: number;
  changed_at: string;
  source_file_id: string;
}
```

### 4.5 AggregateDefinition

**Purpose:** Configuration for management KPIs (loaded from JSON config).

```typescript
interface AggregateDefinition {
  code: string;
  name: string;
  formula: 'SUM' | 'CALC';
  accounts?: string[];
  expression?: string;
}
```

### 4.6 AggregateResult

**Purpose:** Calculated aggregate value returned from API queries.

```typescript
interface AggregateResult {
  code: string;
  name: string;
  value: number;
  period: string;
  currency: string;
  accounts_matched: number;
  source_files: string[];
  calculated_at: string;
}
```

### 4.7 ChatMessage

**Purpose:** A message in the conversation thread.

```typescript
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  tool_calls?: ToolCall[];
  data_tables?: DataTable[];
  visualizations?: Visualization[];
}
```

### 4.8 Data Model Diagram

```mermaid
erDiagram
    SourceFile ||--o{ Operation : contains
    SourceFile ||--o{ OperationHistory : triggers
    Account ||--o{ Operation : categorizes
    Operation ||--o{ OperationHistory : tracks

    SourceFile {
        string file_id PK
        string filename
        string source_type
        string period
        int version
        datetime imported_at
        string status
    }

    Operation {
        string operation_id PK
        string source_file_id FK
        string journal_code
        date operation_date
        string account_number FK
        decimal debit
        decimal credit
    }

    Account {
        string account_number PK
        string account_label
        int account_class
        string account_type
    }

    OperationHistory {
        string history_id PK
        string operation_id FK
        decimal previous_debit
        decimal previous_credit
        datetime changed_at
        string source_file_id FK
    }
```

---

## 5. API Specification

### 5.1 OpenAPI 3.0 Specification

```yaml
openapi: 3.0.3
info:
  title: CFO Assistant API
  version: 1.0.0
  description: Financial data ingestion, aggregation, and natural language query API.

servers:
  - url: http://localhost:8000
    description: Local development server

paths:
  /health:
    get:
      summary: Health check
      responses:
        '200':
          description: Service is healthy

  /api/upload:
    post:
      summary: Upload FEC file
      requestBody:
        content:
          multipart/form-data:
            schema:
              type: object
              properties:
                file:
                  type: string
                  format: binary
                mapping:
                  type: string
                  default: fec_standard
      responses:
        '200':
          description: File imported successfully
        '400':
          description: Validation error

  /api/files:
    get:
      summary: List imported files
      responses:
        '200':
          description: List of files

  /api/operations:
    get:
      summary: List operations (paginated)
      parameters:
        - name: period
          in: query
          schema:
            type: string
        - name: account_number
          in: query
          schema:
            type: string
        - name: limit
          in: query
          schema:
            type: integer
            default: 100
      responses:
        '200':
          description: Paginated operations list

  /api/aggregates:
    get:
      summary: List all aggregate definitions
      responses:
        '200':
          description: List of configured aggregates

  /api/aggregates/all:
    get:
      summary: Calculate all aggregates for a period
      parameters:
        - name: period
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: All aggregate values

  /api/aggregates/{code}:
    get:
      summary: Calculate single aggregate
      parameters:
        - name: code
          in: path
          required: true
          schema:
            type: string
        - name: period
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Aggregate value
        '404':
          description: Unknown aggregate code

  /api/aggregates/{code}/breakdown:
    get:
      summary: Aggregate breakdown by account
      responses:
        '200':
          description: Breakdown by contributing accounts

  /api/aggregates/{code}/compare:
    get:
      summary: Compare aggregate across two periods
      parameters:
        - name: period1
          in: query
          required: true
          schema:
            type: string
        - name: period2
          in: query
          required: true
          schema:
            type: string
      responses:
        '200':
          description: Comparison result

  /api/chat:
    post:
      summary: Send chat message
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [message]
              properties:
                message:
                  type: string
                conversation_id:
                  type: string
                stream:
                  type: boolean
                  default: true
      responses:
        '200':
          description: Chat response (SSE stream or JSON)

  /api/chat/periods:
    get:
      summary: List available periods with data
      responses:
        '200':
          description: Periods with data
```

---

## 6. Components

### 6.1 Frontend Components

| Component | Responsibility | Dependencies |
|-----------|----------------|--------------|
| **ChatInterface** | Main conversational UI, streaming response display | API Client, Recharts |
| **FileUpload** | Drag-and-drop upload, progress indication | API Client, Shadcn/ui |
| **TraceabilityPanel** | Audit trail slide-out panel | API Client, Shadcn/ui |
| **KPIDashboard** | KPI cards with period selector | API Client, Recharts |
| **DataExplorer** | Operations table with filters | API Client, TanStack Table |

### 6.2 Backend Components

| Component | Responsibility | Dependencies |
|-----------|----------------|--------------|
| **APIRouter** | HTTP request handling, validation | FastAPI, Pydantic |
| **FECParser** | Parse FEC files with column mappings | pandas, chardet |
| **CalculationEngine** | Compute aggregates from operations | DuckDB, config JSON |
| **LLMOrchestrator** | Manage OpenAI interactions, tool calling | openai SDK |
| **OperationRepository** | Data access for operations | DuckDB |
| **FileRepository** | Manage source files, versioning | DuckDB, filesystem |
| **PeriodParser** | Parse period strings to date ranges | dateutil |
| **ConfigLoader** | Load and validate JSON config | Pydantic |

### 6.3 Component Diagram

```mermaid
graph TB
    subgraph "Frontend (Next.js)"
        CI[ChatInterface]
        FU[FileUpload]
        TP[TraceabilityPanel]
        KPI[KPIDashboard]
        AC[API Client]
        
        CI --> AC
        FU --> AC
        TP --> AC
        KPI --> AC
    end

    subgraph "Backend (FastAPI)"
        AR[API Router]
        LLM[LLM Orchestrator]
        CE[Calculation Engine]
        FP[FEC Parser]
        OR[Operation Repository]
        FR[File Repository]
        
        AR --> LLM
        AR --> CE
        AR --> FP
        AR --> OR
        AR --> FR
        
        LLM --> CE
        LLM --> OR
        CE --> OR
        FP --> OR
        FP --> FR
    end

    subgraph "Data Layer"
        DB[(DuckDB)]
        FS[(File Storage)]
        CFG[(JSON Config)]
    end

    AC -->|HTTP/SSE| AR
    OR --> DB
    FR --> DB
    FR --> FS
```

---

## 7. External APIs

### 7.1 OpenAI API

**Purpose:** Power the conversational chat interface with natural language understanding and function calling.

**Documentation:** https://platform.openai.com/docs/api-reference

**Base URL:** `https://api.openai.com/v1`

**Authentication:** Bearer token via `OPENAI_API_KEY` environment variable

**Key Endpoint:** `POST /chat/completions`

**Model Configuration:**
```python
{
    "model": "gpt-4o",
    "temperature": 0.3,
    "max_tokens": 2000,
    "stream": True,
    "tools": [...],
    "tool_choice": "auto"
}
```

**Available Tools:**
- `get_aggregate(code, period)` — Get KPI value
- `compare_periods(code, period1, period2)` — Compare with variance
- `breakdown_aggregate(code, period)` — Breakdown by account
- `get_account_detail(account_pattern, period)` — Get operations
- `get_operations(filters)` — Search journal entries
- `list_available_periods()` — List periods with data

---

## 8. Core Workflows

### 8.1 FEC File Upload Flow

```mermaid
sequenceDiagram
    participant U as User
    participant FU as FileUpload UI
    participant AR as API Router
    participant FP as FEC Parser
    participant FR as File Repository
    participant OR as Operation Repository
    participant DB as DuckDB

    U->>FU: Drop FEC file
    FU->>AR: POST /api/upload
    AR->>FP: parse_file(content, mapping)
    FP-->>AR: List[Operation]
    AR->>FR: create_file_record()
    FR->>DB: INSERT INTO source_files
    AR->>OR: insert_operations()
    OR->>DB: COPY operations
    OR-->>AR: operations_count
    AR-->>FU: UploadResponse
    FU-->>U: Success!
```

### 8.2 Chat Query with Explanation Flow

```mermaid
sequenceDiagram
    participant U as User
    participant CI as Chat Interface
    participant AR as API Router
    participant LLM as LLM Orchestrator
    participant OAI as OpenAI API
    participant CE as Calculation Engine

    U->>CI: "Pourquoi la marge a baissé?"
    CI->>AR: POST /api/chat
    AR->>LLM: chat(message)
    LLM->>OAI: chat.completions.create()
    OAI-->>LLM: Tool call: compare_periods()
    LLM->>CE: compare_periods(MB, Q2, Q3)
    CE-->>LLM: ComparisonResult with drivers
    LLM->>OAI: Continue with tool result
    OAI-->>LLM: Explanation (streaming)
    LLM-->>AR: SSE stream
    AR-->>CI: SSE events
    CI-->>U: Streamed response
```

---

## 9. Database Schema

### 9.1 Tables

```sql
-- Source files tracking
CREATE TABLE source_files (
    file_id         UUID PRIMARY KEY DEFAULT uuid(),
    filename        VARCHAR NOT NULL,
    source_type     VARCHAR NOT NULL CHECK (source_type IN ('FEC', 'SAP', 'EXCEL')),
    period          VARCHAR NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    imported_at     TIMESTAMP NOT NULL DEFAULT current_timestamp,
    status          VARCHAR NOT NULL DEFAULT 'pending',
    operations_count INTEGER DEFAULT 0
);

-- PCG reference accounts
CREATE TABLE accounts (
    account_number  VARCHAR PRIMARY KEY,
    account_label   VARCHAR NOT NULL,
    account_class   INTEGER NOT NULL CHECK (account_class BETWEEN 1 AND 9),
    account_type    VARCHAR NOT NULL
);

-- Journal entries
CREATE TABLE operations (
    operation_id        UUID PRIMARY KEY DEFAULT uuid(),
    source_file_id      UUID NOT NULL REFERENCES source_files(file_id),
    journal_code        VARCHAR NOT NULL,
    journal_label       VARCHAR,
    operation_date      DATE NOT NULL,
    account_number      VARCHAR NOT NULL,
    account_label       VARCHAR,
    document_ref        VARCHAR,
    operation_label     VARCHAR,
    debit               DECIMAL(15,2) NOT NULL DEFAULT 0,
    credit              DECIMAL(15,2) NOT NULL DEFAULT 0,
    currency            VARCHAR(3) DEFAULT 'EUR'
);

-- Audit trail
CREATE TABLE operation_history (
    history_id          UUID PRIMARY KEY DEFAULT uuid(),
    operation_id        UUID NOT NULL,
    previous_debit      DECIMAL(15,2),
    previous_credit     DECIMAL(15,2),
    changed_at          TIMESTAMP NOT NULL DEFAULT current_timestamp,
    change_type         VARCHAR NOT NULL,
    source_file_id      UUID REFERENCES source_files(file_id)
);

-- Performance indexes
CREATE INDEX idx_operations_account_date ON operations(account_number, operation_date);
CREATE INDEX idx_operations_source ON operations(source_file_id);

-- Active operations view
CREATE VIEW v_active_operations AS
SELECT o.* FROM operations o
JOIN source_files sf ON o.source_file_id = sf.file_id
WHERE sf.status = 'success';
```

---

## 10. Frontend Architecture

### 10.1 Project Structure

```
frontend/src/
├── app/                          # Next.js App Router
│   ├── layout.tsx
│   ├── page.tsx                  # Chat (home)
│   ├── upload/page.tsx
│   ├── kpis/page.tsx
│   └── data/page.tsx
├── components/
│   ├── ui/                       # Shadcn primitives
│   ├── chat/                     # Chat components
│   ├── upload/                   # Upload components
│   ├── kpi/                      # KPI components
│   ├── traceability/             # Audit trail
│   └── charts/                   # Visualizations
├── hooks/                        # Custom React hooks
├── services/                     # API client layer
├── lib/                          # Utilities
├── types/                        # TypeScript types
└── styles/globals.css
```

### 10.2 State Management

- **Server state:** TanStack Query for API data caching
- **UI state:** React useState for local state
- **No global store needed:** App is API-driven

### 10.3 API Client Pattern

```typescript
// services/api-client.ts
class ApiClient {
  async get<T>(path: string, options?: RequestOptions): Promise<T>;
  async post<T>(path: string, body: unknown): Promise<T>;
  async upload<T>(path: string, file: File): Promise<T>;
  streamSSE(path: string, body: unknown, onChunk: (data: string) => void): () => void;
}

export const apiClient = new ApiClient(API_BASE_URL);
```

---

## 11. Backend Architecture

### 11.1 Project Structure

```
backend/
├── app/
│   ├── main.py                   # FastAPI entry point
│   ├── config.py                 # Settings
│   ├── api/
│   │   ├── deps.py               # Dependency injection
│   │   ├── router.py
│   │   └── routes/               # Endpoint handlers
│   ├── services/
│   │   ├── parser/               # FEC parsing
│   │   ├── calculation/          # Aggregate engine
│   │   └── llm/                  # LLM orchestration
│   ├── repositories/             # Data access
│   ├── models/                   # Pydantic models
│   ├── db/                       # DuckDB connection
│   └── utils/                    # Logging, helpers
└── tests/
```

### 11.2 Dependency Injection

```python
# app/api/deps.py
@lru_cache
def get_calculation_engine() -> CalculationEngine:
    return CalculationEngine(
        operation_repo=OperationRepository(),
        config_path=settings.AGGREGATES_CONFIG_PATH,
    )

def get_llm_orchestrator() -> LLMOrchestrator:
    return LLMOrchestrator(
        api_key=settings.OPENAI_API_KEY,
        calculation_engine=get_calculation_engine(),
    )
```

---

## 12. Unified Project Structure

```
cfo-assistant/
├── .github/workflows/            # CI/CD
│   ├── ci.yaml
│   └── deploy.yaml
├── frontend/                     # Next.js application
├── backend/                      # Python FastAPI
├── config/                       # Shared configuration
│   ├── mappings/                 # Column mappings
│   │   ├── fec_standard.json
│   │   └── fec_sage.json
│   └── aggregates/
│       └── default.json          # KPI definitions
├── data/                         # Local storage (gitignored)
│   ├── cfo_assistant.duckdb
│   └── uploads/
├── docs/
│   ├── prd.md
│   └── architecture.md
├── scripts/                      # Utility scripts
├── docker-compose.yaml
├── docker-compose.prod.yaml
├── .env.example
├── .gitignore
└── README.md
```

---

## 13. Development Workflow

### 13.1 Prerequisites

```bash
node --version      # v20.x+
pnpm --version      # v8.x+
python --version    # v3.11+
poetry --version    # v1.7+
docker --version    # v24.x+
```

### 13.2 Initial Setup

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

### 13.3 Development Commands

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

### 13.4 Environment Variables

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

## 14. Deployment Architecture

### 14.1 MVP: Local Docker Compose

```yaml
# docker-compose.prod.yaml
services:
  frontend:
    build:
      context: ./frontend
      target: runner
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000

  backend:
    build:
      context: ./backend
      target: prod
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - DATABASE_PATH=/data/cfo_assistant.duckdb
    volumes:
      - cfo-data:/data
      - ./config:/config:ro

volumes:
  cfo-data:
```

### 14.2 Environments

| Environment | Frontend | Backend | Purpose |
|-------------|----------|---------|---------|
| Development | localhost:3000 | localhost:8000 | Local dev |
| Production | localhost:3000 | localhost:8000 | Local production |

---

## 15. Security and Performance

### 15.1 Security Measures

| Layer | Measures |
|-------|----------|
| **Frontend** | CSP headers, XSS prevention, no secrets in client |
| **Backend** | Pydantic validation, parameterized SQL, CORS whitelist |
| **LLM** | No raw DB access, tool-based data access only |
| **Files** | Type/size validation, no executable uploads |

### 15.2 Performance Targets

| Metric | Target | Strategy |
|--------|--------|----------|
| Aggregate query | < 2s | DuckDB columnar + indexes |
| File import | 10K ops/sec | Batch COPY insert |
| Chat first token | < 500ms | SSE streaming |
| API response P95 | < 200ms | Efficient queries |

---

## 16. Testing Strategy

### 16.1 Test Pyramid

| Level | Tools | Coverage |
|-------|-------|----------|
| Unit | pytest, Vitest + RTL | 80%+ |
| Integration | pytest + test DB, Vitest + MSW | 60%+ |
| E2E | Playwright | Critical paths |

### 16.2 Test Commands

```bash
# Backend
poetry run pytest
poetry run pytest --cov=app

# Frontend
pnpm test
pnpm test:coverage
pnpm test:e2e
```

---

## 17. Coding Standards

### 17.1 Critical Rules

| Rule | Description |
|------|-------------|
| **Type Safety** | All functions typed, no `any` |
| **API via Pydantic** | All schemas as Pydantic models |
| **Repository Pattern** | No direct DB access in routes/services |
| **Environment via Config** | Use `settings`, not `os.environ` |
| **Structured Logging** | Use logger with context, no `print()` |
| **Parameterized SQL** | Never concatenate user input |

### 17.2 Naming Conventions

| Element | Frontend | Backend |
|---------|----------|---------|
| Components | PascalCase | - |
| Functions | camelCase | snake_case |
| Files | kebab-case | snake_case |
| API Routes | - | kebab-case URLs |
| DB Tables | - | snake_case |

---

## 18. Error Handling

### 18.1 Error Response Format

```typescript
interface ApiError {
  error: {
    code: string;
    message: string;
    details?: unknown;
    timestamp: string;
    request_id: string;
  };
}
```

### 18.2 Error Codes

| Code | HTTP | When |
|------|------|------|
| `VALIDATION_ERROR` | 422 | Invalid input |
| `INVALID_PERIOD` | 400 | Bad period format |
| `AGGREGATE_NOT_FOUND` | 404 | Unknown aggregate |
| `LLM_UNAVAILABLE` | 503 | OpenAI error |
| `INTERNAL_ERROR` | 500 | Unexpected error |

---

## 19. Monitoring and Observability

### 19.1 Logging Strategy

- **Format:** JSON structured logs
- **Fields:** timestamp, level, operation, duration_ms, request_id
- **Backend:** Python logging with custom JSONFormatter
- **Frontend:** Console (MVP), Sentry (future)

### 19.2 Key Metrics

| Metric | Type | Alert Threshold |
|--------|------|-----------------|
| `http_request_duration_ms` | Histogram | P95 > 2000ms |
| `aggregate_calculation_ms` | Histogram | P95 > 1500ms |
| `llm_token_usage` | Counter | Daily > 100K |
| `error_count` | Counter | > 10/min |

### 19.3 Health Check

```bash
GET /health
{
  "status": "ok",
  "timestamp": "2026-01-06T12:00:00Z",
  "checks": {
    "database": {"status": "ok"},
    "config": {"status": "ok"},
    "openai": {"status": "ok"}
  }
}
```

---

## 20. Appendix

### 20.1 Configuration Files

**config/aggregates/default.json:**
```json
{
  "aggregates": [
    {"code": "CA", "name": "Chiffre d'Affaires", "formula": "SUM", "accounts": ["70%", "71%", "72%"]},
    {"code": "ACHATS", "name": "Achats Consommés", "formula": "SUM", "accounts": ["60%"], "sign": -1},
    {"code": "MB", "name": "Marge Brute", "formula": "CALC", "expression": "CA + ACHATS"},
    {"code": "PERSONNEL", "name": "Charges de Personnel", "formula": "SUM", "accounts": ["64%"], "sign": -1},
    {"code": "EBITDA", "name": "EBITDA", "formula": "CALC", "expression": "MB + PERSONNEL"}
  ]
}
```

### 20.2 PRD Traceability

| PRD Requirement | Architecture Section |
|-----------------|---------------------|
| FR1-FR4 (Data Ingestion) | Sections 4, 6, 9 |
| FR5-FR8 (Versioning) | Sections 4.4, 9 |
| FR9-FR11 (Aggregates) | Sections 4.5, 6, Appendix |
| FR12-FR16 (Chat) | Sections 6, 7, 8 |
| FR17-FR18 (Explanation) | Section 8.2 |
| FR19-FR21 (UI) | Section 10 |
| NFR1-NFR2 (Performance) | Section 15.2 |
| NFR3 (Deterministic) | Section 2.5 |
| NFR9 (Config) | Section 12, Appendix |

---

*Document generated: January 6, 2026*  
*Architecture Version: 1.0*  
*Status: Ready for Development*

