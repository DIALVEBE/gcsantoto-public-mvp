"""Repository port required by SEA route use cases."""

from typing import Any, Protocol

from app.domain.environmental.entities import StoredEvidence
from app.domain.sea.entities import SeaReport


class SeaRepository(Protocol):
    """Persistence contract for SEA route workflows."""

    def upsert_report(self, report: SeaReport, created_by_user_id: int) -> int:
        """Create or replace a SEA report for one program and period.

        Args:
            report: SEA report with nested official-format sections.
            created_by_user_id: User creating or replacing the report.

        Returns:
            int: SEA report identifier.
        """

    def attach_evidence(
        self,
        report_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach uploaded evidence metadata to a SEA report.

        Args:
            report_id: SEA report identifier.
            evidence: Stored file metadata.
            uploaded_by_user_id: User who uploaded the file.

        Returns:
            int: Created evidence metadata identifier.
        """

    def get_report(self, report_id: int) -> dict[str, Any]:
        """Return one SEA report with nested sections.

        Args:
            report_id: SEA report identifier.

        Returns:
            dict[str, Any]: SEA report data.
        """

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return aggregate SEA dashboard data.

        Args:
            filters: Dashboard/report filters.

        Returns:
            dict[str, Any]: KPI and chart data.
        """

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return available filters for dashboards and reports.

        Args:
            filters: Role-scoped filters applied to option queries.

        Returns:
            dict[str, Any]: Filter options.
        """

    def get_study_plan_entry_profile(self, study_plan_id: int, filters: dict[str, Any]) -> dict[str, Any]:
        """Return one study-plan entry profile inside an authorized scope."""

    def update_study_plan_entry_profile(self, study_plan_id: int, entry_profile: str | None, actor_id: int, filters: dict[str, Any]) -> dict[str, Any]:
        """Update the entry profile for one study plan inside an authorized scope."""

    def assert_program_in_scope(self, program_id: int, filters: dict[str, Any]) -> None:
        """Validate that a program belongs to the authenticated user's scope.

        Args:
            program_id: Program identifier to validate.
            filters: Role-scoped academic filters.
        """
