# 14. Deployment Architecture

## 14.1 MVP: Local Docker Compose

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

## 14.2 Environments

| Environment | Frontend | Backend | Purpose |
|-------------|----------|---------|---------|
| Development | localhost:3000 | localhost:8000 | Local dev |
| Production | localhost:3000 | localhost:8000 | Local production |

---
