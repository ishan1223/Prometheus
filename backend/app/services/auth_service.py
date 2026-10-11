"""
Authentication business logic: registration, login, token refresh.

Endpoints stay thin (parse request -> call service -> return response);
all the actual rules live here so they're unit-testable without spinning
up FastAPI at all.
"""
import uuid

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
    InvalidTokenError,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenPair
from app.schemas.user import UserCreate


class AuthError(Exception):
    """Raised for any auth failure the endpoint should turn into a 4xx."""


class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def register(self, payload: UserCreate) -> User:
        if self.user_repository.email_exists(payload.email):
            raise AuthError("A user with this email already exists.")

        user = User(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
        )
        return self.user_repository.create(user)

    def authenticate(self, email: str, password: str) -> User:
        user = self.user_repository.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthError("Incorrect email or password.")
        if not user.is_active:
            raise AuthError("This account has been deactivated.")
        return user

    def login(self, email: str, password: str) -> TokenPair:
        user = self.authenticate(email, password)
        return TokenPair(
            access_token=create_access_token(str(user.id), {"role": user.role.value}),
            refresh_token=create_refresh_token(str(user.id)),
        )

    def refresh(self, refresh_token: str) -> str:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = uuid.UUID(payload["sub"])
        except (InvalidTokenError, ValueError) as exc:
            raise AuthError("Invalid or expired refresh token.") from exc

        user = self.user_repository.get(user_id)
        if user is None or not user.is_active:
            raise AuthError("User no longer exists or is inactive.")

        return create_access_token(str(user.id), {"role": user.role.value})
