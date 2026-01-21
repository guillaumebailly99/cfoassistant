# 7. External APIs

## 7.1 OpenAI API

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
