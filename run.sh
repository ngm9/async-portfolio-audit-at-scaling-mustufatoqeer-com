#!/bin/bash
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if docker compose version &>/dev/null; then
  COMPOSE=(docker compose)
elif command -v docker-compose &>/dev/null; then
  COMPOSE=(docker-compose)
else
  echo "Error: install Docker Compose (docker compose or docker-compose)." >&2
  exit 1
fi

mkdir -p data/pgdata

echo "Starting trading app containers..."
"${COMPOSE[@]}" up -d --build

echo "Waiting for PostgreSQL to start..."
for _ in $(seq 1 30); do
  docker exec trading-postgres pg_isready -U traderadmin && break
  sleep 2
done
sleep 3

echo "Waiting for API..."
for _ in $(seq 1 10); do
  curl -sf http://localhost:8000/docs && break
  sleep 2
done

echo "Trading API and Postgres ready!"
echo "  API docs: http://localhost:8000/docs"
