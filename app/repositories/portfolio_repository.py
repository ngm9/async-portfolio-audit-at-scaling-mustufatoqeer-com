from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Portfolio, Trade


class PortfolioRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def exists(self, portfolio_id: int) -> bool:
        result = await self._session.execute(
            select(Portfolio.id).where(Portfolio.id == portfolio_id).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def get_summary_aggregates(
        self, portfolio_id: int
    ) -> tuple[int, float, list[str]]:
        row = await self._session.execute(
            select(
                func.count(Trade.id),
                func.coalesce(func.sum(Trade.amount), 0.0),
                func.coalesce(
                    func.array_agg(distinct(Trade.ticker)).filter(
                        Trade.ticker.isnot(None)
                    ),
                    [],
                ),
            ).where(Trade.portfolio_id == portfolio_id)
        )
        total_trades, total_amount, tickers_raw = row.one()
        tickers = sorted(tickers_raw) if tickers_raw else []
        return int(total_trades), float(total_amount), tickers
