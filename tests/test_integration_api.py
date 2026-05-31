"""Integration tests against a running API (e.g. after ./run.sh)."""

import os

import httpx
import pytest

BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def _api_reachable() -> bool:
    try:
        with httpx.Client(timeout=2.0) as client:
            return client.get(f"{BASE_URL}/health/live").status_code == 200
    except httpx.HTTPError:
        return False


pytestmark = pytest.mark.skipif(
    not _api_reachable(), reason="API not running at API_BASE_URL"
)


@pytest.mark.asyncio
async def test_portfolio_summary_shape():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/api/portfolio/1/summary")
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"portfolio_id", "total_trades", "total_amount", "tickers"}


@pytest.mark.asyncio
async def test_trade_creates_audit_atomically():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        trade_resp = await client.post(
            "/api/portfolio/1/trade",
            json={"ticker": "TEST", "side": "buy", "amount": 1.0, "price": 1.0},
        )
        assert trade_resp.status_code == 200
        trade_id = trade_resp.json()["id"]

        audit_resp = await client.get(f"/api/audit/{trade_id}")
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    assert any(e["event_type"] == "TRADE_EXECUTED" for e in events)


@pytest.mark.asyncio
async def test_unknown_portfolio_summary_empty():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/api/portfolio/99999/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["total_trades"] == 0
    assert body["tickers"] == []


@pytest.mark.asyncio
async def test_audit_unknown_trade_empty_list():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/api/audit/999999")
    assert response.status_code == 200
    assert response.json() == []
