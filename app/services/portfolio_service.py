from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.portfolio_repository import PortfolioRepository
from app.schemas.schemas import PortfolioSummary


class PortfolioService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = PortfolioRepository(session)

    async def get_summary(self, portfolio_id: int) -> PortfolioSummary:
        total_trades, total_amount, tickers = await self._repo.get_summary_aggregates(
            portfolio_id
        )
        return PortfolioSummary(
            portfolio_id=portfolio_id,
            total_trades=total_trades,
            total_amount=total_amount,
            tickers=tickers,
        )
