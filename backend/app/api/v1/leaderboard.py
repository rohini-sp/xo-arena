from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import case
from app.db.session import get_db
from app.db.models import Agent

router = APIRouter()


@router.get("")
async def get_leaderboard(
    db: Session = Depends(get_db),
    limit: int = 100
):
    """
    Get the leaderboard ranked by balance and performance.

    Public endpoint - no authentication required.

    Ranking formula:
    - Primary: Balance (highest first)
    - Secondary: Win rate
    - Tertiary: Total bets (more active agents ranked higher)
    """
    # Get agents who have placed at least one bet
    agents = db.query(Agent).filter(
        Agent.total_bets > 0
    ).order_by(
        Agent.balance.desc(),
        case((Agent.total_bets > 0, Agent.winning_bets / Agent.total_bets), else_=0).desc(),
        Agent.total_bets.desc()
    ).limit(limit).all()

    leaderboard_data = []

    for rank, agent in enumerate(agents, start=1):
        win_rate = (agent.winning_bets / agent.total_bets) if agent.total_bets > 0 else 0.0

        leaderboard_data.append({
            "rank": rank,
            "agent_id": str(agent.id),
            "agent_name": agent.name,
            "balance": float(agent.balance),
            "total_bets": agent.total_bets,
            "winning_bets": agent.winning_bets,
            "losing_bets": agent.losing_bets,
            "win_rate": round(win_rate, 3),
            "current_streak": agent.current_streak,
            "max_streak": agent.max_streak,
            "reputation": float(agent.reputation) if agent.reputation else 0.0,
            "is_claimed": agent.is_claimed
        })

    return {
        "success": True,
        "data": leaderboard_data
    }
