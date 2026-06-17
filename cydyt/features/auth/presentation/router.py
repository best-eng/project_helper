"""Auth HTTP routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from cydyt.core.deps import get_container

from .dependencies import get_current_user_id
from .schemas import (
    AuthResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    SignInRequest,
    SignUpRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=201)
def sign_up(body: SignUpRequest, container=Depends(get_container)):
    user, token = container.sign_up.execute(
        email=body.email, password=body.password, display_name=body.display_name
    )
    return AuthResponse(access_token=token, user=UserResponse.from_entity(user))


@router.post("/signin", response_model=AuthResponse)
def sign_in(body: SignInRequest, container=Depends(get_container)):
    user, token = container.sign_in.execute(email=body.email, password=body.password)
    return AuthResponse(access_token=token, user=UserResponse.from_entity(user))


@router.post("/password-reset")
def request_password_reset(body: PasswordResetRequest, container=Depends(get_container)):
    token = container.request_password_reset.execute(body.email)
    response = {"message": "If the account exists, a reset token has been issued."}
    # Never expose reset tokens in production — in dev we return it for convenience
    # since there is no email delivery wired up.
    if token and container.debug_reset_tokens:
        response["reset_token"] = token
    return response


@router.post("/password-reset/confirm")
def confirm_password_reset(body: PasswordResetConfirm, container=Depends(get_container)):
    container.reset_password.execute(token=body.token, new_password=body.new_password)
    return {"message": "Password updated"}


@router.get("/me", response_model=UserResponse)
def me(user_id: str = Depends(get_current_user_id), container=Depends(get_container)):
    return UserResponse.from_entity(container.get_current_user.execute(user_id))
