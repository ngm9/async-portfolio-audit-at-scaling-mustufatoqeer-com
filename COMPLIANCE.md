# Compliance & Regulatory Audit Documentation

This document describes how the Trading Portfolio API supports auditability, data integrity, and regulatory review workflows.

## Audit trail guarantees

| Control | Implementation |
|---------|----------------|
| **Atomic trade + audit** | Each `POST /api/portfolio/{id}/trade` inserts the trade and a `TRADE_EXECUTED` audit row in a **single database transaction**. Either both persist or neither does. |
| **Immutable event payload** | `audit_logs.event_data` stores structured JSON including `trade_id`, `portfolio_id`, `ticker`, `side`, `amount`, `price`, and `recorded_at` (ISO-8601). |
| **Timestamped events** | Every audit row has `log_timestamp` set at write time. |
| **Indexed retrieval** | `ix_audit_logs_trade_id` and `ix_audit_logs_trade_id_log_timestamp` support sub-second lookups by trade under load. |

## API surfaces for compliance teams

### Per-trade audit (existing)

```
GET /api/audit/{trade_id}
```

Returns all audit events for a trade, newest first. Backward-compatible response shape (`AuditLogOut`).

### Portfolio-level audit trail (regulatory export)

```
GET /api/compliance/portfolio/{portfolio_id}/audit-trail?limit=500&offset=0
```

Returns paginated audit records across all trades in a portfolio, suitable for:

- Periodic regulatory submissions  
- Internal compliance reviews  
- Forensic investigation scoped to a portfolio  

Query parameters:

| Parameter | Default | Max | Description |
|-----------|---------|-----|-------------|
| `limit` | 500 | 5000 | Page size |
| `offset` | 0 | — | Pagination offset |

Returns `404` only when the portfolio ID does not exist.

## Data retention & schema

- Table: `audit_logs` — append-only by application convention (no DELETE endpoints).  
- Foreign key: `audit_logs.trade_id` → `trades.id`.  
- Supporting indexes documented in `init_database.sql` and `PRD.md`.

## Observability for audits

- Structured request logging with `X-Request-ID` correlation.  
- Trade execution logs: `trade_executed portfolio_id=… trade_id=… ticker=…`  
- Compliance trail logs: `compliance_audit_trail portfolio_id=… count=…`  

## Operational verification

1. Execute a trade: `POST /api/portfolio/1/trade`  
2. Confirm audit: `GET /api/audit/{new_trade_id}` contains `TRADE_EXECUTED`  
3. Export trail: `GET /api/compliance/portfolio/1/audit-trail`  
4. Under concurrency, each trade ID must have exactly one `TRADE_EXECUTED` for the happy path.

## Health checks (production deployment)

| Endpoint | Purpose |
|----------|---------|
| `GET /health/live` | Process liveness |
| `GET /health/ready` | Postgres connectivity for load balancers |

## Environment configuration

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Async Postgres connection string |
| `LOG_LEVEL` | Logging verbosity (`INFO` default) |
| `DEFAULT_AUDIT_PAGE_SIZE` | Default compliance page size |
| `MAX_AUDIT_PAGE_SIZE` | Upper bound for compliance queries |
