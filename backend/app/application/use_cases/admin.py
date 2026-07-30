"""Application workflows for gcSantoto administration."""

import csv
import io
from typing import Any

from app.application.ports.admin_repository import AdminRepository
from app.application.ports.password_hasher import PasswordHasher


class AdminValidationError(ValueError):
    """Raised when an administrator operation violates a business rule."""


class AdminUseCases:
    """Coordinates administrator operations without exposing database details."""

    def __init__(self, repository: AdminRepository, password_hasher: PasswordHasher) -> None:
        self.repository = repository
        self.password_hasher = password_hasher

    def get_summary(self) -> dict[str, int]:
        """Return counts used by the administrator dashboard."""

        return self.repository.get_summary()

    def list_users(self, search: str | None = None, active: bool | None = None) -> list[dict[str, Any]]:
        """Return users filtered by text and activation state."""

        return self.repository.list_users(search.strip() if search else None, active)

    def create_user(self, data: dict[str, Any], actor_id: int) -> dict[str, Any]:
        """Create a user with document-number initial password and forced change."""

        document_number = str(data.get("document_number", "")).strip()
        if not document_number:
            raise AdminValidationError("Document number is required to create the initial password.")
        password_hash = self.password_hasher.hash(document_number)
        return self.repository.create_user(data, password_hash, actor_id)

    def update_user(self, user_id: int, data: dict[str, Any], actor_id: int) -> dict[str, Any]:
        """Update editable profile and activation fields for one user."""

        if user_id == actor_id and data.get("active") is False:
            raise AdminValidationError("Administrators cannot deactivate their own active session account.")
        updated = self.repository.update_user(user_id, data, actor_id)
        if updated is None:
            raise AdminValidationError("User was not found.")
        return updated

    def reset_user_password(self, user_id: int, actor_id: int) -> None:
        """Reset a user password to their document and force first-login change."""

        user = self.repository.get_user(user_id)
        if user is None or not user.get("document_number"):
            raise AdminValidationError("The user needs a document number before resetting the password.")
        if not self.repository.reset_user_password(
            user_id, self.password_hasher.hash(str(user["document_number"])), actor_id
        ):
            raise AdminValidationError("User was not found.")

    def list_roles(self) -> list[dict[str, Any]]:
        """Return active roles available for assignment."""

        return self.repository.list_roles()

    def list_departments(self) -> list[dict[str, Any]]:
        """Return active institutional units available as role scopes."""

        return self.repository.list_departments()

    def assign_role(self, user_id: int, role_id: int, department_id: int, actor_id: int) -> dict[str, Any]:
        """Create or reactivate one scoped role assignment."""

        return self.repository.assign_role(user_id, role_id, department_id, actor_id)

    def deactivate_assignment(self, user_id: int, assignment_id: int, actor_id: int) -> None:
        """Soft-deactivate one role assignment owned by the requested user."""

        if user_id == actor_id:
            raise AdminValidationError("Administrators cannot remove their own role assignments.")
        if not self.repository.deactivate_assignment(user_id, assignment_id, actor_id):
            raise AdminValidationError("Role assignment was not found.")

    def get_academic_structure(self) -> dict[str, list[dict[str, Any]]]:
        """Return the complete academic hierarchy needed by administrator forms."""

        return self.repository.get_academic_structure()

    def create_academic_entity(
        self,
        entity_type: str,
        data: dict[str, Any],
        actor_id: int,
    ) -> dict[str, Any]:
        """Validate and create one allowlisted academic structure entity."""

        normalized = self._normalize_academic_data(entity_type, data)
        return self.repository.create_academic_entity(entity_type, normalized, actor_id)

    def update_academic_entity(
        self,
        entity_type: str,
        entity_id: int,
        data: dict[str, Any],
        actor_id: int,
    ) -> dict[str, Any]:
        """Validate and update one allowlisted academic structure entity."""

        if entity_id <= 0:
            raise AdminValidationError("A valid academic entity identifier is required.")
        normalized = self._normalize_academic_data(entity_type, data)
        result = self.repository.update_academic_entity(entity_type, entity_id, normalized, actor_id)
        if result is None:
            raise AdminValidationError("The academic entity was not found.")
        return result

    def set_academic_entity_status(
        self,
        entity_type: str,
        entity_id: int,
        active: bool,
        actor_id: int,
    ) -> None:
        """Activate or deactivate one academic catalog row without deleting history."""

        if entity_id <= 0:
            raise AdminValidationError("A valid academic entity identifier is required.")
        if not self.repository.set_academic_entity_status(entity_type, entity_id, active, actor_id):
            raise AdminValidationError("The academic entity was not found.")

    def import_academic_csv(
        self,
        entity_type: str,
        filename: str,
        content: bytes,
        dry_run: bool,
        actor_id: int,
    ) -> dict[str, Any]:
        """Validate or import one UTF-8 CSV file using the same rules as manual creation."""

        if len(content) > 5 * 1024 * 1024:
            raise AdminValidationError("CSV files cannot exceed 5 MB.")
        try:
            decoded = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise AdminValidationError("The CSV file must use UTF-8 encoding.") from exc
        reader = csv.DictReader(io.StringIO(decoded))
        if not reader.fieldnames:
            raise AdminValidationError("The CSV file must include a header row.")
        raw_rows = list(reader)
        if not raw_rows:
            raise AdminValidationError("The CSV file does not contain data rows.")
        if len(raw_rows) > 5000:
            raise AdminValidationError("A single CSV import cannot exceed 5000 rows.")

        normalized_rows: list[dict[str, Any]] = []
        validation_errors: list[dict[str, Any]] = []
        for row_number, row in enumerate(raw_rows, start=2):
            try:
                normalized_rows.append(self._normalize_academic_data(entity_type, row))
            except AdminValidationError as exc:
                validation_errors.append({"row": row_number, "message": str(exc)})
        if validation_errors:
            return {
                "batch_id": None,
                "entity_type": entity_type,
                "dry_run": dry_run,
                "status": "failed",
                "total_rows": len(raw_rows),
                "successful_rows": 0,
                "failed_rows": len(validation_errors),
                "errors": validation_errors[:100],
            }
        return self.repository.import_academic_rows(
            entity_type,
            normalized_rows,
            actor_id,
            filename,
            dry_run,
        )

    @staticmethod
    def _normalize_academic_data(entity_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """Coerce form or CSV values and enforce required fields per entity type."""

        requirements = {
            "departments": {"name", "code", "email", "headquarter_id", "process_id", "department_type_id"},
            "programs": {"name", "faculty_id", "snies_code", "academic_level", "formation_level_id", "modality_id"},
            "study_plans": {"name", "program_id", "credits", "subjects", "semesters", "creation_year"},
            "areas": {"name", "study_plan_id"},
            "subjects": {"name", "area_id", "curriculum_term_id", "credits", "hours_aw", "hours_iw", "subject_type", "subject_modality", "subject_component"},
            "curriculum_terms": {"study_plan_id", "term_number", "name"},
            "academic_periods": {"year", "period", "name"},
            "cohorts": {"program_id", "study_plan_id", "code"},
            "term_offerings": {"cohort_id", "curriculum_term_id", "academic_period_id"},
            "subject_offerings": {"cohort_term_offering_id", "subject_id"},
            "groups": {"subject_offering_id", "name", "teacher_id"},
            "student_programs": {"student_id", "cohort_id"},
            "enrollments": {"group_id", "student_id"},
        }
        if entity_type not in requirements:
            raise AdminValidationError("Unsupported academic entity type.")

        integer_fields = {
            "headquarter_id", "process_id", "department_parent", "department_type_id", "faculty_id",
            "snies_code", "single_registration", "formation_level_id", "modality_id", "program_id",
            "credits", "subjects", "semesters", "creation_year", "study_plan_id", "area_id",
            "curriculum_term_id", "hours_aw", "hours_iw", "subject_modality", "requirements",
            "year", "period", "admission_period_id", "cohort_id", "academic_period_id",
            "cohort_term_offering_id", "subject_id", "subject_offering_id", "teacher_id",
            "student_id", "group_id", "term_number",
        }
        normalized: dict[str, Any] = {}
        for key, value in data.items():
            if isinstance(value, str):
                value = value.strip()
            if value in ("", None):
                normalized[key] = None
            elif key in integer_fields:
                try:
                    normalized[key] = int(value)
                except (TypeError, ValueError) as exc:
                    raise AdminValidationError(f"{key} must be an integer.") from exc
            elif key == "active":
                normalized[key] = str(value).lower() in {"true", "1", "yes", "si", "sí"}
            else:
                normalized[key] = value

        missing = sorted(field for field in requirements[entity_type] if normalized.get(field) is None)
        if missing:
            raise AdminValidationError(f"Missing required fields: {', '.join(missing)}.")
        normalized.setdefault("active", True)
        normalized.setdefault("entry_profile", None)
        return normalized
