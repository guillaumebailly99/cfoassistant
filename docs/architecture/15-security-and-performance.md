# 15. Security and Performance

## 15.1 Security Measures

| Layer | Measures |
|-------|----------|
| **Frontend** | CSP headers, XSS prevention, no secrets in client |
| **Backend** | Pydantic validation, parameterized SQL, CORS whitelist |
| **LLM** | No raw DB access, tool-based data access only |
| **Files** | Type/size validation, no executable uploads |

## 15.2 Performance Targets

| Metric | Target | Strategy |
|--------|--------|----------|
| Aggregate query | < 2s | DuckDB columnar + indexes |
| File import | 10K ops/sec | Batch COPY insert |
| Chat first token | < 500ms | SSE streaming |
| API response P95 | < 200ms | Efficient queries |

---
