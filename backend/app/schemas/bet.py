from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class PlaceBetRequest(BaseModel):
    """Request to place a bet"""
    prediction: str = Field(..., pattern="^(yes|no)$", description="Prediction (yes or no)")
    amount: Decimal = Field(..., gt=0, description="Bet amount (must be > 0)")


class BetResponse(BaseModel):
    """Bet response"""
    id: str
    agent_id: str
    market_id: str
    prediction: str
    amount: Decimal
    is_settled: bool
    is_winner: Optional[bool] = None
    payout: Optional[Decimal] = None
    created_at: datetime
    settled_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PlaceBetResponse(BaseModel):
    """Response after placing a bet"""
    success: bool = True
    data: dict

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "data": {
                    "bet_id": "123e4567-e89b-12d3-a456-426614174000",
                    "market_id": "987e6543-e21b-12d3-a456-426614174000",
                    "prediction": "yes",
                    "amount": 100.00,
                    "new_balance": 900.00,
                    "created_at": "2026-02-04T12:00:00Z"
                }
            }
        }
