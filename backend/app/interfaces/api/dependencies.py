"""FastAPI dependencies for application use cases."""

from collections.abc import Generator

from sqlalchemy.orm import Session
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.use_cases.auth import AuthUseCases, AuthenticationError
from app.application.use_cases.admin import AdminUseCases
from app.application.use_cases.environmental import EnvironmentalUseCases
from app.application.use_cases.innovation import InnovationUseCases
from app.application.use_cases.internationalization import InternationalizationUseCases
from app.application.use_cases.pedagogical import PedagogicalUseCases
from app.application.use_cases.saber_pro import SaberProUseCases
from app.application.use_cases.sea import SeaUseCases
from app.application.use_cases.syllabus import SyllabusUseCases
from app.core.config import get_settings
from app.core.database import get_db_session
from app.domain.auth.entities import AuthUser
from app.infrastructure.database.auth_repository import PostgresAuthRepository
from app.infrastructure.database.admin_repository import PostgresAdminRepository
from app.infrastructure.database.environmental_repository import PostgresEnvironmentalRepository
from app.infrastructure.database.innovation_repository import PostgresInnovationRepository
from app.infrastructure.database.internationalization_repository import (
    PostgresInternationalizationRepository,
)
from app.infrastructure.database.pedagogical_repository import PostgresPedagogicalRepository
from app.infrastructure.database.saber_pro_repository import PostgresSaberProRepository
from app.infrastructure.database.sea_repository import PostgresSeaRepository
from app.infrastructure.database.syllabus_repository import PostgresSyllabusRepository
from app.infrastructure.email.smtp_email_sender import SmtpEmailSender
from app.infrastructure.reports.environmental_word_report import DocxEnvironmentalReportGenerator
from app.infrastructure.reports.innovation_word_report import DocxInnovationReportGenerator
from app.infrastructure.reports.internationalization_word_report import (
    DocxInternationalizationReportGenerator,
)
from app.infrastructure.reports.pedagogical_word_report import DocxPedagogicalReportGenerator
from app.infrastructure.reports.saber_pro_word_report import DocxSaberProReportGenerator
from app.infrastructure.reports.sea_excel_report import XlsxSeaReportGenerator
from app.infrastructure.reports.sea_word_report import DocxSeaReportGenerator
from app.infrastructure.reports.syllabus_word_report import DocxSyllabusReportGenerator
from app.infrastructure.security.bcrypt_password_hasher import BcryptPasswordHasher
from app.infrastructure.security.jwt_token_service import JwtTokenService
from app.infrastructure.storage.local_file_storage import LocalFileStorage


bearer_scheme = HTTPBearer(auto_error=False)

ADMIN_ROLES = frozenset({"Admin"})
HIGH_LEVEL_CONSULT_ROLES = frozenset(
    {
        "Admin",
        "Rector",
        "Vicerrector Académico",
        "Director DEA",
        "Decano División",
        "Decano Facultad",
    }
)
ACADEMIC_CONSULT_ROLES = HIGH_LEVEL_CONSULT_ROLES | frozenset(
    {
        "Docente Currículo",
        "Docente",
    }
)
SEA_CONSULT_ROLES = ACADEMIC_CONSULT_ROLES | frozenset({"Docente SEA"})
SYLLABUS_MANAGER_ROLES = frozenset(
    {
        "Admin",
        "Docente Currículo",
    }
)
SYLLABUS_QUESTION_BANK_MANAGER_ROLES = frozenset({"Director DEA"})
TEACHER_ENTRY_ROLES = frozenset({"Docente"})
SEA_ENTRY_ROLES = frozenset({"Admin", "Docente SEA"})
INNOVATION_ENTRY_ROLES = frozenset({"Docente"})
STUDENT_ROLES = frozenset({"Admin", "Estudiante"})


def get_admin_use_cases() -> Generator[AdminUseCases, None, None]:
    """Build administrator use cases for one request."""

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        yield AdminUseCases(PostgresAdminRepository(session), BcryptPasswordHasher())
    finally:
        session.close()


def get_auth_use_cases() -> Generator[AuthUseCases, None, None]:
    """Build authentication use cases for one request.

    Yields:
        AuthUseCases: Use case service wired to PostgreSQL and security adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresAuthRepository(session)
        password_hasher = BcryptPasswordHasher()
        token_service = JwtTokenService(
            secret_key=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
            access_token_expire_minutes=settings.jwt_access_token_expire_minutes,
        )
        email_sender = SmtpEmailSender(
            host=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_password.get_secret_value(),
            from_email=settings.smtp_from_email or settings.smtp_user,
            from_name=settings.smtp_from_name,
            use_tls=settings.smtp_use_tls,
            delivery_override=settings.password_reset_delivery_override,
        )
        yield AuthUseCases(
            repository,
            password_hasher,
            token_service,
            refresh_token_expire_days=settings.jwt_refresh_token_expire_days,
            email_sender=email_sender,
            frontend_reset_password_url=settings.frontend_reset_password_url,
            password_reset_token_expire_minutes=settings.password_reset_token_expire_minutes,
            password_reset_min_interval_seconds=settings.password_reset_min_interval_seconds,
        )
    finally:
        session.close()


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Extract the bearer token from the Authorization header.

    Args:
        credentials: HTTP bearer credentials parsed by FastAPI.

    Returns:
        str: Raw JWT token.
    """

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


def get_current_auth_user(
    token: str = Depends(get_bearer_token),
    use_cases: AuthUseCases = Depends(get_auth_use_cases),
) -> AuthUser:
    """Return the current authenticated user from a valid JWT.

    Args:
        token: Raw bearer token.
        use_cases: Authentication use cases.

    Returns:
        AuthUser: Current authenticated user.
    """

    try:
        return use_cases.get_current_user(token)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_ready_user(
    current_user: AuthUser = Depends(get_current_auth_user),
    active_role_assignment_id: int | None = Header(default=None, alias="X-Active-Role-Assignment-Id"),
) -> AuthUser:
    """Return an authenticated user who has already changed the initial password.

    Args:
        current_user: User resolved from the bearer token.
        active_role_assignment_id: Role assignment selected by the user, when provided.

    Returns:
        AuthUser: Authenticated user ready to use protected modules.
    """

    if current_user.must_change_password:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change is required before using protected modules.",
        )
    if not isinstance(active_role_assignment_id, int):
        if len(current_user.roles) > 1:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Select one active role before using protected modules.",
            )
        return current_user

    selected_roles = [
        role for role in current_user.roles if role.assignment_id == active_role_assignment_id
    ]
    if not selected_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The selected role is not assigned to the authenticated user.",
        )
    return AuthUser(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        document_number=current_user.document_number,
        password_hash=current_user.password_hash,
        must_change_password=current_user.must_change_password,
        password_changed_at=current_user.password_changed_at,
        roles=selected_roles,
    )


def user_has_any_role(user: AuthUser, allowed_roles: set[str] | frozenset[str]) -> bool:
    """Check whether a user has any allowed role.

    Args:
        user: Authenticated user.
        allowed_roles: Role names accepted by a route.

    Returns:
        bool: True when the user has at least one accepted role.
    """

    user_roles = {role.name for role in user.roles}
    return bool(user_roles & set(allowed_roles))


def require_roles(*allowed_roles: str):
    """Build a FastAPI dependency that enforces role-based access.

    Args:
        allowed_roles: Role names accepted by the route.

    Returns:
        Callable dependency returning the authenticated user.
    """

    allowed = frozenset(allowed_roles)

    def _dependency(current_user: AuthUser = Depends(get_current_ready_user)) -> AuthUser:
        """Validate that the current user has one of the accepted roles."""

        if not user_has_any_role(current_user, allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return current_user

    return _dependency


def apply_academic_scope(user: AuthUser, filters: dict[str, object], module: str = "academic") -> dict[str, object]:
    """Apply row-level data scope to dashboard/report filters.

    Args:
        user: Authenticated user.
        filters: User-provided filters.
        module: Module name used for module-specific scoping.

    Returns:
        dict[str, object]: Filters restricted to the user's institutional scope.
    """

    scoped_filters = dict(filters)
    if user_has_any_role(user, ADMIN_ROLES):
        return scoped_filters

    if module == "sea" and user_has_any_role(user, {"Docente SEA"}):
        scoped_filters["responsible_user_id"] = user.id
        faculty_id = _first_role_value(user, {"Docente SEA"}, "department_id")
        if faculty_id is not None:
            scoped_filters["faculty_id"] = faculty_id
        return scoped_filters

    if user_has_any_role(user, {"Rector", "Vicerrector Académico", "Director DEA"}):
        headquarter_id = _required_role_value(
            user,
            {"Rector", "Vicerrector Académico", "Director DEA"},
            "headquarter_id",
            "The active institutional role does not have an assigned headquarters.",
        )
        scoped_filters["headquarter_id"] = headquarter_id
        return scoped_filters

    if user_has_any_role(user, {"Decano División"}):
        division_id = _required_role_value(
            user,
            {"Decano División"},
            "department_id",
            "The active division dean role does not have an assigned division.",
        )
        scoped_filters["division_id"] = division_id
        return scoped_filters

    if user_has_any_role(user, {"Decano Facultad", "Docente Currículo"}):
        faculty_id = _required_role_value(
            user,
            {"Decano Facultad", "Docente Currículo"},
            "department_id",
            "The active faculty role does not have an assigned faculty.",
        )
        scoped_filters["faculty_id"] = faculty_id
        return scoped_filters

    if user_has_any_role(user, {"Docente"}):
        scoped_filters["teacher_id"] = user.id
        return scoped_filters

    return scoped_filters


def _first_role_value(user: AuthUser, role_names: set[str], attribute: str) -> int | None:
    """Return the first non-empty value for an attribute in matching roles."""

    for role in user.roles:
        if role.name in role_names:
            value = getattr(role, attribute)
            if value is not None:
                return int(value)
    return None


def _required_role_value(
    user: AuthUser,
    role_names: set[str],
    attribute: str,
    error_detail: str,
) -> int:
    """Return required role scope metadata or reject an unsafe unscoped request."""

    value = _first_role_value(user, role_names, attribute)
    if value is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=error_detail)
    return value


def get_syllabus_use_cases() -> Generator[SyllabusUseCases, None, None]:
    """Build syllabus use cases for one request.

    Yields:
        SyllabusUseCases: Use case service wired to PostgreSQL and DOCX adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        repository = PostgresSyllabusRepository(session)
        report_generator = DocxSyllabusReportGenerator()
        yield SyllabusUseCases(repository, report_generator)
    finally:
        session.close()


def get_environmental_use_cases() -> Generator[EnvironmentalUseCases, None, None]:
    """Build environmental use cases for one request.

    Yields:
        EnvironmentalUseCases: Use case service wired to PostgreSQL, local file
        storage, and DOCX report adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresEnvironmentalRepository(session)
        file_storage = _build_file_storage(settings)
        report_generator = DocxEnvironmentalReportGenerator()
        yield EnvironmentalUseCases(repository, file_storage, report_generator)
    finally:
        session.close()


def get_pedagogical_use_cases() -> Generator[PedagogicalUseCases, None, None]:
    """Build pedagogical use cases for one request.

    Yields:
        PedagogicalUseCases: Use case service wired to PostgreSQL, local file
        storage, and DOCX report adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresPedagogicalRepository(session)
        file_storage = _build_file_storage(settings)
        report_generator = DocxPedagogicalReportGenerator()
        yield PedagogicalUseCases(repository, file_storage, report_generator)
    finally:
        session.close()


def get_internationalization_use_cases() -> Generator[InternationalizationUseCases, None, None]:
    """Build internationalization use cases for one request.

    Yields:
        InternationalizationUseCases: Use case service wired to PostgreSQL,
        local file storage, and DOCX report adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresInternationalizationRepository(session)
        file_storage = _build_file_storage(settings)
        report_generator = DocxInternationalizationReportGenerator()
        yield InternationalizationUseCases(repository, file_storage, report_generator)
    finally:
        session.close()


def get_saber_pro_use_cases() -> Generator[SaberProUseCases, None, None]:
    """Build Saber Pro use cases for one request.

    Yields:
        SaberProUseCases: Use case service wired to PostgreSQL, local file
        storage, and DOCX report adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresSaberProRepository(session)
        file_storage = _build_file_storage(settings)
        report_generator = DocxSaberProReportGenerator()
        yield SaberProUseCases(repository, file_storage, report_generator)
    finally:
        session.close()


def get_innovation_use_cases() -> Generator[InnovationUseCases, None, None]:
    """Build innovation use cases for one request.

    Yields:
        InnovationUseCases: Use case service wired to PostgreSQL, local file
        storage, and DOCX report adapters.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresInnovationRepository(session)
        file_storage = _build_file_storage(settings)
        report_generator = DocxInnovationReportGenerator()
        yield InnovationUseCases(repository, file_storage, report_generator)
    finally:
        session.close()


def get_sea_use_cases() -> Generator[SeaUseCases, None, None]:
    """Build SEA use cases for one request.

    Yields:
        SeaUseCases: Use case service wired to PostgreSQL, local file storage,
        and the official XLSX report adapter.
    """

    session_generator = get_db_session()
    session: Session = next(session_generator)
    try:
        settings = get_settings()
        repository = PostgresSeaRepository(session)
        file_storage = _build_file_storage(settings)
        excel_report_generator = XlsxSeaReportGenerator()
        word_report_generator = DocxSeaReportGenerator()
        yield SeaUseCases(repository, file_storage, excel_report_generator, word_report_generator)
    finally:
        session.close()


def _build_file_storage(settings) -> LocalFileStorage:
    """Build local evidence storage with the configured upload size limit."""

    return LocalFileStorage(
        settings.storage_path,
        max_file_size_bytes=settings.max_evidence_file_size_mb * 1024 * 1024,
    )
