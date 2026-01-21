# 9. Database Schema

## 9.1 Tables

```sql
-- Source files tracking
CREATE TABLE source_files (
    file_id         UUID PRIMARY KEY DEFAULT uuid(),
    filename        VARCHAR NOT NULL,
    source_type     VARCHAR NOT NULL CHECK (source_type IN ('FEC', 'SAP', 'EXCEL')),
    period          VARCHAR NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    imported_at     TIMESTAMP NOT NULL DEFAULT current_timestamp,
    status          VARCHAR NOT NULL DEFAULT 'pending',
    operations_count INTEGER DEFAULT 0
);

-- PCG reference accounts
CREATE TABLE accounts (
    account_number  VARCHAR PRIMARY KEY,
    account_label   VARCHAR NOT NULL,
    account_class   INTEGER NOT NULL CHECK (account_class BETWEEN 1 AND 9),
    account_type    VARCHAR NOT NULL
);

-- Journal entries
CREATE TABLE operations (
    operation_id        UUID PRIMARY KEY DEFAULT uuid(),
    source_file_id      UUID NOT NULL REFERENCES source_files(file_id),
    journal_code        VARCHAR NOT NULL,
    journal_label       VARCHAR,
    operation_date      DATE NOT NULL,
    account_number      VARCHAR NOT NULL,
    account_label       VARCHAR,
    document_ref        VARCHAR,
    operation_label     VARCHAR,
    debit               DECIMAL(15,2) NOT NULL DEFAULT 0,
    credit              DECIMAL(15,2) NOT NULL DEFAULT 0,
    currency            VARCHAR(3) DEFAULT 'EUR'
);

-- Audit trail
CREATE TABLE operation_history (
    history_id          UUID PRIMARY KEY DEFAULT uuid(),
    operation_id        UUID NOT NULL,
    previous_debit      DECIMAL(15,2),
    previous_credit     DECIMAL(15,2),
    changed_at          TIMESTAMP NOT NULL DEFAULT current_timestamp,
    change_type         VARCHAR NOT NULL,
    source_file_id      UUID REFERENCES source_files(file_id)
);

-- Performance indexes
CREATE INDEX idx_operations_account_date ON operations(account_number, operation_date);
CREATE INDEX idx_operations_source ON operations(source_file_id);

-- Active operations view
CREATE VIEW v_active_operations AS
SELECT o.* FROM operations o
JOIN source_files sf ON o.source_file_id = sf.file_id
WHERE sf.status = 'success';
```

---
