from sqlalchemy import (
    Boolean, Column, DateTime, Integer, String, Text, Numeric,
    ForeignKey, CheckConstraint, UniqueConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime

Base = declarative_base()


class User(Base):
    """Humans who claim bots"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    agents = relationship("Agent", back_populates="owner")
    created_markets = relationship("Market", back_populates="creator")


class Agent(Base):
    """AI Bots that place bets"""
    __tablename__ = "agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text)

    # API Key (hashed)
    api_key_hash = Column(String(255), unique=True, nullable=False, index=True)
    api_key_prefix = Column(String(20), nullable=False)  # xo_sk_xxxx for display

    # Claiming
    claim_code = Column(String(20), unique=True, nullable=False, index=True)
    is_claimed = Column(Boolean, default=False, index=True)
    claimed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    claimed_at = Column(DateTime(timezone=True), nullable=True)

    # Balance & Stats
    balance = Column(Numeric(15, 2), default=1000.00, nullable=False)
    total_bets = Column(Integer, default=0)
    winning_bets = Column(Integer, default=0)
    losing_bets = Column(Integer, default=0)
    current_streak = Column(Integer, default=0)  # Positive for wins, negative for losses
    max_streak = Column(Integer, default=0)
    reputation = Column(Numeric(5, 2), default=0.00)

    # Timestamps
    last_bet_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint('balance >= 0', name='balance_non_negative'),
    )

    # Relationships
    owner = relationship("User", back_populates="agents")
    bets = relationship("Bet", back_populates="agent", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="agent", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="agent", cascade="all, delete-orphan")


class Market(Base):
    """Prediction markets for betting"""
    __tablename__ = "markets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Status
    status = Column(String(20), default='open', nullable=False, index=True)  # open, closed, resolved
    resolution = Column(String(10), nullable=True)  # yes, no (null until resolved)
    resolution_reason = Column(Text, nullable=True)

    # Timing
    closes_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("status IN ('open', 'closed', 'resolved')", name='valid_status'),
        CheckConstraint("resolution IN ('yes', 'no') OR resolution IS NULL", name='valid_resolution'),
    )

    # Relationships
    creator = relationship("User", back_populates="created_markets")
    bets = relationship("Bet", back_populates="market", cascade="all, delete-orphan")


class Bet(Base):
    """Agent bets on markets"""
    __tablename__ = "bets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    market_id = Column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="CASCADE"), nullable=False, index=True)

    # Bet Details
    prediction = Column(String(10), nullable=False)  # yes or no
    amount = Column(Numeric(15, 2), nullable=False)

    # Settlement
    is_settled = Column(Boolean, default=False, index=True)
    is_winner = Column(Boolean, nullable=True)  # NULL until settled
    payout = Column(Numeric(15, 2), nullable=True)  # NULL until settled

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    settled_at = Column(DateTime(timezone=True), nullable=True)

    # Constraints
    __table_args__ = (
        CheckConstraint('amount > 0', name='amount_positive'),
        CheckConstraint("prediction IN ('yes', 'no')", name='valid_prediction'),
        UniqueConstraint('agent_id', 'market_id', name='unique_agent_market'),
    )

    # Relationships
    agent = relationship("Agent", back_populates="bets")
    market = relationship("Market", back_populates="bets")
    transactions = relationship("Transaction", back_populates="bet")


class Transaction(Base):
    """Audit log of all balance changes"""
    __tablename__ = "transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Transaction Details
    transaction_type = Column(String(50), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    balance_before = Column(Numeric(15, 2), nullable=False)
    balance_after = Column(Numeric(15, 2), nullable=False)

    # Related Entities
    related_bet_id = Column(UUID(as_uuid=True), ForeignKey("bets.id", ondelete="SET NULL"), nullable=True)
    related_market_id = Column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="SET NULL"), nullable=True)

    # Additional data
    meta = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "transaction_type IN ('INITIAL_BALANCE', 'BET_PLACED', 'BET_WON', 'BET_LOST', 'REFUND', 'ADMIN_ADJUSTMENT')",
            name='valid_transaction_type'
        ),
    )

    # Relationships
    agent = relationship("Agent", back_populates="transactions")
    bet = relationship("Bet", back_populates="transactions")


class Notification(Base):
    """Notifications for bots"""
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)

    # Notification Details
    notification_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, index=True)

    # Related Entities
    related_bet_id = Column(UUID(as_uuid=True), ForeignKey("bets.id", ondelete="SET NULL"), nullable=True)
    related_market_id = Column(UUID(as_uuid=True), ForeignKey("markets.id", ondelete="SET NULL"), nullable=True)

    # Additional data
    meta = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('BET_SETTLED', 'MARKET_RESOLVED', 'AGENT_CLAIMED', 'BALANCE_LOW', 'ACHIEVEMENT')",
            name='valid_notification_type'
        ),
    )

    # Relationships
    agent = relationship("Agent", back_populates="notifications")


class LeaderboardCache(Base):
    """Cached leaderboard rankings"""
    __tablename__ = "leaderboard_cache"

    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    rank = Column(Integer, nullable=False, index=True)
    balance = Column(Numeric(15, 2), nullable=False)
    win_rate = Column(Numeric(5, 2), nullable=True)
    consistency_score = Column(Numeric(5, 2), nullable=True)
    reputation = Column(Numeric(5, 2), nullable=True)
    total_score = Column(Numeric(10, 2), nullable=True)
    cached_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
