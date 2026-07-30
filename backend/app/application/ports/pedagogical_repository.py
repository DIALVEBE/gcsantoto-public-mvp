"""Repository port required by pedagogical strategy use cases."""

from typing import Any, Protocol

from app.domain.environmental.entities import StoredEvidence
from app.domain.pedagogical.entities import ClassroomProject, PedagogicalRecord, PedagogicalStrategy


class PedagogicalRepository(Protocol):
    """Persistence contract for pedagogical follow-up workflows."""

    def list_strategies(self) -> list[PedagogicalStrategy]:
        """Return active strategy catalog items.

        Returns:
            list[PedagogicalStrategy]: Strategies available for teacher selection.
        """

    def get_strategy(self, strategy_id: int) -> PedagogicalStrategy | None:
        """Return one strategy catalog item.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            PedagogicalStrategy | None: Strategy when found and active.
        """

    def create_record(self, record: PedagogicalRecord, teacher_id: int) -> int:
        """Persist a pedagogical strategy application.

        Args:
            record: Pedagogical record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created pedagogical record identifier.
        """

    def create_classroom_project(self, project: ClassroomProject, teacher_id: int) -> int:
        """Persist a classroom project reported by a teacher.

        Args:
            project: Classroom project to persist.
            teacher_id: Teacher creating the project.

        Returns:
            int: Created classroom project identifier.
        """

    def get_group_teacher_id_for_scope(self, group_id: int, filters: dict[str, Any]) -> int:
        """Return the assigned teacher for a group inside an authorized scope.

        Args:
            group_id: Group identifier to resolve.
            filters: Role-scoped academic filters.

        Returns:
            int: Teacher assigned to the group.
        """

    def attach_evidence(
        self,
        record_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach uploaded evidence metadata to a pedagogical record.

        Args:
            record_id: Pedagogical record identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def attach_classroom_project_evidence(
        self,
        project_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach uploaded evidence metadata to a classroom project.

        Args:
            project_id: Classroom project identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return aggregate pedagogical dashboard data.

        Args:
            filters: Dashboard/report filters.

        Returns:
            dict[str, Any]: KPI and chart data.
        """

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return available filters for dashboards and reports.

        Args:
            filters: Optional role-scoped academic filters.

        Returns:
            dict[str, Any]: Filter options.
        """
