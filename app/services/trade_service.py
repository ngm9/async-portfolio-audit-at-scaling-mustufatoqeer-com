from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import PortfolioNotFoundError
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.trade_repository import TradeRepository
from app.schemas.schemas import TradeOut, TradeSummary


class TradeService:
    def __init__(self, session: AsyncSession) -> None:
        self._portfolio_repo = PortfolioRepository(session)
        self._trade_repo = TradeRepository(session)

    async def execute_trade(
        self, portfolio_id: int, trade_input: TradeSummary
    ) -> TradeOut:
        if not await self._portfolio_repo.exists(portfolio_id):
            raise PortfolioNotFoundError(portfolio_id)

        trade = await self._trade_repo.create_trade_with_audit(
            portfolio_id=portfolio_id,
            ticker=trade_input.ticker,
            side=trade_input.side,
            amount=trade_input.amount,
            price=trade_input.price,
        )
        return TradeOut(
            id=trade.id,
            portfolio_id=trade.portfolio_id,
            ticker=trade.ticker,
            side=trade.side,
            amount=trade.amount,
            price=trade.price,
            trade_time=str(trade.trade_time),
            status=trade.status,
        )
