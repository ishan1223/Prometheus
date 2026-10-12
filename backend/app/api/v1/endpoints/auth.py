"""
Registration, login (OAuth2 password flow so /docs gets a working
"Authorize" button for free), and token refresh.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import get_auth_service
from app.schemas.auth import AccessToken, RefreshRequest, TokenPair
from app.schemas.user import UserCreate, UserRead
from app.services.auth_service import AuthError, AuthService

router = APIRouter()

AuthSvc = Annotated[AuthService, Depends(get_auth_service)]


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, auth_service: AuthSvc) -> UserRead:
    try:
        user = auth_service.register(payload)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
def login(
    auth_service: AuthSvc,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> TokenPair:
    try:
        return auth_service.login(email=form_data.username, password=form_data.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.post("/refresh", response_model=AccessToken)
def refresh(payload: RefreshRequest, auth_service: AuthSvc) -> AccessToken:
    try:
        access_token = auth_service.refresh(payload.refresh_token)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return AccessToken(access_token=access_token)
