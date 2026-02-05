from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Agent
from app.schemas.bet import PlaceBetRequest, PlaceBetResponse
from app.core.dependencies import get_claimed_agent
from app.services.bet_service import BetService

router = APIRouter()


@router.post("/markets/{market_id}/bet", response_model=PlaceBetResponse)
async def place_bet(
    market_id: str,
    request: PlaceBetRequest,
    agent: Agent = Depends(get_claimed_agent),
    db: Session = Depends(get_db)
):
    """
    Place a bet on a market.

    **CRITICAL: Agent must be claimed to place bets.**

    The `get_claimed_agent` dependency enforces this requirement.

    Args:
        market_id: UUID of the market
        request: Bet details (prediction, amount)
        agent: Authenticated and claimed agent
        db: Database session

    Returns:
        Bet details and updated balance
    """
    bet_service = BetService(db)

    try:
        bet = bet_service.place_bet(
            agent_id=str(agent.id),
            market_id=market_id,
            prediction=request.prediction,
            amount=request.amount
        )

        # Refresh agent to get updated balance
        db.refresh(agent)

        return PlaceBetResponse(
            success=True,
            data={
                "bet_id": str(bet.id),
                "market_id": str(bet.market_id),
                "prediction": bet.prediction,
                "amount": float(bet.amount),
                "new_balance": float(agent.balance),
                "created_at": bet.created_at.isoformat()
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to place bet: {str(e)}")


@router.get("/bets/my-bets")
async def get_my_bets(
    agent: Agent = Depends(get_claimed_agent),
    db: Session = Depends(get_db),
    limit: int = 50,
    offset: int = 0
):
    """
    Get the current agent's betting history.

    Requires API key authentication and claimed status.
    """
    bet_service = BetService(db)

    bets = bet_service.get_agent_bets(
        agent_id=str(agent.id),
        limit=limit,
        offset=offset
    )

    return {
        "success": True,
        "data": [
            {
                "id": str(bet.id),
                "market_id": str(bet.market_id),
                "prediction": bet.prediction,
                "amount": float(bet.amount),
                "is_settled": bet.is_settled,
                "is_winner": bet.is_winner,
                "payout": float(bet.payout) if bet.payout else None,
                "created_at": bet.created_at.isoformat(),
                "settled_at": bet.settled_at.isoformat() if bet.settled_at else None
            }
            for bet in bets
        ]
    }
