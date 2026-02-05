from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class MarketCreateRequest(BaseModel):
    """Request to create a new market"""
    title: str = Field(..., min_length=1, max_length=255, description="Market title")
    description: str = Field(..., min_length=1, description="Market description")
    closes_at: Optional[datetime] = Field(None, description="When the market closes for betting")


class MarketResponse(BaseModel):
    """Market response"""
    id: str
    title: str
    description: str
    status: str
    resolution: Optional[str] = None
    resolution_reason: Optional[str] = None
    closes_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MarketListResponse(BaseModel):
    """List of markets response"""
    success: bool = True
    data: list[MarketResponse]


class MarketDetailResponse(BaseModel):
    """Detailed market information"""
    id: str
    title: str
    description: str
    status: str
    resolution: Optional[str] = None
    resolution_reason: Optional[str] = None
    closes_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    bet_count: int = 0
    total_volume: float = 0.0

    class Config:
        from_attributes = True


class ResolveMarketRequest(BaseModel):
    """Request to resolve a market"""
    resolution: str = Field(..., pattern="^(yes|no)$", description="Market resolution (yes or no)")
    reason: Optional[str] = Field(None, description="Reason for the resolution")
