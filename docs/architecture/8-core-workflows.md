# 8. Core Workflows

## 8.1 FEC File Upload Flow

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

## 8.2 Chat Query with Explanation Flow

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
