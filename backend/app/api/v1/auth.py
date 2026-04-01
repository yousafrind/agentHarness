from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, get_current_user

router = APIRouter()


@router.post("/verify")
async def verify_token(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    return {
        "user_id": current_user.user_id,
        "tenant_id": current_user.tenant_id,
        "email": current_user.email,
        "role": current_user.role,
    }
