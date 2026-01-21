# 18. Error Handling

## 18.1 Error Response Format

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

## 18.2 Error Codes

| Code | HTTP | When |
|------|------|------|
| `VALIDATION_ERROR` | 422 | Invalid input |
| `INVALID_PERIOD` | 400 | Bad period format |
| `AGGREGATE_NOT_FOUND` | 404 | Unknown aggregate |
| `LLM_UNAVAILABLE` | 503 | OpenAI error |
| `INTERNAL_ERROR` | 500 | Unexpected error |

---
