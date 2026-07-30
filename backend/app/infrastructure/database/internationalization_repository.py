"""PostgreSQL repository for curriculum internationalization follow-up."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.environmental.entities import StoredEvidence
from app.domain.internationalization.entities import (
    InternationalizationCategory,
    InternationalizationRecord,
)
from app.infrastructure.database.filter_option_queries import get_academic_filter_options


class PostgresInternationalizationRepository:
    """PostgreSQL implementation for internationalization follow-up persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_categories(self) -> list[InternationalizationCategory]:
        """Return active internationalization categories ordered for selection.

        Returns:
            list[InternationalizationCategory]: Active category catalog.
        """

        rows = self.session.execute(
            text(
                """
                SELECT id, code, name, description, typical_evidence
                FROM internationalization_strategy
                WHERE active = TRUE
                  AND deleted_at IS NULL
                ORDER BY id
                """
            )
        ).mappings().all()
        return [self._map_category(row) for row in rows]

    def get_category(self, category_id: int) -> InternationalizationCategory | None:
        """Return one active internationalization category.

        Args:
            category_id: Category identifier.

        Returns:
            InternationalizationCategory | None: Category when found.
        """

        row = self.session.execute(
            text(
                """
                SELECT id, code, name, description, typical_evidence
                FROM internationalization_strategy
                WHERE id = :category_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"category_id": category_id},
        ).mappings().first()
        return self._map_category(row) if row is not None else None

    def create_record(self, record: InternationalizationRecord, teacher_id: int) -> int:
        """Persist an internationalization record after validating scope.

        Args:
            record: Internationalization record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created record identifier.
        """

        self._assert_teacher_owns_group(teacher_id, record.group_id)
        self._assert_categories_exist(record.category_ids)
        existing_record_id = self.session.execute(
            text(
                """
                SELECT id
                FROM internationalization
                WHERE year = :year
                  AND period = :period
                  AND group_id = :group_id
                  AND created_by_user_id = :teacher_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY updated_at DESC, id DESC
                LIMIT 1
                """
            ),
            {
                "year": record.year,
                "period": record.period,
                "group_id": record.group_id,
                "teacher_id": teacher_id,
            },
        ).scalar()
        if existing_record_id is not None:
            self.session.execute(
                text(
                    """
                    UPDATE internationalization
                    SET
                        program_id = :program_id,
                        category_id = :category_id,
                        description = :description,
                        obtained_results = :obtained_results,
                        support_resource = :support_resource,
                        high_result = :high_result,
                        medium_result = :medium_result,
                        low_result = :low_result,
                        evidence = :evidence,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE id = :record_id
                    """
                ),
                {
                    "record_id": existing_record_id,
                    "program_id": record.program_id,
                    "category_id": record.category_ids[0],
                    "description": record.description,
                    "obtained_results": record.obtained_results,
                    "support_resource": record.support_resource,
                    "high_result": record.high_result,
                    "medium_result": record.medium_result,
                    "low_result": record.low_result,
                    "evidence": record.evidence,
                    "teacher_id": teacher_id,
                },
            )
            self.session.execute(
                text(
                    """
                    UPDATE internationalization_category_selection
                    SET active = FALSE,
                        deleted_at = NOW(),
                        deleted_by_user_id = :teacher_id,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE internationalization_id = :record_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"record_id": existing_record_id, "teacher_id": teacher_id},
            )
            for category_id in record.category_ids:
                self.session.execute(
                    text(
                        """
                        INSERT INTO internationalization_category_selection (
                            internationalization_id,
                            category_id,
                            created_by_user_id,
                            updated_by_user_id
                        )
                        VALUES (
                            :internationalization_id,
                            :category_id,
                            :teacher_id,
                            :teacher_id
                        )
                        ON CONFLICT (internationalization_id, category_id)
                        DO UPDATE SET
                            active = TRUE,
                            deleted_at = NULL,
                            deleted_by_user_id = NULL,
                            updated_at = NOW(),
                            updated_by_user_id = EXCLUDED.updated_by_user_id
                        """
                    ),
                    {
                        "internationalization_id": existing_record_id,
                        "category_id": category_id,
                        "teacher_id": teacher_id,
                    },
                )
            self.session.execute(
                text(
                    """
                    UPDATE internationalization
                    SET active = FALSE,
                        deleted_at = NOW(),
                        deleted_by_user_id = :teacher_id,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE year = :year
                      AND period = :period
                      AND group_id = :group_id
                      AND created_by_user_id = :teacher_id
                      AND id <> :record_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {
                    "record_id": existing_record_id,
                    "year": record.year,
                    "period": record.period,
                    "group_id": record.group_id,
                    "teacher_id": teacher_id,
                },
            )
            self.session.commit()
            return int(existing_record_id)

        record_id = self.session.execute(
            text(
                """
                INSERT INTO internationalization (
                    year,
                    period,
                    program_id,
                    group_id,
                    category_id,
                    description,
                    obtained_results,
                    support_resource,
                    high_result,
                    medium_result,
                    low_result,
                    evidence,
                    created_by_user_id
                )
                VALUES (
                    :year,
                    :period,
                    :program_id,
                    :group_id,
                    :category_id,
                    :description,
                    :obtained_results,
                    :support_resource,
                    :high_result,
                    :medium_result,
                    :low_result,
                    :evidence,
                    :teacher_id
                )
                RETURNING id
                """
            ),
            {
                "year": record.year,
                "period": record.period,
                "program_id": record.program_id,
                "group_id": record.group_id,
                "category_id": record.category_ids[0],
                "description": record.description,
                "obtained_results": record.obtained_results,
                "support_resource": record.support_resource,
                "high_result": record.high_result,
                "medium_result": record.medium_result,
                "low_result": record.low_result,
                "evidence": record.evidence,
                "teacher_id": teacher_id,
            },
        ).scalar_one()
        for category_id in record.category_ids:
            self.session.execute(
                text(
                    """
                    INSERT INTO internationalization_category_selection (
                        internationalization_id,
                        category_id,
                        created_by_user_id,
                        updated_by_user_id
                    )
                    VALUES (
                        :internationalization_id,
                        :category_id,
                        :teacher_id,
                        :teacher_id
                    )
                    ON CONFLICT (internationalization_id, category_id)
                    DO UPDATE SET
                        active = TRUE,
                        deleted_at = NULL,
                        updated_at = NOW(),
                        updated_by_user_id = EXCLUDED.updated_by_user_id
                    """
                ),
                {
                    "internationalization_id": record_id,
                    "category_id": category_id,
                    "teacher_id": teacher_id,
                },
            )
        self.session.commit()
        return int(record_id)

    def attach_evidence(
        self,
        record_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach evidence metadata to an internationalization record.

        Args:
            record_id: Internationalization record identifier.
            evidence: Stored evidence metadata.
            uploaded_by_user_id: User who uploaded the evidence.

        Returns:
            int: Evidence metadata identifier.
        """

        owner = self.session.execute(
            text(
                """
                SELECT group_id, created_by_user_id
                FROM internationalization
                WHERE id = :record_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"record_id": record_id},
        ).mappings().first()
        if owner is None:
            raise ValueError("Internationalization record was not found or is inactive.")
        if owner["group_id"] is not None:
            self._assert_teacher_owns_group(uploaded_by_user_id, int(owner["group_id"]))
        elif int(owner["created_by_user_id"]) != uploaded_by_user_id:
            raise ValueError("Only the teacher who created this record can upload its evidence.")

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
                    'internationalization',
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
                "owner_id": record_id,
                "original_filename": evidence.original_filename,
                "stored_filename": evidence.stored_filename,
                "storage_path": evidence.storage_path,
                "content_type": evidence.content_type,
                "file_size": evidence.file_size,
                "uploaded_by_user_id": uploaded_by_user_id,
            },
        ).scalar_one()

        self.session.execute(
            text(
                """
                UPDATE internationalization
                SET evidence = :evidence, updated_by_user_id = :uploaded_by_user_id
                WHERE id = :record_id
                """
            ),
            {
                "record_id": record_id,
                "evidence": evidence.original_filename,
                "uploaded_by_user_id": uploaded_by_user_id,
            },
        )
        self.session.commit()
        return int(evidence_id)

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return KPI, result averages, category distribution, and records.

        Args:
            filters: Optional dashboard filters.

        Returns:
            dict[str, Any]: Dashboard-ready aggregate data.
        """

        from_sql = self._base_from_sql()
        where_sql, params = self._build_filter_sql(filters)
        kpis = self.session.execute(
            text(
                f"""
                SELECT
                    COUNT(DISTINCT intl.id) AS records_count,
                    COUNT(DISTINCT intl.group_id) AS groups_count,
                    COUNT(DISTINCT COALESCE(g.teacher_id, intl.created_by_user_id)) AS teachers_count,
                    COUNT(DISTINCT sub.id) AS subjects_count,
                    COUNT(DISTINCT p.id) AS programs_count,
                    COUNT(DISTINCT ef.id) AS evidence_count,
                    COALESCE(ROUND(AVG(intl.high_result), 2), 0) AS avg_high,
                    COALESCE(ROUND(AVG(intl.medium_result), 2), 0) AS avg_medium,
                    COALESCE(ROUND(AVG(intl.low_result), 2), 0) AS avg_low
                {from_sql}
                WHERE intl.active = TRUE
                  AND intl.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().one()

        category_rows = self.session.execute(
            text(
                f"""
                SELECT
                    selected_cat.id AS category_id,
                    selected_cat.name AS category_name,
                    COUNT(DISTINCT intl.id) AS total
                {from_sql}
                LEFT JOIN internationalization_category_selection ics
                  ON ics.internationalization_id = intl.id
                 AND ics.active = TRUE
                 AND ics.deleted_at IS NULL
                JOIN internationalization_strategy selected_cat ON selected_cat.id = COALESCE(ics.category_id, intl.category_id)
                WHERE intl.active = TRUE
                  AND intl.deleted_at IS NULL
                  {where_sql}
                GROUP BY selected_cat.id, selected_cat.name
                ORDER BY total DESC, selected_cat.name
                """
            ),
            params,
        ).mappings().all()

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    intl.id,
                    intl.year,
                    intl.period,
                    intl.category_id,
                    cat.name AS category_name,
                    COALESCE(category_group.category_names, cat.name) AS category_names,
                    intl.description,
                    intl.obtained_results,
                    intl.support_resource,
                    intl.high_result,
                    intl.medium_result,
                    intl.low_result,
                    intl.evidence,
                    g.id AS group_id,
                    g.name AS group_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    sub.semester,
                    COALESCE(group_teacher.id, creator.id) AS teacher_id,
                    COALESCE(group_teacher.name, creator.name) AS teacher_name,
                    p.id AS program_id,
                    p.name AS program_name,
                    faculty.id AS faculty_id,
                    faculty.name AS faculty_name,
                    division.id AS division_id,
                    division.name AS division_name,
                    hq.id AS headquarter_id,
                    hq.name AS headquarter_name,
                    COUNT(ef.id) AS evidence_files_count,
                    COALESCE(
                        jsonb_agg(
                            jsonb_build_object(
                                'original_filename', ef.original_filename,
                                'storage_path', ef.storage_path,
                                'content_type', ef.content_type,
                                'file_size', ef.file_size,
                                'review_status', ef.review_status,
                                'review_note', ef.review_note,
                                'reviewed_at', ef.reviewed_at,
                                'reviewed_by_user_id', ef.reviewed_by_user_id
                            )
                            ORDER BY ef.id
                        ) FILTER (WHERE ef.id IS NOT NULL),
                        '[]'::jsonb
                    ) AS evidence_files
                {from_sql}
                LEFT JOIN LATERAL (
                    SELECT string_agg(category_item.name, ', ' ORDER BY category_item.id) AS category_names
                    FROM internationalization_category_selection selected_category
                    JOIN internationalization_strategy category_item ON category_item.id = selected_category.category_id
                    WHERE selected_category.internationalization_id = intl.id
                      AND selected_category.active = TRUE
                      AND selected_category.deleted_at IS NULL
                      AND category_item.active = TRUE
                      AND category_item.deleted_at IS NULL
                ) category_group ON TRUE
                WHERE intl.active = TRUE
                  AND intl.deleted_at IS NULL
                  {where_sql}
                GROUP BY
                    intl.id,
                    cat.id,
                    category_group.category_names,
                    g.id,
                    sub.id,
                    group_teacher.id,
                    creator.id,
                    p.id,
                    faculty.id,
                    division.id,
                    hq.id
                ORDER BY intl.year DESC, intl.period DESC, p.name, sub.name NULLS LAST, g.name NULLS LAST
                """
            ),
            params,
        ).mappings().all()

        record_dicts = [dict(row) for row in rows]
        evidence_count = int(kpis["evidence_count"] or 0)
        if filters.get("_approved_evidence_only"):
            evidence_count = _keep_only_approved_evidence(record_dicts)
        return {
            "filters": filters,
            "report_context": self._build_report_context(filters, record_dicts),
            "kpis": {
                "records_count": int(kpis["records_count"] or 0),
                "groups_count": int(kpis["groups_count"] or 0),
                "teachers_count": int(kpis["teachers_count"] or 0),
                "subjects_count": int(kpis["subjects_count"] or 0),
                "programs_count": int(kpis["programs_count"] or 0),
                "evidence_count": evidence_count,
            },
            "result_distribution": {
                "high": float(kpis["avg_high"] or 0),
                "medium": float(kpis["avg_medium"] or 0),
                "low": float(kpis["avg_low"] or 0),
            },
            "category_distribution": [dict(row) for row in category_rows],
            "records": record_dicts,
        }

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter values used by internationalization dashboards.

        Returns:
            dict[str, Any]: Filter option groups.
        """

        extra_queries = {
            "categories": "SELECT id, name FROM internationalization_strategy WHERE active = TRUE AND deleted_at IS NULL ORDER BY id",
        }
        return get_academic_filter_options(self.session, filters, extra_queries=extra_queries)

    def get_group_teacher_id_for_scope(self, group_id: int, filters: dict[str, Any]) -> int:
        """Return the teacher assigned to a group within role-scoped filters.

        Args:
            group_id: Group identifier to resolve.
            filters: Role-scoped academic filters.

        Returns:
            int: Teacher assigned to the group.
        """

        where_sql, params = self._build_group_scope_sql(filters)
        params["group_id"] = group_id
        teacher_id = self.session.execute(
            text(
                f"""
                SELECT g.teacher_id
                FROM groups g
                JOIN subject sub ON sub.id = g.subject_id
                JOIN modality sm ON sm.id = sub.subject_modality
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                JOIN users teacher ON teacher.id = g.teacher_id
                WHERE g.id = :group_id
                  AND g.active = TRUE
                  AND g.deleted_at IS NULL
                  AND sub.active = TRUE
                  AND sub.deleted_at IS NULL
                  AND ar.active = TRUE
                  AND ar.deleted_at IS NULL
                  AND sp.active = TRUE
                  AND sp.deleted_at IS NULL
                  AND p.active = TRUE
                  AND p.deleted_at IS NULL
                  AND faculty.active = TRUE
                  AND faculty.deleted_at IS NULL
                  AND hq.active = TRUE
                  AND hq.deleted_at IS NULL
                  AND teacher.active = TRUE
                  AND teacher.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).scalar()
        if teacher_id is None:
            raise ValueError("El grupo seleccionado está fuera de tu alcance autorizado.")
        return int(teacher_id)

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
                LEFT JOIN study_plan sp ON sp.program_id = p.id
                 AND sp.active = TRUE
                 AND sp.deleted_at IS NULL
                LEFT JOIN areas ar ON ar.study_plan_id = sp.id
                 AND ar.active = TRUE
                 AND ar.deleted_at IS NULL
                LEFT JOIN subject sub ON sub.area_id = ar.id
                 AND sub.active = TRUE
                 AND sub.deleted_at IS NULL
                LEFT JOIN groups g ON g.subject_id = sub.id
                 AND g.active = TRUE
                 AND g.deleted_at IS NULL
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

    def _base_from_sql(self) -> str:
        """Build reusable joins for internationalization dashboard queries.

        Returns:
            str: SQL FROM and JOIN fragment.
        """

        return """
                FROM internationalization intl
                JOIN internationalization_strategy cat ON cat.id = intl.category_id
                LEFT JOIN groups g ON g.id = intl.group_id
                LEFT JOIN users group_teacher ON group_teacher.id = g.teacher_id
                LEFT JOIN users creator ON creator.id = intl.created_by_user_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN modality sm ON sm.id = sub.subject_modality
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(intl.program_id, sp.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN evidence_file ef
                  ON ef.owner_type = 'internationalization'
                 AND ef.owner_id = intl.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
        """

    def _assert_teacher_owns_group(self, teacher_id: int, group_id: int) -> None:
        """Validate that the teacher is assigned to the group.

        Args:
            teacher_id: Teacher identifier.
            group_id: Group identifier.
        """

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM groups
                WHERE id = :group_id
                  AND teacher_id = :teacher_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"teacher_id": teacher_id, "group_id": group_id},
        ).scalar()
        if not found:
            raise ValueError("El docente no está asignado a este grupo.")

    def _assert_program_exists(self, program_id: int) -> None:
        """Validate that a program-level record points to an active program.

        Args:
            program_id: Program identifier.
        """

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM programs
                WHERE id = :program_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"program_id": program_id},
        ).scalar()
        if not found:
            raise ValueError("Program was not found or is inactive.")

    def _build_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable internationalization dashboard filters.

        Args:
            filters: Raw filter dictionary from the API.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "intl.year",
            "period": "intl.period",
            "cohort": "g.year",
            "headquarter_id": "hq.id",
            "division_id": "division.id",
            "faculty_id": "faculty.id",
            "formation_level_id": "fl.id",
            "program_id": "p.id",
            "semester": "sub.semester",
            "subject_id": "sub.id",
            "group_id": "g.id",
            "teacher_id": "COALESCE(group_teacher.id, creator.id)",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        if filters.get("category_id") is not None:
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM internationalization_category_selection selected_category_filter
                    WHERE selected_category_filter.internationalization_id = intl.id
                      AND selected_category_filter.category_id = :category_id
                      AND selected_category_filter.active = TRUE
                      AND selected_category_filter.deleted_at IS NULL
                )
                """
            )
            params["category_id"] = filters["category_id"]
        if filters.get("_approved_evidence_only"):
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM evidence_file approved_ef
                    WHERE approved_ef.owner_type = 'internationalization'
                      AND approved_ef.owner_id = intl.id
                      AND approved_ef.review_status = 'approved'
                      AND approved_ef.active = TRUE
                      AND approved_ef.deleted_at IS NULL
                )
                """
            )
        return "\n".join(clauses), params

    def _assert_categories_exist(self, category_ids: list[int]) -> None:
        """Validate that all selected internationalization categories exist and are active."""

        for category_id in category_ids:
            found = self.session.execute(
                text(
                    """
                    SELECT 1
                    FROM internationalization_strategy
                    WHERE id = :category_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"category_id": category_id},
            ).scalar()
            if not found:
                raise ValueError("One or more selected internationalization categories are inactive or do not exist.")

    def _build_group_scope_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable filters for group-level authorization checks.

        Args:
            filters: Role-scoped academic filters.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "g.year",
            "period": "g.period",
            "cohort": "g.year",
            "headquarter_id": "hq.id",
            "division_id": "division.id",
            "faculty_id": "faculty.id",
            "formation_level_id": "fl.id",
            "program_id": "p.id",
            "semester": "sub.semester",
            "subject_id": "sub.id",
            "group_id": "g.id",
            "teacher_id": "teacher.id",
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
            "semester": "sub.semester",
            "subject_id": "sub.id",
            "group_id": "g.id",
            "teacher_id": "g.teacher_id",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def _build_report_context(
        self,
        filters: dict[str, Any],
        records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build readable report metadata from filters and dashboard rows.

        Args:
            filters: Applied dashboard filters.
            records: Internationalization rows returned by the dashboard query.

        Returns:
            dict[str, Any]: Human-readable report context.
        """

        first_record = records[0] if records else {}
        return {
            "program_name": first_record.get("program_name"),
            "faculty_name": first_record.get("faculty_name"),
            "division_name": first_record.get("division_name"),
            "headquarter_name": first_record.get("headquarter_name"),
            "year": first_record.get("year") or filters.get("year"),
            "period": first_record.get("period") or filters.get("period"),
            "cohort": filters.get("cohort"),
        }

    def _map_category(self, row: Any) -> InternationalizationCategory:
        """Convert a SQL row into a category domain entity.

        Args:
            row: SQLAlchemy mapping with category columns.

        Returns:
            InternationalizationCategory: Domain entity.
        """

        return InternationalizationCategory(
            id=int(row["id"]),
            code=row["code"],
            name=row["name"],
            description=row["description"],
            typical_evidence=row["typical_evidence"],
        )


def _keep_only_approved_evidence(records: list[dict[str, Any]]) -> int:
    """Remove non-approved evidence from returned records and return approved count."""

    evidence_count = 0
    for record in records:
        approved_files = [
            evidence
            for evidence in (record.get("evidence_files") or [])
            if evidence.get("review_status") == "approved"
        ]
        record["evidence_files"] = approved_files
        record["evidence_files_count"] = len(approved_files)
        evidence_count += len(approved_files)
    return evidence_count
