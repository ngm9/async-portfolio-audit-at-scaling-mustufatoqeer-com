# Architecture

## Overview

Layered async FastAPI service backed by PostgreSQL. Designed for high concurrency, indexed OLTP reads, and transactional financial writes.

```
HTTP → Routes → Services → Repositories → SQLAlchemy Async → PostgreSQL
```

## Layers

| Layer | Responsibility |
|-------|----------------|
| **Routes** (`app/routes/`) | HTTP mapping, status codes, dependency injection |
| **Services** (`app/services/`) | Business rules, orchestration |
| **Repositories** (`app/repositories/`) | Queries and persistence |
| **Models** (`app/models/`) | ORM schema aligned with `init_database.sql` |

## Concurrency model

- **asyncpg** + SQLAlchemy `AsyncSession` — no blocking sync DB calls in the request path.  
- Connection pool: configurable via `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` with `pool_pre_ping`.  
- **No shared request sessions** in background work; trade audit uses the same request transaction instead.

## Transaction boundaries

`TradeRepository.create_trade_with_audit` commits trade + audit atomically — required for financial consistency and eliminates lost audit rows from closed background sessions.

## Performance

| Operation | Strategy |
|-----------|----------|
| Portfolio summary | `COUNT`, `SUM`, `ARRAY_AGG(DISTINCT ticker)` in SQL — O(1) memory |
| Audit by trade | Index `ix_audit_logs_trade_id_log_timestamp` |
| Compliance trail | Join `audit_logs` ↔ `trades` filtered by `portfolio_id` |

## Scaling

- Stateless API instances behind a load balancer.  
- Postgres read replicas can serve compliance/reporting endpoints in a future iteration.  
- Horizontal scale limited by Postgres write throughput; pool sizing tunable per instance.

## Observability

- `RequestContextMiddleware`: request ID + latency logging  
- `/health/live` and `/health/ready` for orchestration  
- Domain logs on trade execution and compliance export
