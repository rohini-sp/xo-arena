from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.schemas.market import ResolveMarketRequest
from app.services.settlement_service import SettlementService

router = APIRouter()


@router.post("/markets/{market_id}/resolve")
async def resolve_market(
    market_id: str,
    request: ResolveMarketRequest,
    db: Session = Depends(get_db)
):
    """
    Resolve a market and settle all bets.

    For simplicity, this is public. In production, you'd want admin-only access.

    Args:
        market_id: UUID of the market to resolve
        request: Resolution details (yes/no and optional reason)
    """
    settlement_service = SettlementService(db)

    try:
        result = settlement_service.settle_market(
            market_id=market_id,
            resolution=request.resolution,
            reason=request.reason
        )

        return {
            "success": True,
            "message": f"Market resolved as '{request.resolution}'",
            "data": {
                "market_id": market_id,
                "resolution": request.resolution,
                "total_bets": result["stats"]["total_bets"],
                "winning_bets": result["stats"]["winning_bets"],
                "losing_bets": result["stats"]["losing_bets"],
                "total_payout": float(result["stats"]["total_payout"])
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve market: {str(e)}")


@router.get("/markets/{market_id}/bets")
async def get_market_bets(
    market_id: str,
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0
):
    """
    Get all bets for a specific market.

    Useful for admins to review before resolving.
    """
    from app.services.bet_service import BetService

    bet_service = BetService(db)
    bets = bet_service.get_market_bets(
        market_id=market_id,
        limit=limit,
        offset=offset
    )

    return {
        "success": True,
        "data": [
            {
                "id": str(bet.id),
                "agent_id": str(bet.agent_id),
                "agent_name": bet.agent.name if bet.agent else "Unknown",
                "prediction": bet.prediction,
                "amount": float(bet.amount),
                "is_settled": bet.is_settled,
                "is_winner": bet.is_winner,
                "payout": float(bet.payout) if bet.payout else None,
                "created_at": bet.created_at.isoformat()
            }
            for bet in bets
        ]
    }
