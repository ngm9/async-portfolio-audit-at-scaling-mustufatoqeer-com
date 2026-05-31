from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import PortfolioNotFoundError
from app.http_errors import portfolio_not_found
from app.logging_config import get_logger
from app.schemas.schemas import AuditLogOut, PortfolioSummary, TradeOut, TradeSummary
from app.services.audit_service import AuditService
from app.services.portfolio_service import PortfolioService
from app.services.trade_service import TradeService

logger = get_logger(__name__)
router = APIRouter()


@router.get("/portfolio/{portfolio_id}/summary", response_model=PortfolioSummary)
async def get_portfolio_summary(
    portfolio_id: int, db: AsyncSession = Depends(get_db)
) -> PortfolioSummary:
    return await PortfolioService(db).get_summary(portfolio_id)


@router.post("/portfolio/{portfolio_id}/trade", response_model=TradeOut)
async def make_trade(
    portfolio_id: int,
    trade: TradeSummary,
    db: AsyncSession = Depends(get_db),
) -> TradeOut:
    try:
        result = await TradeService(db).execute_trade(portfolio_id, trade)
        logger.info(
            "trade_executed portfolio_id=%s trade_id=%s ticker=%s",
            portfolio_id,
            result.id,
            result.ticker,
        )
        return result
    except PortfolioNotFoundError as exc:
        logger.warning("portfolio_not_found portfolio_id=%s", portfolio_id)
        raise portfolio_not_found(exc) from exc


@router.get("/audit/{trade_id}", response_model=list[AuditLogOut])
async def get_audit_logs(
    trade_id: int, db: AsyncSession = Depends(get_db)
) -> list[AuditLogOut]:
    return await AuditService(db).get_logs_for_trade(trade_id)

