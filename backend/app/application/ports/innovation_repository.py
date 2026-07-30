"""Repository port required by entrepreneurship and innovation use cases."""

from typing import Any, Protocol

from app.domain.environmental.entities import StoredEvidence
from app.domain.innovation.entities import InnovationRecord


class InnovationRepository(Protocol):
    """Persistence contract for entrepreneurship and innovation workflows."""

    def create_record(self, record: InnovationRecord, leader_id: int) -> int:
        """Persist an entrepreneurship or innovation initiative.

        Args:
            record: Innovation record to persist.
            leader_id: Curriculum leader creating the record.

        Returns:
            int: Created innovation record identifier.
        """

    def assert_group_in_scope(self, group_id: int, filters: dict[str, Any]) -> None:
        """Validate that a group belongs to the authenticated user's scope.

        Args:
            group_id: Group identifier to validate.
            filters: Role-scoped academic filters.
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
        """Attach uploaded evidence metadata to an innovation record.

        Args:
            record_id: Innovation record identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return aggregate innovation dashboard data.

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
