"""Repository port required by Saber Pro use cases."""

from typing import Any, Protocol

from app.domain.environmental.entities import StoredEvidence
from app.domain.saber_pro.entities import SaberProRecord, SaberProSkill


class SaberProRepository(Protocol):
    """Persistence contract for Saber Pro follow-up workflows."""

    def list_skills(self) -> list[SaberProSkill]:
        """Return active Saber Pro skills.

        Returns:
            list[SaberProSkill]: Skills available for optional classification.
        """

    def get_skill(self, skill_id: int) -> SaberProSkill | None:
        """Return one Saber Pro skill.

        Args:
            skill_id: Skill identifier.

        Returns:
            SaberProSkill | None: Skill when found and active.
        """

    def create_record(self, record: SaberProRecord, teacher_id: int) -> int:
        """Persist a Saber Pro strategy record.

        Args:
            record: Saber Pro record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created Saber Pro record identifier.
        """

    def get_group_teacher_id_for_scope(self, group_id: int, filters: dict[str, Any]) -> int:
        """Return the teacher assigned to a group within role-scoped filters.

        Args:
            group_id: Group identifier to resolve.
            filters: Role-scoped academic filters.

        Returns:
            int: Teacher assigned to the group.
        """

    def assert_program_in_scope(self, program_id: int, filters: dict[str, Any]) -> None:
        """Validate that a program belongs to the authenticated user's scope.

        Args:
            program_id: Program identifier to validate.
            filters: Role-scoped academic filters.
        """

    def attach_evidence(
        self,
        record_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach uploaded evidence metadata to a Saber Pro record.

        Args:
            record_id: Saber Pro record identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return aggregate Saber Pro dashboard data.

        Args:
            filters: Dashboard/report filters.

        Returns:
            dict[str, Any]: KPI and chart data.
        """

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return available filters for dashboards and reports.

        Args:
            filters: Optional role-scoped filters.

        Returns:
            dict[str, Any]: Filter options.
        """
