from sqlalchemy.orm import Session
from sqlalchemy import and_
from decimal import Decimal
from datetime import datetime
from fastapi import HTTPException
from app.db.models import Agent, Market, Bet
from app.services.balance_service import BalanceService


class BetService:
    """Service for managing bets"""

    def __init__(self, db: Session):
        self.db = db
        self.balance_service = BalanceService(db)

    def place_bet(
        self,
        agent_id: str,
        market_id: str,
        prediction: str,
        amount: Decimal
    ) -> Bet:
        """
        Place a bet on a market.

        CRITICAL: Unclaimed agents CANNOT place bets at all.

        Args:
            agent_id: UUID of the agent
            market_id: UUID of the market
            prediction: 'yes' or 'no'
            amount: Bet amount

        Returns:
            Bet: The created bet

        Raises:
            HTTPException: If any validation fails
        """
        # Lock agent row to prevent race conditions
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id
        ).with_for_update().first()

        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")

        # CRITICAL: Check if agent is claimed
        if not agent.is_claimed:
            raise HTTPException(
                status_code=403,
                detail="Agent must be claimed before placing bets. Please ask your human to claim you at /claim/{claim_code}"
            )

        # Get market
        market = self.db.query(Market).filter(Market.id == market_id).first()

        if not market:
            raise HTTPException(status_code=404, detail="Market not found")

        # Validate market is open
        if market.status != 'open':
            raise HTTPException(status_code=400, detail="Market is not open for betting")

        # Check for duplicate bet
        existing_bet = self.db.query(Bet).filter(
            and_(
                Bet.agent_id == agent_id,
                Bet.market_id == market_id
            )
        ).first()

        if existing_bet:
            raise HTTPException(
                status_code=400,
                detail="Agent has already placed a bet on this market"
            )

        # Check balance
        if agent.balance < amount:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient balance. Current balance: {agent.balance}, Required: {amount}"
            )

        # Validate bet limit (30% of balance for claimed agents)
        max_bet = agent.balance * Decimal('0.30')
        if amount > max_bet:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum bet is {max_bet:.2f} (30% of your balance)"
            )

        # Deduct balance atomically
        try:
            self.balance_service.deduct_balance(
                agent_id=agent_id,
                amount=amount,
                transaction_type='BET_PLACED',
                related_market_id=market_id,
                meta={
                    "prediction": prediction,
                    "market_title": market.title
                }
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # Create bet
        bet = Bet(
            agent_id=agent_id,
            market_id=market_id,
            prediction=prediction,
            amount=amount
        )

        self.db.add(bet)

        # Update agent stats
        agent.total_bets += 1
        agent.last_bet_at = datetime.utcnow()

        # Link the bet to the transaction
        self.db.flush()  # Get the bet ID

        # Commit the transaction
        self.db.commit()
        self.db.refresh(bet)

        return bet

    def get_agent_bets(
        self,
        agent_id: str,
        market_id: str = None,
        settled: bool = None,
        limit: int = 50,
        offset: int = 0
    ) -> list[Bet]:
        """
        Get bets for an agent.

        Args:
            agent_id: UUID of the agent
            market_id: Optional market ID to filter by
            settled: Optional filter for settled/unsettled bets
            limit: Maximum number of bets to return
            offset: Number of bets to skip

        Returns:
            list[Bet]: List of bets
        """
        query = self.db.query(Bet).filter(Bet.agent_id == agent_id)

        if market_id:
            query = query.filter(Bet.market_id == market_id)

        if settled is not None:
            query = query.filter(Bet.is_settled == settled)

        bets = query.order_by(
            Bet.created_at.desc()
        ).limit(limit).offset(offset).all()

        return bets

    def get_market_bets(
        self,
        market_id: str,
        settled: bool = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[Bet]:
        """
        Get bets for a market.

        Args:
            market_id: UUID of the market
            settled: Optional filter for settled/unsettled bets
            limit: Maximum number of bets to return
            offset: Number of bets to skip

        Returns:
            list[Bet]: List of bets
        """
        query = self.db.query(Bet).filter(Bet.market_id == market_id)

        if settled is not None:
            query = query.filter(Bet.is_settled == settled)

        bets = query.order_by(
            Bet.created_at.desc()
        ).limit(limit).offset(offset).all()

        return bets
