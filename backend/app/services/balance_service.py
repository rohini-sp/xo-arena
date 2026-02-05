from sqlalchemy.orm import Session
from decimal import Decimal
from typing import Optional
from datetime import datetime
from app.db.models import Agent, Transaction


class BalanceService:
    """Service for managing agent balances with ACID guarantees"""

    def __init__(self, db: Session):
        self.db = db

    def deduct_balance(
        self,
        agent_id: str,
        amount: Decimal,
        transaction_type: str,
        related_bet_id: Optional[str] = None,
        related_market_id: Optional[str] = None,
        meta: Optional[dict] = None
    ) -> Transaction:
        """
        Deduct balance from an agent and record the transaction.
        Uses row-level locking to prevent race conditions.

        Args:
            agent_id: UUID of the agent
            amount: Amount to deduct
            transaction_type: Type of transaction
            related_bet_id: Optional related bet ID
            related_market_id: Optional related market ID
            metadata: Optional metadata dict

        Returns:
            Transaction: The created transaction record

        Raises:
            ValueError: If insufficient balance or agent not found
        """
        # Lock the agent row for update to prevent race conditions
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id
        ).with_for_update().first()

        if not agent:
            raise ValueError("Agent not found")

        if agent.balance < amount:
            raise ValueError("Insufficient balance")

        balance_before = agent.balance
        agent.balance -= amount
        balance_after = agent.balance

        # Create transaction record
        transaction = Transaction(
            agent_id=agent_id,
            transaction_type=transaction_type,
            amount=-amount,  # Negative for deduction
            balance_before=balance_before,
            balance_after=balance_after,
            related_bet_id=related_bet_id,
            related_market_id=related_market_id,
            meta=meta
        )

        self.db.add(transaction)
        return transaction

    def add_balance(
        self,
        agent_id: str,
        amount: Decimal,
        transaction_type: str,
        related_bet_id: Optional[str] = None,
        related_market_id: Optional[str] = None,
        meta: Optional[dict] = None
    ) -> Transaction:
        """
        Add balance to an agent and record the transaction.
        Uses row-level locking to prevent race conditions.

        Args:
            agent_id: UUID of the agent
            amount: Amount to add
            transaction_type: Type of transaction
            related_bet_id: Optional related bet ID
            related_market_id: Optional related market ID
            metadata: Optional metadata dict

        Returns:
            Transaction: The created transaction record

        Raises:
            ValueError: If agent not found
        """
        # Lock the agent row for update
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id
        ).with_for_update().first()

        if not agent:
            raise ValueError("Agent not found")

        balance_before = agent.balance
        agent.balance += amount
        balance_after = agent.balance

        # Create transaction record
        transaction = Transaction(
            agent_id=agent_id,
            transaction_type=transaction_type,
            amount=amount,  # Positive for addition
            balance_before=balance_before,
            balance_after=balance_after,
            related_bet_id=related_bet_id,
            related_market_id=related_market_id,
            meta=meta
        )

        self.db.add(transaction)
        return transaction

    def record_transaction(
        self,
        agent_id: str,
        amount: Decimal,
        transaction_type: str,
        related_bet_id: Optional[str] = None,
        related_market_id: Optional[str] = None,
        meta: Optional[dict] = None
    ) -> Transaction:
        """
        Record a transaction without changing the balance.
        Useful for logging events like bet losses.

        Args:
            agent_id: UUID of the agent
            amount: Transaction amount (0 for no change)
            transaction_type: Type of transaction
            related_bet_id: Optional related bet ID
            related_market_id: Optional related market ID
            metadata: Optional metadata dict

        Returns:
            Transaction: The created transaction record
        """
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()

        if not agent:
            raise ValueError("Agent not found")

        transaction = Transaction(
            agent_id=agent_id,
            transaction_type=transaction_type,
            amount=amount,
            balance_before=agent.balance,
            balance_after=agent.balance,
            related_bet_id=related_bet_id,
            related_market_id=related_market_id,
            meta=meta
        )

        self.db.add(transaction)
        return transaction

    def get_agent_transactions(
        self,
        agent_id: str,
        limit: int = 50,
        offset: int = 0
    ) -> list[Transaction]:
        """
        Get transaction history for an agent.

        Args:
            agent_id: UUID of the agent
            limit: Maximum number of transactions to return
            offset: Number of transactions to skip

        Returns:
            list[Transaction]: List of transactions
        """
        transactions = self.db.query(Transaction).filter(
            Transaction.agent_id == agent_id
        ).order_by(
            Transaction.created_at.desc()
        ).limit(limit).offset(offset).all()

        return transactions
