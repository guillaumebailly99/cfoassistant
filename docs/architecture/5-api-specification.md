# 5. API Specification

## 5.1 OpenAPI 3.0 Specification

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
