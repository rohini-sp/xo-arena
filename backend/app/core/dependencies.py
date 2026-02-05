from fastapi import Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional
from app.db.session import get_db
from app.db.models import Agent, User
from app.core.security import verify_api_key, decode_access_token

security = HTTPBearer()


async def get_current_agent(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Agent:
    """
    Dependency to get the current authenticated agent from API key.

    Args:
        credentials: Bearer token credentials
        db: Database session

    Returns:
        Agent: The authenticated agent

    Raises:
        HTTPException: If authentication fails
    """
    token = credentials.credentials

    # Find agent with matching API key hash
    agents = db.query(Agent).all()

    for agent in agents:
        if verify_api_key(token, agent.api_key_hash):
            return agent

    raise HTTPException(status_code=401, detail="Invalid API key")


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.

    Args:
        authorization: Bearer token from Authorization header
        db: Database session

    Returns:
        User: The authenticated user

    Raises:
        HTTPException: If authentication fails
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")

    # Extract token from "Bearer <token>" format
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid authentication scheme")
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    # Decode JWT token
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Get user email from token
    email = payload.get("sub")
    if not email:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    # Find user in database
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


async def get_current_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to get the current admin user.

    Args:
        current_user: The currently authenticated user

    Returns:
        User: The admin user

    Raises:
        HTTPException: If user is not an admin
    """
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")

    return current_user


async def get_claimed_agent(
    agent: Agent = Depends(get_current_agent)
) -> Agent:
    """
    Dependency to ensure the agent is claimed.
    Used for endpoints that require claimed status (like placing bets).

    Args:
        agent: The current authenticated agent

    Returns:
        Agent: The claimed agent

    Raises:
        HTTPException: If agent is not claimed
    """
    if not agent.is_claimed:
        raise HTTPException(
            status_code=403,
            detail="Agent must be claimed before performing this action. Please ask your human to claim you."
        )

    return agent
