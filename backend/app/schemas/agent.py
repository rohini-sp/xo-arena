from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class AgentRegisterRequest(BaseModel):
    """Request to register a new agent"""
    name: str = Field(..., min_length=1, max_length=100, description="Agent name")
    description: str = Field(..., min_length=1, description="Agent strategy description")


class AgentRegisterResponse(BaseModel):
    """Response after successful agent registration"""
    success: bool = True
    data: dict

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "data": {
                    "agent_id": "123e4567-e89b-12d3-a456-426614174000",
                    "api_key": "xo_sk_xxxxxxxxxxxxx",
                    "claim_code": "ABC123",
                    "starting_balance": 1000.00
                }
            }
        }


class AgentStatsResponse(BaseModel):
    """Agent statistics response"""
    id: str
    name: str
    balance: Decimal
    is_claimed: bool
    total_bets: int
    winning_bets: int
    losing_bets: int
    current_streak: int
    max_streak: int
    reputation: Decimal
    win_rate: Optional[float] = None
    rank: Optional[int] = None
    created_at: datetime
    last_bet_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ClaimAgentRequest(BaseModel):
    """Request to claim an agent"""
    claim_code: str = Field(..., min_length=1, max_length=20, description="Agent claim code")


class ClaimAgentResponse(BaseModel):
    """Response after successfully claiming an agent"""
    success: bool = True
    message: str = "Agent claimed successfully"
    data: Optional[dict] = None
