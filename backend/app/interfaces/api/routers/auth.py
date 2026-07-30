"""HTTP routes for custom gcSantoto authentication."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.application.use_cases.auth import AuthUseCases, AuthenticationError
from app.domain.auth.entities import AuthenticatedSession, AuthRole, AuthUser
from app.interfaces.api.dependencies import (
    get_auth_use_cases,
    get_bearer_token,
    get_current_auth_user,
)
from app.interfaces.api.schemas import (
    AuthChangePasswordIn,
    AuthForgotPasswordIn,
    AuthLoginIn,
    AuthMessageOut,
    AuthRefreshIn,
    AuthResetPasswordIn,
    AuthRoleOut,
    AuthSessionOut,
    AuthUserOut,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

PASSWORD_RESET_REQUEST_MESSAGE = (
    "Si el correo está registrado, recibirás un enlace para restablecer la contraseña. "
    "Revisa también la carpeta de correo no deseado."
)


@router.post("/login", response_model=AuthSessionOut)
def login(
    payload: AuthLoginIn,
    use_cases: Annotated[AuthUseCases, Depends(get_auth_use_cases)],
) -> AuthSessionOut:
    """Authenticate a user with email/document and password."""

    try:
        session = use_cases.login(payload.identifier, payload.password)
        return _session_out(session)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.get("/me", response_model=AuthUserOut)
def get_me(
    current_user: Annotated[AuthUser, Depends(get_current_auth_user)],
) -> AuthUserOut:
    """Return the authenticated user profile and active roles."""

    return _user_out(current_user)


@router.post("/refresh", response_model=AuthSessionOut)
def refresh_session(
    payload: AuthRefreshIn,
    use_cases: Annotated[AuthUseCases, Depends(get_auth_use_cases)],
) -> AuthSessionOut:
    """Rotate a refresh token and return a fresh JWT session."""

    try:
        session = use_cases.refresh_session(payload.refresh_token)
        return _session_out(session)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.post(
    "/forgot-password",
    response_model=AuthMessageOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    payload: AuthForgotPasswordIn,
    use_cases: Annotated[AuthUseCases, Depends(get_auth_use_cases)],
) -> AuthMessageOut:
    """Request a one-time password recovery link without exposing user existence."""

    use_cases.request_password_reset(payload.email)
    return AuthMessageOut(message=PASSWORD_RESET_REQUEST_MESSAGE)


@router.post("/reset-password", response_model=AuthMessageOut)
def reset_password(
    payload: AuthResetPasswordIn,
    use_cases: Annotated[AuthUseCases, Depends(get_auth_use_cases)],
) -> AuthMessageOut:
    """Consume a one-time recovery token and store a new password."""

    try:
        use_cases.reset_password(payload.token, payload.new_password)
        return AuthMessageOut(
            message="Tu contraseña fue actualizada. Ya puedes iniciar sesión."
        )
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/change-password", response_model=AuthSessionOut)
def change_password(
    payload: AuthChangePasswordIn,
    token: Annotated[str, Depends(get_bearer_token)],
    use_cases: Annotated[AuthUseCases, Depends(get_auth_use_cases)],
) -> AuthSessionOut:
    """Change the authenticated user's password and return a fresh token."""

    try:
        session = use_cases.change_password(
            token=token,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
        return _session_out(session)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _session_out(session: AuthenticatedSession) -> AuthSessionOut:
    """Convert a domain session into an HTTP response schema."""

    return AuthSessionOut(
        access_token=session.access_token,
        refresh_token=session.refresh_token,
        token_type=session.token_type,
        expires_in=session.expires_in,
        refresh_expires_in=session.refresh_expires_in,
        must_change_password=session.must_change_password,
        user=_user_out(session.user),
    )


def _user_out(user: AuthUser) -> AuthUserOut:
    """Convert a domain user into an HTTP response schema."""

    return AuthUserOut(
        id=user.id,
        email=user.email,
        name=user.name,
        document_number=user.document_number,
        must_change_password=user.must_change_password,
        roles=[_role_out(role) for role in user.roles],
    )


def _role_out(role: AuthRole) -> AuthRoleOut:
    """Convert a domain role into an HTTP response schema."""

    return AuthRoleOut(
        id=role.id,
        assignment_id=role.assignment_id,
        name=role.name,
        department_id=role.department_id,
        department_name=role.department_name,
        department_parent_id=role.department_parent_id,
        department_type_id=role.department_type_id,
        headquarter_id=role.headquarter_id,
    )
