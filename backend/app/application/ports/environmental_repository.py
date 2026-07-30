"""Repository port required by environmental use cases."""

from typing import Any, Protocol

from app.domain.environmental.entities import EnvironmentalRecord, StoredEvidence


class EnvironmentalRepository(Protocol):
    """Persistence contract for environmental follow-up workflows."""

    def create_record(self, record: EnvironmentalRecord, teacher_id: int) -> int:
        """Persist an environmental record.

        Args:
            record: Environmental record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created environmental record identifier.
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
        """Attach uploaded evidence metadata to an environmental record.

        Args:
            record_id: Environmental record identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return aggregate environmental dashboard data.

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
