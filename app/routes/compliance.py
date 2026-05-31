from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import DEFAULT_AUDIT_PAGE_SIZE, MAX_AUDIT_PAGE_SIZE
from app.database import get_db
from app.exceptions import PortfolioNotFoundError
from app.logging_config import get_logger
from app.http_errors import portfolio_not_found
from app.schemas.schemas import ComplianceAuditRecord
from app.services.audit_service import AuditService

logger = get_logger(__name__)
router = APIRouter(tags=["compliance"])


@router.get(
    "/portfolio/{portfolio_id}/audit-trail",
    response_model=list[ComplianceAuditRecord],
    summary="Regulatory audit trail for a portfolio",
    description=(
        "Returns paginated audit events for all trades in a portfolio, "
        "newest first. Intended for compliance review and export workflows."
    ),
)
async def get_portfolio_audit_trail(
    portfolio_id: int,
    limit: int = Query(DEFAULT_AUDIT_PAGE_SIZE, ge=1, le=MAX_AUDIT_PAGE_SIZE),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[ComplianceAuditRecord]:
    try:
        records = await AuditService(db).get_portfolio_audit_trail(
            portfolio_id, limit=limit, offset=offset
        )
        logger.info(
            "compliance_audit_trail portfolio_id=%s count=%s offset=%s",
            portfolio_id,
            len(records),
            offset,
        )
        return records
    except PortfolioNotFoundError as exc:
        raise portfolio_not_found(exc) from exc
