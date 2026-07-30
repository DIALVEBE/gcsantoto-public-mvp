"""PostgreSQL repository for SEA route follow-up."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.environmental.entities import StoredEvidence
from app.domain.sea.entities import SeaReport
from app.infrastructure.database.filter_option_queries import get_sea_filter_options


class PostgresSeaRepository:
    """PostgreSQL implementation for SEA route persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_report(self, report: SeaReport, created_by_user_id: int) -> int:
        """Create or update a SEA report and its official-format rows.

        Args:
            report: SEA report with nested moment and improvement rows.
            created_by_user_id: User creating or updating the report.

        Returns:
            int: SEA report identifier.
        """

        self._assert_program_exists(report.program_id)
        if report.study_plan_id is not None:
            self._assert_study_plan_belongs_to_program(report.study_plan_id, report.program_id)
        if report.responsible_user_id is not None:
            self._assert_user_exists(report.responsible_user_id)

        report_id = self.session.execute(
            text(
                """
                INSERT INTO sea_reports (
                    year,
                    period,
                    academic_period,
                    program_id,
                    study_plan_id,
                    responsible_user_id,
                    program_level,
                    report_date,
                    curriculum_committee_act_url,
                    sea_test_question_bank_id,
                    sea_test_survey_id,
                    evaluation_observations,
                    meta_conclusions,
                    meta_observations,
                    created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :year,
                    :period,
                    :academic_period,
                    :program_id,
                    :study_plan_id,
                    :responsible_user_id,
                    :program_level,
                    :report_date,
                    :curriculum_committee_act_url,
                    :sea_test_question_bank_id,
                    :sea_test_survey_id,
                    :evaluation_observations,
                    :meta_conclusions,
                    :meta_observations,
                    :created_by_user_id,
                    :created_by_user_id
                )
                ON CONFLICT (year, period, program_id)
                DO UPDATE SET
                    academic_period = EXCLUDED.academic_period,
                    study_plan_id = EXCLUDED.study_plan_id,
                    responsible_user_id = EXCLUDED.responsible_user_id,
                    program_level = EXCLUDED.program_level,
                    report_date = EXCLUDED.report_date,
                    curriculum_committee_act_url = EXCLUDED.curriculum_committee_act_url,
                    sea_test_question_bank_id = EXCLUDED.sea_test_question_bank_id,
                    sea_test_survey_id = EXCLUDED.sea_test_survey_id,
                    evaluation_observations = EXCLUDED.evaluation_observations,
                    meta_conclusions = EXCLUDED.meta_conclusions,
                    meta_observations = EXCLUDED.meta_observations,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                RETURNING id
                """
            ),
            {
                "year": report.year,
                "period": report.period,
                "academic_period": report.academic_period,
                "program_id": report.program_id,
                "study_plan_id": report.study_plan_id,
                "responsible_user_id": report.responsible_user_id,
                "program_level": report.program_level,
                "report_date": report.report_date,
                "curriculum_committee_act_url": report.curriculum_committee_act_url,
                "sea_test_question_bank_id": report.sea_test_question_bank_id,
                "sea_test_survey_id": report.sea_test_survey_id,
                "evaluation_observations": report.evaluation_observations,
                "meta_conclusions": report.meta_conclusions,
                "meta_observations": report.meta_observations,
                "created_by_user_id": created_by_user_id,
            },
        ).scalar_one()

        for entry in report.moment_entries:
            self._upsert_moment_entry(int(report_id), entry.moment_type, entry.row_order, entry.data, created_by_user_id)
        for action in report.improvement_actions:
            self._upsert_improvement_action(int(report_id), action.moment_type, action.row_order, action.data, created_by_user_id)

        self.session.commit()
        return int(report_id)

    def attach_evidence(
        self,
        report_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach evidence metadata to a SEA report."""

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM sea_reports
                WHERE id = :report_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"report_id": report_id},
        ).scalar()
        if not found:
            raise ValueError("SEA report was not found or is inactive.")

        evidence_id = self.session.execute(
            text(
                """
                INSERT INTO evidence_file (
                    owner_type,
                    owner_id,
                    original_filename,
                    stored_filename,
                    storage_path,
                    content_type,
                    file_size,
                    uploaded_by_user_id,
                    created_by_user_id
                )
                VALUES (
                    'sea',
                    :owner_id,
                    :original_filename,
                    :stored_filename,
                    :storage_path,
                    :content_type,
                    :file_size,
                    :uploaded_by_user_id,
                    :uploaded_by_user_id
                )
                RETURNING id
                """
            ),
            {
                "owner_id": report_id,
                "original_filename": evidence.original_filename,
                "stored_filename": evidence.stored_filename,
                "storage_path": evidence.storage_path,
                "content_type": evidence.content_type,
                "file_size": evidence.file_size,
                "uploaded_by_user_id": uploaded_by_user_id,
            },
        ).scalar_one()
        self.session.commit()
        return int(evidence_id)

    def get_report(self, report_id: int) -> dict[str, Any]:
        """Return one SEA report with nested moment and improvement rows."""

        report = self.session.execute(
            text(
                """
                SELECT
                    sr.*,
                    p.name AS program_name,
                    plan.name AS study_plan_name,
                    plan.entry_profile AS study_plan_entry_profile,
                    p.faculty_id,
                    faculty.name AS faculty_name,
                    faculty.department_parent AS division_id,
                    division.name AS division_name,
                    faculty.headquarter_id,
                    hq.name AS headquarter_name,
                    p.formation_level_id,
                    fl.name AS formation_level_name,
                    responsible.name AS responsible_name
                FROM sea_reports sr
                JOIN programs p ON p.id = sr.program_id
                LEFT JOIN study_plan plan ON plan.id = sr.study_plan_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN users responsible ON responsible.id = sr.responsible_user_id
                WHERE sr.id = :report_id
                  AND sr.active = TRUE
                  AND sr.deleted_at IS NULL
                """
            ),
            {"report_id": report_id},
        ).mappings().first()
        if report is None:
            raise ValueError("SEA report was not found or is inactive.")

        moments = self.session.execute(
            text(
                """
                SELECT *
                FROM sea_moment_entries
                WHERE sea_report_id = :report_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY moment_type, row_order
                """
            ),
            {"report_id": report_id},
        ).mappings().all()
        actions = self.session.execute(
            text(
                """
                SELECT *
                FROM sea_improvement_actions
                WHERE sea_report_id = :report_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY moment_type, row_order
                """
            ),
            {"report_id": report_id},
        ).mappings().all()
        evidence = self.session.execute(
            text(
                """
                SELECT id, original_filename, storage_path, content_type, file_size, created_at
                FROM evidence_file
                WHERE owner_type = 'sea'
                  AND owner_id = :report_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY created_at DESC
                """
            ),
            {"report_id": report_id},
        ).mappings().all()

        return {
            "report": dict(report),
            "moment_entries": [dict(row) for row in moments],
            "improvement_actions": [dict(row) for row in actions],
            "evidence_files": [dict(row) for row in evidence],
        }

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return KPI and aggregate SEA data."""

        where_sql, params = self._build_filter_sql(filters)
        kpis = self.session.execute(
            text(
                f"""
                SELECT
                    COUNT(DISTINCT sr.id) AS reports_count,
                    COUNT(DISTINCT sr.program_id) AS programs_count,
                    COUNT(DISTINCT me.id) AS moment_entries_count,
                    COUNT(DISTINCT ia.id) AS improvement_actions_count,
                    COUNT(DISTINCT ef.id) AS evidence_count,
                    COUNT(DISTINCT sr.sea_test_question_bank_id) AS sea_question_banks_count,
                    COUNT(DISTINCT sr.sea_test_survey_id) AS sea_tests_count
                FROM sea_reports sr
                JOIN programs p ON p.id = sr.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN sea_moment_entries me ON me.sea_report_id = sr.id AND me.active = TRUE AND me.deleted_at IS NULL
                LEFT JOIN sea_improvement_actions ia ON ia.sea_report_id = sr.id AND ia.active = TRUE AND ia.deleted_at IS NULL
                LEFT JOIN evidence_file ef ON ef.owner_type = 'sea' AND ef.owner_id = sr.id AND ef.active = TRUE AND ef.deleted_at IS NULL
                WHERE sr.active = TRUE
                  AND sr.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().one()
        reports = self.session.execute(
            text(
                f"""
                SELECT
                    sr.id,
                    sr.year,
                    sr.period,
                    sr.academic_period,
                    sr.program_level,
                    sr.report_date,
                    sr.study_plan_id,
                    sr.responsible_user_id,
                    sr.curriculum_committee_act_url,
                    sr.sea_test_question_bank_id,
                    sr.sea_test_survey_id,
                    sr.evaluation_observations,
                    sr.meta_conclusions,
                    sr.meta_observations,
                    p.id AS program_id,
                    p.name AS program_name,
                    plan.name AS study_plan_name,
                    plan.entry_profile AS study_plan_entry_profile,
                    faculty.id AS faculty_id,
                    faculty.name AS faculty_name,
                    division.id AS division_id,
                    division.name AS division_name,
                    hq.id AS headquarter_id,
                    hq.name AS headquarter_name,
                    fl.id AS formation_level_id,
                    fl.name AS formation_level_name,
                    responsible.name AS responsible_name,
                    COUNT(DISTINCT me.id) AS moment_entries_count,
                    COUNT(DISTINCT ia.id) AS improvement_actions_count,
                    COUNT(DISTINCT ef.id) AS evidence_count,
                    COALESCE(
                        jsonb_agg(
                            jsonb_build_object(
                                'original_filename', ef.original_filename,
                                'storage_path', ef.storage_path,
                                'content_type', ef.content_type,
                                'file_size', ef.file_size
                            )
                            ORDER BY ef.id
                        ) FILTER (WHERE ef.id IS NOT NULL),
                        '[]'::jsonb
                    ) AS evidence_files
                FROM sea_reports sr
                JOIN programs p ON p.id = sr.program_id
                LEFT JOIN study_plan plan ON plan.id = sr.study_plan_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN users responsible ON responsible.id = sr.responsible_user_id
                LEFT JOIN sea_moment_entries me ON me.sea_report_id = sr.id AND me.active = TRUE AND me.deleted_at IS NULL
                LEFT JOIN sea_improvement_actions ia ON ia.sea_report_id = sr.id AND ia.active = TRUE AND ia.deleted_at IS NULL
                LEFT JOIN evidence_file ef ON ef.owner_type = 'sea' AND ef.owner_id = sr.id AND ef.active = TRUE AND ef.deleted_at IS NULL
                WHERE sr.active = TRUE
                  AND sr.deleted_at IS NULL
                  {where_sql}
                GROUP BY sr.id, p.id, plan.id, faculty.id, division.id, hq.id, fl.id, responsible.id
                ORDER BY sr.year DESC, sr.period DESC, p.name
                """
            ),
            params,
        ).mappings().all()
        return {
            "filters": filters,
            "kpis": {key: int(kpis[key] or 0) for key in kpis.keys()},
            "reports": [dict(row) for row in reports],
        }

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter values used by SEA dashboards."""

        return get_sea_filter_options(self.session, filters)

    def get_study_plan_entry_profile(self, study_plan_id: int, filters: dict[str, Any]) -> dict[str, Any]:
        """Return one study-plan entry profile inside the user's academic scope."""

        where_sql, params = self._build_program_scope_sql(filters)
        params["study_plan_id"] = study_plan_id
        row = self.session.execute(
            text(
                f"""
                SELECT
                    plan.id,
                    plan.name,
                    plan.program_id,
                    p.name AS program_name,
                    plan.entry_profile
                FROM study_plan plan
                JOIN programs p ON p.id = plan.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE plan.id = :study_plan_id
                  AND plan.active = TRUE
                  AND plan.deleted_at IS NULL
                  AND p.active = TRUE
                  AND p.deleted_at IS NULL
                  AND faculty.active = TRUE
                  AND faculty.deleted_at IS NULL
                  AND hq.active = TRUE
                  AND hq.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().first()
        if row is None:
            raise ValueError("El plan de estudios no existe o está fuera de tu alcance autorizado.")
        return dict(row)

    def update_study_plan_entry_profile(
        self,
        study_plan_id: int,
        entry_profile: str | None,
        actor_id: int,
        filters: dict[str, Any],
    ) -> dict[str, Any]:
        """Update one study-plan entry profile inside the user's academic scope."""

        self.get_study_plan_entry_profile(study_plan_id, filters)
        self.session.execute(
            text(
                """
                UPDATE study_plan
                SET entry_profile = :entry_profile,
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE id = :study_plan_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"study_plan_id": study_plan_id, "entry_profile": entry_profile, "actor_id": actor_id},
        )
        self.session.commit()
        return self.get_study_plan_entry_profile(study_plan_id, filters)

    def assert_program_in_scope(self, program_id: int, filters: dict[str, Any]) -> None:
        """Validate that a program belongs to the authenticated user's scope.

        Args:
            program_id: Program identifier to validate.
            filters: Role-scoped academic filters.
        """

        where_sql, params = self._build_program_scope_sql(filters)
        params["program_id"] = program_id
        found = self.session.execute(
            text(
                f"""
                SELECT 1
                FROM programs p
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE p.id = :program_id
                  AND p.active = TRUE
                  AND p.deleted_at IS NULL
                  AND faculty.active = TRUE
                  AND faculty.deleted_at IS NULL
                  AND hq.active = TRUE
                  AND hq.deleted_at IS NULL
                  {where_sql}
                LIMIT 1
                """
            ),
            params,
        ).scalar()
        if not found:
            raise ValueError("El programa seleccionado está fuera de tu alcance autorizado.")

    def _upsert_moment_entry(self, report_id: int, moment_type: str, row_order: int, data: dict[str, Any], user_id: int) -> None:
        """Upsert one official SEA moment row."""

        self.session.execute(
            text(
                """
                INSERT INTO sea_moment_entries (
                    sea_report_id, moment_type, row_order, profile, profile_skill, instrument,
                    test_type, indicator_type, indicator_formula, expected_students,
                    evaluated_students, indicator_value, result, baseline,
                    achievement_percentage, achievement_level, insights, pedagogical_decision,
                    curricular_adjustment, improvement_strategy, evidence_link, created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :sea_report_id, :moment_type, :row_order, :profile, :profile_skill, :instrument,
                    :test_type, :indicator_type, :indicator_formula, :expected_students,
                    :evaluated_students, :indicator_value, :result, :baseline,
                    :achievement_percentage, :achievement_level, :insights, :pedagogical_decision,
                    :curricular_adjustment, :improvement_strategy, :evidence_link, :user_id,
                    :user_id
                )
                ON CONFLICT (sea_report_id, moment_type, row_order)
                DO UPDATE SET
                    profile = EXCLUDED.profile,
                    profile_skill = EXCLUDED.profile_skill,
                    instrument = EXCLUDED.instrument,
                    test_type = EXCLUDED.test_type,
                    indicator_type = EXCLUDED.indicator_type,
                    indicator_formula = EXCLUDED.indicator_formula,
                    expected_students = EXCLUDED.expected_students,
                    evaluated_students = EXCLUDED.evaluated_students,
                    indicator_value = EXCLUDED.indicator_value,
                    result = EXCLUDED.result,
                    baseline = EXCLUDED.baseline,
                    achievement_percentage = EXCLUDED.achievement_percentage,
                    achievement_level = EXCLUDED.achievement_level,
                    insights = EXCLUDED.insights,
                    pedagogical_decision = EXCLUDED.pedagogical_decision,
                    curricular_adjustment = EXCLUDED.curricular_adjustment,
                    improvement_strategy = EXCLUDED.improvement_strategy,
                    evidence_link = EXCLUDED.evidence_link,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                """
            ),
            self._moment_params(report_id, moment_type, row_order, data, user_id),
        )

    def _upsert_improvement_action(self, report_id: int, moment_type: str, row_order: int, data: dict[str, Any], user_id: int) -> None:
        """Upsert one official SEA metaevaluation row."""

        self.session.execute(
            text(
                """
                INSERT INTO sea_improvement_actions (
                    sea_report_id, moment_type, row_order, impacted_competence, key_finding,
                    gap_type, improvement_action, intervention_level, responsible,
                    tracking_indicator, baseline, target, verification_date, status,
                    evidence_link, global_improvement_indicator, created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :sea_report_id, :moment_type, :row_order, :impacted_competence, :key_finding,
                    :gap_type, :improvement_action, :intervention_level, :responsible,
                    :tracking_indicator, :baseline, :target, :verification_date, :status,
                    :evidence_link, :global_improvement_indicator, :user_id,
                    :user_id
                )
                ON CONFLICT (sea_report_id, moment_type, row_order)
                DO UPDATE SET
                    impacted_competence = EXCLUDED.impacted_competence,
                    key_finding = EXCLUDED.key_finding,
                    gap_type = EXCLUDED.gap_type,
                    improvement_action = EXCLUDED.improvement_action,
                    intervention_level = EXCLUDED.intervention_level,
                    responsible = EXCLUDED.responsible,
                    tracking_indicator = EXCLUDED.tracking_indicator,
                    baseline = EXCLUDED.baseline,
                    target = EXCLUDED.target,
                    verification_date = EXCLUDED.verification_date,
                    status = EXCLUDED.status,
                    evidence_link = EXCLUDED.evidence_link,
                    global_improvement_indicator = EXCLUDED.global_improvement_indicator,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                """
            ),
            self._action_params(report_id, moment_type, row_order, data, user_id),
        )

    def _build_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable SEA filters."""

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "sr.year",
            "period": "sr.period",
            "program_id": "sr.program_id",
            "responsible_user_id": "sr.responsible_user_id",
            "program_level": "sr.program_level",
            "headquarter_id": "hq.id",
            "division_id": "division.id",
            "faculty_id": "faculty.id",
            "formation_level_id": "fl.id",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def _build_program_scope_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable filters for program-level authorization checks.

        Args:
            filters: Role-scoped academic filters.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "headquarter_id": "hq.id",
            "division_id": "division.id",
            "faculty_id": "faculty.id",
            "formation_level_id": "fl.id",
            "program_id": "p.id",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def _moment_params(self, report_id: int, moment_type: str, row_order: int, data: dict[str, Any], user_id: int) -> dict[str, Any]:
        """Return SQL parameters for a SEA moment row."""

        fields = [
            "profile", "profile_skill", "instrument", "test_type", "indicator_type",
            "indicator_formula", "expected_students", "evaluated_students",
            "indicator_value", "result", "baseline", "achievement_percentage",
            "achievement_level", "insights", "pedagogical_decision",
            "curricular_adjustment", "improvement_strategy", "evidence_link",
        ]
        params = {field: data.get(field) for field in fields}
        params.update({"sea_report_id": report_id, "moment_type": moment_type, "row_order": row_order, "user_id": user_id})
        return params

    def _action_params(self, report_id: int, moment_type: str, row_order: int, data: dict[str, Any], user_id: int) -> dict[str, Any]:
        """Return SQL parameters for a SEA improvement action row."""

        fields = [
            "impacted_competence", "key_finding", "gap_type", "improvement_action",
            "intervention_level", "responsible", "tracking_indicator", "baseline",
            "target", "verification_date", "status", "evidence_link",
            "global_improvement_indicator",
        ]
        params = {field: data.get(field) for field in fields}
        params["status"] = params.get("status") or "pending"
        if params.get("verification_date") is not None and hasattr(params["verification_date"], "isoformat"):
            params["verification_date"] = params["verification_date"].isoformat()
        params.update({"sea_report_id": report_id, "moment_type": moment_type, "row_order": row_order, "user_id": user_id})
        return params

    def _assert_program_exists(self, program_id: int) -> None:
        """Validate that the program exists."""

        found = self.session.execute(
            text("SELECT 1 FROM programs WHERE id = :program_id AND active = TRUE AND deleted_at IS NULL"),
            {"program_id": program_id},
        ).scalar()
        if not found:
            raise ValueError("Program was not found or is inactive.")

    def _assert_study_plan_belongs_to_program(self, study_plan_id: int, program_id: int) -> None:
        """Validate that the study plan exists, is active, and belongs to the program."""

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM study_plan
                WHERE id = :study_plan_id
                  AND program_id = :program_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"study_plan_id": study_plan_id, "program_id": program_id},
        ).scalar()
        if not found:
            raise ValueError("El plan de estudios seleccionado no pertenece al programa o está inactivo.")

    def _assert_user_exists(self, user_id: int) -> None:
        """Validate that the user exists."""

        found = self.session.execute(
            text("SELECT 1 FROM users WHERE id = :user_id AND active = TRUE AND deleted_at IS NULL"),
            {"user_id": user_id},
        ).scalar()
        if not found:
            raise ValueError("Responsible user was not found or is inactive.")
