"""PostgreSQL repository for environmental dimension follow-up."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.environmental.entities import EnvironmentalRecord, StoredEvidence
from app.infrastructure.database.filter_option_queries import get_academic_filter_options


class PostgresEnvironmentalRepository:
    """PostgreSQL implementation for environmental follow-up persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_record(self, record: EnvironmentalRecord, teacher_id: int) -> int:
        """Persist an environmental record after validating teacher access.

        Args:
            record: Environmental record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created record identifier.
        """

        self._assert_teacher_owns_group(teacher_id, record.group_id)
        self._assert_sdgs_exist(record.sdg_ids)
        existing_record_id = self.session.execute(
            text(
                """
                SELECT id
                FROM environmental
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
                    UPDATE environmental
                    SET
                        strategy = :strategy,
                        sdg_id = :sdg_id,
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
                    "strategy": record.strategy,
                    "sdg_id": record.sdg_ids[0],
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
                    UPDATE environmental_sdg
                    SET active = FALSE,
                        deleted_at = NOW(),
                        deleted_by_user_id = :teacher_id,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE environmental_id = :record_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"record_id": existing_record_id, "teacher_id": teacher_id},
            )
            for sdg_id in record.sdg_ids:
                self.session.execute(
                    text(
                        """
                        INSERT INTO environmental_sdg (
                            environmental_id,
                            sdg_id,
                            created_by_user_id,
                            updated_by_user_id
                        )
                        VALUES (
                            :environmental_id,
                            :sdg_id,
                            :teacher_id,
                            :teacher_id
                        )
                        ON CONFLICT (environmental_id, sdg_id)
                        DO UPDATE SET
                            active = TRUE,
                            deleted_at = NULL,
                            deleted_by_user_id = NULL,
                            updated_at = NOW(),
                            updated_by_user_id = EXCLUDED.updated_by_user_id
                        """
                    ),
                    {
                        "environmental_id": existing_record_id,
                        "sdg_id": sdg_id,
                        "teacher_id": teacher_id,
                    },
                )
            self.session.execute(
                text(
                    """
                    UPDATE environmental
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
                INSERT INTO environmental (
                    year,
                    period,
                    group_id,
                    strategy,
                    sdg_id,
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
                    :group_id,
                    :strategy,
                    :sdg_id,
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
                "group_id": record.group_id,
                "strategy": record.strategy,
                "sdg_id": record.sdg_ids[0],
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
        for sdg_id in record.sdg_ids:
            self.session.execute(
                text(
                    """
                    INSERT INTO environmental_sdg (
                        environmental_id,
                        sdg_id,
                        created_by_user_id,
                        updated_by_user_id
                    )
                    VALUES (
                        :environmental_id,
                        :sdg_id,
                        :teacher_id,
                        :teacher_id
                    )
                    ON CONFLICT (environmental_id, sdg_id)
                    DO UPDATE SET
                        active = TRUE,
                        deleted_at = NULL,
                        updated_at = NOW(),
                        updated_by_user_id = EXCLUDED.updated_by_user_id
                    """
                ),
                {
                    "environmental_id": record_id,
                    "sdg_id": sdg_id,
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
        """Attach evidence metadata to an environmental record.

        Args:
            record_id: Environmental record identifier.
            evidence: Stored evidence metadata.
            uploaded_by_user_id: User who uploaded the evidence.

        Returns:
            int: Evidence metadata identifier.
        """

        owner = self.session.execute(
            text(
                """
                SELECT group_id
                FROM environmental
                WHERE id = :record_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"record_id": record_id},
        ).mappings().first()
        if owner is None:
            raise ValueError("Environmental record was not found or is inactive.")
        self._assert_teacher_owns_group(uploaded_by_user_id, int(owner["group_id"]))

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
                    'environmental',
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
                UPDATE environmental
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

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return KPI, result averages, records, and evidence counts.

        Args:
            filters: Optional dashboard filters.

        Returns:
            dict[str, Any]: Dashboard-ready aggregate data.
        """

        where_sql, params = self._build_filter_sql(filters)
        kpis = self.session.execute(
            text(
                f"""
                SELECT
                    COUNT(DISTINCT env.id) AS records_count,
                    COUNT(DISTINCT env.group_id) AS groups_count,
                    COUNT(DISTINCT g.teacher_id) AS teachers_count,
                    COUNT(DISTINCT sub.id) AS subjects_count,
                    COUNT(DISTINCT ef.id) AS evidence_count,
                    COALESCE(ROUND(AVG(env.high_result), 2), 0) AS avg_high,
                    COALESCE(ROUND(AVG(env.medium_result), 2), 0) AS avg_medium,
                    COALESCE(ROUND(AVG(env.low_result), 2), 0) AS avg_low
                FROM environmental env
                JOIN groups g ON g.id = env.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN modality sm ON sm.id = sub.subject_modality
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN evidence_file ef
                  ON ef.owner_type = 'environmental'
                 AND ef.owner_id = env.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
                WHERE env.active = TRUE
                  AND env.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().one()

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    env.id,
                    env.year,
                    env.period,
                    env.strategy,
                    env.description,
                    env.obtained_results,
                    env.support_resource,
                    env.high_result,
                    env.medium_result,
                    env.low_result,
                    env.evidence,
                    sdg.name AS sdg_name,
                    COALESCE(sdg_group.sdg_names, sdg.name) AS sdg_names,
                    g.id AS group_id,
                    g.name AS group_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    sub.semester,
                    teacher.id AS teacher_id,
                    teacher.name AS teacher_name,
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
                FROM environmental env
                JOIN sdg ON sdg.id = env.sdg_id
                LEFT JOIN LATERAL (
                    SELECT string_agg(sdg_item.name, ', ' ORDER BY sdg_item.id) AS sdg_names
                    FROM environmental_sdg env_sdg
                    JOIN sdg sdg_item ON sdg_item.id = env_sdg.sdg_id
                    WHERE env_sdg.environmental_id = env.id
                      AND env_sdg.active = TRUE
                      AND env_sdg.deleted_at IS NULL
                      AND sdg_item.active = TRUE
                      AND sdg_item.deleted_at IS NULL
                ) sdg_group ON TRUE
                JOIN groups g ON g.id = env.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN modality sm ON sm.id = sub.subject_modality
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN evidence_file ef
                  ON ef.owner_type = 'environmental'
                 AND ef.owner_id = env.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
                WHERE env.active = TRUE
                  AND env.deleted_at IS NULL
                  {where_sql}
                GROUP BY
                    env.id,
                    sdg.name,
                    sdg_group.sdg_names,
                    g.id,
                    sub.id,
                    teacher.id,
                    p.id,
                    faculty.id,
                    division.id,
                    hq.id
                ORDER BY env.year DESC, env.period DESC, sub.name, g.name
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
                "evidence_count": evidence_count,
            },
            "result_distribution": {
                "high": float(kpis["avg_high"] or 0),
                "medium": float(kpis["avg_medium"] or 0),
                "low": float(kpis["avg_low"] or 0),
            },
            "records": record_dicts,
        }

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter values used by environmental dashboards.

        Returns:
            dict[str, Any]: Filter option groups.
        """

        extra_queries = {
            "sdgs": "SELECT id, name FROM sdg WHERE active = TRUE AND deleted_at IS NULL ORDER BY id",
        }
        return get_academic_filter_options(self.session, filters, extra_queries=extra_queries)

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

    def _build_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable environmental dashboard filters.

        Args:
            filters: Raw filter dictionary from the API.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "env.year",
            "period": "env.period",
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
        if filters.get("sdg_id") is not None:
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM environmental_sdg env_sdg_filter
                    WHERE env_sdg_filter.environmental_id = env.id
                      AND env_sdg_filter.sdg_id = :sdg_id
                      AND env_sdg_filter.active = TRUE
                      AND env_sdg_filter.deleted_at IS NULL
                )
                """
            )
            params["sdg_id"] = filters["sdg_id"]
        if filters.get("_approved_evidence_only"):
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM evidence_file approved_ef
                    WHERE approved_ef.owner_type = 'environmental'
                      AND approved_ef.owner_id = env.id
                      AND approved_ef.review_status = 'approved'
                      AND approved_ef.active = TRUE
                      AND approved_ef.deleted_at IS NULL
                )
                """
            )
        return "\n".join(clauses), params

    def _assert_sdgs_exist(self, sdg_ids: list[int]) -> None:
        """Validate that all selected SDGs exist and are active."""

        for sdg_id in sdg_ids:
            found = self.session.execute(
                text(
                    """
                    SELECT 1
                    FROM sdg
                    WHERE id = :sdg_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"sdg_id": sdg_id},
            ).scalar()
            if not found:
                raise ValueError("One or more selected SDGs are inactive or do not exist.")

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

    def _build_report_context(
        self,
        filters: dict[str, Any],
        records: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build readable report metadata from filters and dashboard rows.

        Args:
            filters: Applied dashboard filters.
            records: Environmental rows returned by the dashboard query.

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
