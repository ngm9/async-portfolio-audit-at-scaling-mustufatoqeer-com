from fastapi import HTTPException

from app.exceptions import PortfolioNotFoundError


def portfolio_not_found(exc: PortfolioNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))
