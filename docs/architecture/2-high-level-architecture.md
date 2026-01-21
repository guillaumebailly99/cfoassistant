# 2. High Level Architecture

## 2.1 Technical Summary

CFO Assistant is a **monorepo fullstack application** with a conversational AI interface for financial data analysis. The architecture follows a **traditional client-server pattern** with a Next.js frontend communicating via REST API to a Python FastAPI backend. 

The backend embeds **DuckDB** as an analytical database — no external database server required — enabling fast columnar queries over FEC accounting data. **OpenAI GPT-4o** powers the natural language interface through function calling, with the LLM acting as an intelligent orchestrator that invokes deterministic calculation tools.

This architecture prioritizes **simplicity and auditability**: every financial number traces back to its source file, and all calculations happen in the backend (not the LLM) to ensure reproducibility. The MVP is designed for single-user local deployment with a clear migration path to cloud hosting.

## 2.2 Platform and Infrastructure Choice

**Platform:** Local Docker Compose (MVP)  
**Key Services:** Next.js container, FastAPI container, shared volume for DuckDB + file uploads  
**Deployment Regions:** Local (production cloud deployment deferred to post-MVP)

**Rationale:**
- PRD explicitly states MVP is single-user, single-entity (NFR7)
- DuckDB is embedded — cloud deployment would require persistent volume management
- CFO data is sensitive; local-first reduces compliance concerns
- Docker Compose provides reproducible dev environment
- Clear upgrade path: containerized services can later deploy to any cloud

## 2.3 Repository Structure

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

## 2.4 High Level Architecture Diagram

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

## 2.5 Architectural Patterns

| Pattern | Description | Rationale |
|---------|-------------|-----------|
| **Monolith with Module Boundaries** | Single FastAPI app with clear internal modules (parser, calculator, LLM) | MVP simplicity; microservices overhead unjustified for single-user |
| **Tool-Augmented LLM** | LLM calls predefined tools rather than direct DB access | Ensures deterministic calculations, security, auditability (FR16, NFR3, NFR6) |
| **Repository Pattern** | Data access abstracted behind repository classes | Enables testing, future DB migration if needed |
| **Component-Based UI** | React components with Shadcn/ui primitives | Maintainability, accessibility, rapid iteration |
| **Server-Sent Events (SSE)** | Streaming chat responses from backend | Real-time UX for LLM responses without WebSocket complexity |
| **Configuration-as-Code** | JSON files for column mappings and aggregate definitions | Version-controllable, no admin UI needed (NFR9) |

---
