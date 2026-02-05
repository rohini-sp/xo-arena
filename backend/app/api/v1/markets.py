from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from app.db.session import get_db
from app.db.models import Market, Bet
from app.schemas.market import MarketCreateRequest, MarketResponse, MarketDetailResponse

router = APIRouter()


@router.get("")
async def list_markets(
    status: Optional[str] = Query(None, pattern="^(open|closed|resolved)$"),
    db: Session = Depends(get_db),
    limit: int = 50,
    offset: int = 0
):
    """
    List markets with optional status filter.

    Public endpoint - no authentication required.

    Args:
        status: Filter by status (open, closed, resolved)
        limit: Maximum number of markets to return
        offset: Number of markets to skip
    """
    query = db.query(Market)

    if status:
        query = query.filter(Market.status == status)

    markets = query.order_by(Market.created_at.desc()).limit(limit).offset(offset).all()

    return {
        "success": True,
        "data": [
            {
                "id": str(market.id),
                "title": market.title,
                "description": market.description,
                "status": market.status,
                "resolution": market.resolution,
                "closes_at": market.closes_at.isoformat() if market.closes_at else None,
                "resolved_at": market.resolved_at.isoformat() if market.resolved_at else None,
                "created_at": market.created_at.isoformat()
            }
            for market in markets
        ]
    }


@router.get("/{market_id}")
async def get_market(
    market_id: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific market.

    Public endpoint - no authentication required.
    """
    market = db.query(Market).filter(Market.id == market_id).first()

    if not market:
        raise HTTPException(status_code=404, detail="Market not found")

    # Get bet statistics
    bet_count = db.query(func.count(Bet.id)).filter(Bet.market_id == market_id).scalar() or 0
    total_volume = db.query(func.sum(Bet.amount)).filter(Bet.market_id == market_id).scalar() or 0.0

    return {
        "success": True,
        "data": {
            "id": str(market.id),
            "title": market.title,
            "description": market.description,
            "status": market.status,
            "resolution": market.resolution,
            "resolution_reason": market.resolution_reason,
            "closes_at": market.closes_at.isoformat() if market.closes_at else None,
            "resolved_at": market.resolved_at.isoformat() if market.resolved_at else None,
            "created_at": market.created_at.isoformat(),
            "bet_count": bet_count,
            "total_volume": float(total_volume)
        }
    }


@router.post("")
async def create_market(
    request: MarketCreateRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new market.

    For simplicity, this is public. In production, you'd want admin-only access.
    """
    market = Market(
        title=request.title,
        description=request.description,
        closes_at=request.closes_at,
        status='open'
    )

    db.add(market)
    db.commit()
    db.refresh(market)

    return {
        "success": True,
        "message": "Market created successfully",
        "data": {
            "id": str(market.id),
            "title": market.title,
            "description": market.description,
            "status": market.status,
            "closes_at": market.closes_at.isoformat() if market.closes_at else None,
            "created_at": market.created_at.isoformat()
        }
    }
