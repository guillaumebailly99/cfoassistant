# 11. Backend Architecture

## 11.1 Project Structure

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

## 11.2 Dependency Injection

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
