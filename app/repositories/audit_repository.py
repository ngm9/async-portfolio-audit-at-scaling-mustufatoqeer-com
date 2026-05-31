from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import DEFAULT_AUDIT_PAGE_SIZE, MAX_AUDIT_PAGE_SIZE
from app.models.models import AuditLog, Trade


class AuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_trade_id(self, trade_id: int) -> list[AuditLog]:
        result = await self._session.execute(
            select(AuditLog)
            .where(AuditLog.trade_id == trade_id)
            .order_by(AuditLog.log_timestamp.desc())
        )
        return list(result.scalars().all())

    async def list_portfolio_audit_trail(
        self,
        portfolio_id: int,
        *,
        limit: int = DEFAULT_AUDIT_PAGE_SIZE,
        offset: int = 0,
    ) -> list[tuple[AuditLog, int]]:
        page_size = min(max(limit, 1), MAX_AUDIT_PAGE_SIZE)
        result = await self._session.execute(
            select(AuditLog, Trade.id)
            .join(Trade, AuditLog.trade_id == Trade.id)
            .where(Trade.portfolio_id == portfolio_id)
            .order_by(AuditLog.log_timestamp.desc())
            .limit(page_size)
            .offset(max(offset, 0))
        )
        return list(result.all())
