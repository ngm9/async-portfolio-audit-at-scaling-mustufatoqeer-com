from typing import Any, Dict, List

from pydantic import BaseModel


class TradeSummary(BaseModel):
    ticker: str
    side: str
    amount: float
    price: float


class TradeOut(TradeSummary):
    id: int
    portfolio_id: int
    trade_time: str
    status: str


class AuditLogOut(BaseModel):
    id: int
    event_type: str
    log_timestamp: str
    event_data: Dict[str, Any]


class PortfolioSummary(BaseModel):
    portfolio_id: int
    total_trades: int
    total_amount: float
    tickers: List[str]


class ComplianceAuditRecord(BaseModel):
    """Immutable audit record shape for regulatory export and review."""

    trade_id: int
    audit_id: int
    event_type: str
    log_timestamp: str
    event_data: Dict[str, Any]
