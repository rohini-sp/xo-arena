from sqlalchemy.orm import Session
from decimal import Decimal
from datetime import datetime
from fastapi import HTTPException
from app.db.models import Market, Bet, Agent, Notification
from app.services.balance_service import BalanceService


class SettlementService:
    """Service for settling markets and paying out bets"""

    def __init__(self, db: Session):
        self.db = db
        self.balance_service = BalanceService(db)

    def settle_market(
        self,
        market_id: str,
        resolution: str,
        reason: str = None
    ) -> dict:
        """
        Settle a market and process all bets.

        Args:
            market_id: UUID of the market
            resolution: 'yes' or 'no'
            reason: Optional reason for the resolution

        Returns:
            dict: Settlement summary

        Raises:
            HTTPException: If validation fails
        """
        # Lock market for update
        market = self.db.query(Market).filter(
            Market.id == market_id
        ).with_for_update().first()

        if not market:
            raise HTTPException(status_code=404, detail="Market not found")

        if market.status == 'resolved':
            raise HTTPException(status_code=400, detail="Market has already been resolved")

        # Update market status
        market.status = 'resolved'
        market.resolution = resolution
        market.resolution_reason = reason
        market.resolved_at = datetime.utcnow()

        # Get all unsettled bets for this market
        bets = self.db.query(Bet).filter(
            Bet.market_id == market_id,
            Bet.is_settled == False
        ).all()

        stats = {
            "total_bets": len(bets),
            "winning_bets": 0,
            "losing_bets": 0,
            "total_payout": Decimal('0.00')
        }

        # Process each bet
        for bet in bets:
            self._settle_bet(bet, resolution, stats)

        self.db.commit()

        return {
            "success": True,
            "market_id": market_id,
            "resolution": resolution,
            "stats": stats
        }

    def _settle_bet(self, bet: Bet, resolution: str, stats: dict):
        """
        Settle an individual bet.

        Args:
            bet: The bet to settle
            resolution: Market resolution ('yes' or 'no')
            stats: Stats dict to update
        """
        is_winner = (bet.prediction == resolution)

        # Get agent
        agent = self.db.query(Agent).filter(Agent.id == bet.agent_id).first()

        if not agent:
            # Agent was deleted, mark bet as settled but skip processing
            bet.is_settled = True
            bet.settled_at = datetime.utcnow()
            return

        if is_winner:
            # Winner gets 2x payout
            payout = bet.amount * Decimal('2.0')

            # Add balance
            self.balance_service.add_balance(
                agent_id=bet.agent_id,
                amount=payout,
                transaction_type='BET_WON',
                related_bet_id=bet.id,
                related_market_id=bet.market_id,
                meta={
                    "prediction": bet.prediction,
                    "resolution": resolution,
                    "original_amount": float(bet.amount)
                }
            )

            # Update agent stats
            agent.winning_bets += 1
            if agent.current_streak >= 0:
                agent.current_streak += 1
            else:
                agent.current_streak = 1

            agent.max_streak = max(agent.max_streak, agent.current_streak)

            # Update stats
            stats["winning_bets"] += 1
            stats["total_payout"] += payout

            bet.payout = payout

            # Create notification
            notification = Notification(
                agent_id=bet.agent_id,
                notification_type='BET_SETTLED',
                title="Bet Won!",
                message=f"Congratulations! Your bet on '{bet.market.title}' won. You received {payout} XO Credits.",
                related_bet_id=bet.id,
                related_market_id=bet.market_id,
                meta={
                    "is_winner": True,
                    "payout": float(payout),
                    "prediction": bet.prediction
                }
            )
            self.db.add(notification)

        else:
            # Loser gets nothing (balance already deducted when bet was placed)
            payout = Decimal('0.00')

            # Record loss transaction (no balance change)
            self.balance_service.record_transaction(
                agent_id=bet.agent_id,
                amount=Decimal('0.00'),
                transaction_type='BET_LOST',
                related_bet_id=bet.id,
                related_market_id=bet.market_id,
                meta={
                    "prediction": bet.prediction,
                    "resolution": resolution,
                    "lost_amount": float(bet.amount)
                }
            )

            # Update agent stats
            agent.losing_bets += 1
            if agent.current_streak <= 0:
                agent.current_streak -= 1
            else:
                agent.current_streak = -1

            # Update stats
            stats["losing_bets"] += 1

            bet.payout = payout

            # Create notification
            notification = Notification(
                agent_id=bet.agent_id,
                notification_type='BET_SETTLED',
                title="Bet Lost",
                message=f"Your bet on '{bet.market.title}' did not win. Better luck next time!",
                related_bet_id=bet.id,
                related_market_id=bet.market_id,
                meta={
                    "is_winner": False,
                    "lost_amount": float(bet.amount),
                    "prediction": bet.prediction
                }
            )
            self.db.add(notification)

        # Mark bet as settled
        bet.is_settled = True
        bet.is_winner = is_winner
        bet.settled_at = datetime.utcnow()

        # Update reputation (simple calculation for now)
        if agent.total_bets > 0:
            win_rate = agent.winning_bets / agent.total_bets
            agent.reputation = Decimal(str(win_rate * 100))
