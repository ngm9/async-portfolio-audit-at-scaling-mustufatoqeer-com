class TradingAppError(Exception):
    """Base error for domain failures."""


class PortfolioNotFoundError(TradingAppError):
    def __init__(self, portfolio_id: int) -> None:
        self.portfolio_id = portfolio_id
        super().__init__(f"Portfolio {portfolio_id} not found")


class TradeNotFoundError(TradingAppError):
    def __init__(self, trade_id: int) -> None:
        self.trade_id = trade_id
        super().__init__(f"Trade {trade_id} not found")
