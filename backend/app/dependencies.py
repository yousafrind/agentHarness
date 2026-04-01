from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone, timedelta

from app.db.session import get_session
from app.db.supabase import get_supabase_client

bearer = HTTPBearer()


class CurrentUser:
    def __init__(self, user_id: str, tenant_id: str, email: str, role: str):
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.email = email
        self.role = role


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> CurrentUser:
    token = credentials.credentials
    supabase = get_supabase_client()
    try:
        response = supabase.auth.get_user(token)
        if not response.user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        user = response.user
        tenant_id = user.user_metadata.get("tenant_id", user.id)
        role = user.user_metadata.get("role", "member")
        return CurrentUser(
            user_id=str(user.id),
            tenant_id=str(tenant_id),
            email=user.email or "",
            role=role,
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def require_role(*roles: str):
    def checker(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return checker


async def get_db(session: AsyncSession = Depends(get_session)) -> AsyncSession:
    return session


async def check_quota(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    """Check monthly LLM usage quota. Returns HTTP 402 if exceeded."""
    from app.models.llm_usage import LLMUsage
    from app.models.tenant import Tenant

    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == current_user.tenant_id)
    )
    tenant = tenant_result.scalar_one_or_none()
    if not tenant:
        return current_user  # New tenant, allow

    quota_tokens = tenant.settings.get("quota_tokens")
    if not quota_tokens:
        return current_user  # No quota set

    # Sum tokens this calendar month
    month_start = datetime.now(tz=timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    result = await db.execute(
        select(func.sum(LLMUsage.tokens_in + LLMUsage.tokens_out)).where(
            LLMUsage.tenant_id == current_user.tenant_id,
            LLMUsage.created_at >= month_start,
        )
    )
    used = int(result.scalar() or 0)

    if used >= int(quota_tokens):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Monthly token quota ({quota_tokens:,}) exceeded. Please upgrade your plan.",
        )
    return current_user
