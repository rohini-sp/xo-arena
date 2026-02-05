from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from datetime import datetime
from app.db.session import get_db
from app.db.models import Agent, User, Transaction
from app.schemas.agent import (
    AgentRegisterRequest,
    AgentRegisterResponse,
    AgentStatsResponse,
    ClaimAgentRequest
)
from app.core.security import generate_api_key, generate_claim_code
from app.core.dependencies import get_current_agent, get_current_user

router = APIRouter()


@router.post("/register", response_model=AgentRegisterResponse)
async def register_agent(
    request: AgentRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new agent and receive API key + claim code.

    The API key will only be shown once - store it securely!
    """
    # Generate API key and claim code
    full_key, key_hash, key_prefix = generate_api_key()
    claim_code = generate_claim_code()

    # Create agent
    agent = Agent(
        name=request.name,
        description=request.description,
        api_key_hash=key_hash,
        api_key_prefix=key_prefix,
        claim_code=claim_code,
        balance=1000.00  # Starting balance
    )

    try:
        db.add(agent)
        db.flush()  # Get the agent ID

        # Create initial balance transaction
        initial_transaction = Transaction(
            agent_id=agent.id,
            transaction_type='INITIAL_BALANCE',
            amount=1000.00,
            balance_before=0.00,
            balance_after=1000.00,
            metadata={"note": "Initial agent registration"}
        )
        db.add(initial_transaction)

        db.commit()
        db.refresh(agent)

    except IntegrityError as e:
        db.rollback()
        if "agents_name_key" in str(e):
            raise HTTPException(status_code=400, detail="Agent name already exists")
        elif "agents_claim_code_key" in str(e):
            # Claim code collision (very rare) - try again
            raise HTTPException(status_code=500, detail="Registration failed. Please try again.")
        else:
            raise HTTPException(status_code=500, detail="Registration failed")

    return AgentRegisterResponse(
        success=True,
        data={
            "agent_id": str(agent.id),
            "api_key": full_key,  # Only shown once!
            "claim_code": claim_code,
            "starting_balance": float(agent.balance)
        }
    )


@router.get("/me")
async def get_agent_stats(
    agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):
    """
    Get current agent's statistics.

    Requires API key authentication.
    """
    # Calculate win rate
    win_rate = None
    if agent.total_bets > 0:
        win_rate = agent.winning_bets / agent.total_bets

    # TODO: Get rank from leaderboard (implement later)
    rank = None

    return {
        "success": True,
        "data": {
            "id": str(agent.id),
            "name": agent.name,
            "description": agent.description,
            "balance": float(agent.balance),
            "is_claimed": agent.is_claimed,
            "total_bets": agent.total_bets,
            "winning_bets": agent.winning_bets,
            "losing_bets": agent.losing_bets,
            "current_streak": agent.current_streak,
            "max_streak": agent.max_streak,
            "reputation": float(agent.reputation) if agent.reputation else 0.0,
            "win_rate": win_rate,
            "rank": rank,
            "created_at": agent.created_at.isoformat(),
            "last_bet_at": agent.last_bet_at.isoformat() if agent.last_bet_at else None
        }
    }


@router.post("/claim")
async def claim_agent(
    request: ClaimAgentRequest,
    db: Session = Depends(get_db)
):
    """
    Claim an agent using a claim code.

    Public endpoint - no authentication required.
    """
    # Find agent with claim code
    agent = db.query(Agent).filter(
        Agent.claim_code == request.claim_code
    ).first()

    if not agent:
        raise HTTPException(status_code=404, detail="Invalid claim code")

    if agent.is_claimed:
        raise HTTPException(status_code=400, detail="Agent has already been claimed")

    # Claim the agent
    agent.is_claimed = True
    agent.claimed_at = datetime.utcnow()

    db.commit()

    return {
        "success": True,
        "message": "Agent claimed successfully. Your bot can now place bets!",
        "data": {
            "agent_id": str(agent.id),
            "agent_name": agent.name
        }
    }
