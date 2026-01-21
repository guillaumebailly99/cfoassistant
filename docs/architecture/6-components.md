# 6. Components

## 6.1 Frontend Components

| Component | Responsibility | Dependencies |
|-----------|----------------|--------------|
| **ChatInterface** | Main conversational UI, streaming response display | API Client, Recharts |
| **FileUpload** | Drag-and-drop upload, progress indication | API Client, Shadcn/ui |
| **TraceabilityPanel** | Audit trail slide-out panel | API Client, Shadcn/ui |
| **KPIDashboard** | KPI cards with period selector | API Client, Recharts |
| **DataExplorer** | Operations table with filters | API Client, TanStack Table |

## 6.2 Backend Components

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

## 6.3 Component Diagram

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
