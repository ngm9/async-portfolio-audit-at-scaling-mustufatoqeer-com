from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import PortfolioNotFoundError
from app.repositories.audit_repository import AuditRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas.schemas import AuditLogOut, ComplianceAuditRecord


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self._audit_repo = AuditRepository(session)
        self._portfolio_repo = PortfolioRepository(session)

    async def get_logs_for_trade(self, trade_id: int) -> list[AuditLogOut]:
        logs = await self._audit_repo.list_by_trade_id(trade_id)
        return [_to_audit_out(log) for log in logs]

    async def get_portfolio_audit_trail(
        self, portfolio_id: int, *, limit: int, offset: int
    ) -> list[ComplianceAuditRecord]:
        if not await self._portfolio_repo.exists(portfolio_id):
            raise PortfolioNotFoundError(portfolio_id)

        rows = await self._audit_repo.list_portfolio_audit_trail(
            portfolio_id, limit=limit, offset=offset
        )
        return [
            ComplianceAuditRecord(
                trade_id=trade_id,
                audit_id=log.id,
                event_type=log.event_type,
                log_timestamp=str(log.log_timestamp),
                event_data=log.event_data,
            )
            for log, trade_id in rows
        ]


def _to_audit_out(log) -> AuditLogOut:
    return AuditLogOut(
        id=log.id,
        event_type=log.event_type,
        log_timestamp=str(log.log_timestamp),
        event_data=log.event_data,
    )
