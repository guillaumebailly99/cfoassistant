# 19. Monitoring and Observability

## 19.1 Logging Strategy

- **Format:** JSON structured logs
- **Fields:** timestamp, level, operation, duration_ms, request_id
- **Backend:** Python logging with custom JSONFormatter
- **Frontend:** Console (MVP), Sentry (future)

## 19.2 Key Metrics

| Metric | Type | Alert Threshold |
|--------|------|-----------------|
| `http_request_duration_ms` | Histogram | P95 > 2000ms |
| `aggregate_calculation_ms` | Histogram | P95 > 1500ms |
| `llm_token_usage` | Counter | Daily > 100K |
| `error_count` | Counter | > 10/min |

## 19.3 Health Check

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
