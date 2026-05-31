import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AUDIT_EVENT_TRADE_EXECUTED, TRADE_STATUS_EXECUTED
from app.models.models import AuditLog, Trade


class TradeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def exists(self, trade_id: int) -> bool:
        result = await self._session.execute(
            select(Trade.id).where(Trade.id == trade_id).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def create_trade_with_audit(
        self,
        *,
        portfolio_id: int,
        ticker: str,
        side: str,
        amount: float,
        price: float,
    ) -> Trade:
        """Atomically persist trade and compliance audit in one transaction."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        trade = Trade(
            portfolio_id=portfolio_id,
            ticker=ticker,
            side=side,
            amount=amount,
            price=price,
            trade_time=now,
            status=TRADE_STATUS_EXECUTED,
        )
        self._session.add(trade)
        await self._session.flush()

        audit = AuditLog(
            trade_id=trade.id,
            event_type=AUDIT_EVENT_TRADE_EXECUTED,
            event_data={
                "msg": "Executed trade",
                "trade_id": trade.id,
                "portfolio_id": portfolio_id,
                "ticker": ticker,
                "side": side,
                "amount": amount,
                "price": price,
                "recorded_at": now.isoformat(),
            },
            log_timestamp=now,
        )
        self._session.add(audit)
        await self._session.commit()
        await self._session.refresh(trade)
        return trade
