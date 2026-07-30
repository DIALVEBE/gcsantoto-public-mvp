"""PostgreSQL repository for pedagogical and didactic strategy follow-up."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.environmental.entities import StoredEvidence
from app.domain.pedagogical.entities import ClassroomProject, PedagogicalRecord, PedagogicalStrategy
from app.infrastructure.database.filter_option_queries import get_academic_filter_options


class PostgresPedagogicalRepository:
    """PostgreSQL implementation for pedagogical follow-up persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_strategies(self) -> list[PedagogicalStrategy]:
        """Return active pedagogical strategies ordered for user selection.

        Returns:
            list[PedagogicalStrategy]: Active strategy catalog.
        """

        rows = self.session.execute(
            text(
                """
                SELECT
                    id,
                    code,
                    name,
                    description,
                    theoretical_basis,
                    typical_evidence,
                    requires_custom_detail
                FROM pedagogical_strategy
                WHERE active = TRUE
                  AND deleted_at IS NULL
                ORDER BY id
                """
            )
        ).mappings().all()
        return [self._map_strategy(row) for row in rows]

    def get_strategy(self, strategy_id: int) -> PedagogicalStrategy | None:
        """Return one active pedagogical strategy.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            PedagogicalStrategy | None: Strategy when found.
        """

        row = self.session.execute(
            text(
                """
                SELECT
                    id,
                    code,
                    name,
                    description,
                    theoretical_basis,
                    typical_evidence,
                    requires_custom_detail
                FROM pedagogical_strategy
                WHERE id = :strategy_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"strategy_id": strategy_id},
        ).mappings().first()
        return self._map_strategy(row) if row is not None else None

    def create_record(self, record: PedagogicalRecord, teacher_id: int) -> int:
        """Persist a pedagogical record after validating teacher access.

        Args:
            record: Pedagogical record to persist.
            teacher_id: Teacher creating the record.

        Returns:
            int: Created record identifier.
        """

        self._assert_teacher_owns_group(teacher_id, record.group_id)
        self._assert_strategies_exist(record.strategy_ids)
        existing_record_id = self.session.execute(
            text(
                """
                SELECT id
                FROM pedagogical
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
                    UPDATE pedagogical
                    SET
                        strategy_id = :strategy_id,
                        other_strategy_detail = :other_strategy_detail,
                        goal = :goal,
                        description = :description,
                        population = :population,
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
                    "strategy_id": record.strategy_ids[0],
                    "other_strategy_detail": record.other_strategy_detail,
                    "goal": record.goal,
                    "description": record.description,
                    "population": record.population,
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
                    UPDATE pedagogical_strategy_selection
                    SET active = FALSE,
                        deleted_at = NOW(),
                        deleted_by_user_id = :teacher_id,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE pedagogical_id = :record_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"record_id": existing_record_id, "teacher_id": teacher_id},
            )
            for strategy_id in record.strategy_ids:
                self.session.execute(
                    text(
                        """
                        INSERT INTO pedagogical_strategy_selection (
                            pedagogical_id,
                            strategy_id,
                            created_by_user_id,
                            updated_by_user_id
                        )
                        VALUES (
                            :pedagogical_id,
                            :strategy_id,
                            :teacher_id,
                            :teacher_id
                        )
                        ON CONFLICT (pedagogical_id, strategy_id)
                        DO UPDATE SET
                            active = TRUE,
                            deleted_at = NULL,
                            deleted_by_user_id = NULL,
                            updated_at = NOW(),
                            updated_by_user_id = EXCLUDED.updated_by_user_id
                        """
                    ),
                    {
                        "pedagogical_id": existing_record_id,
                        "strategy_id": strategy_id,
                        "teacher_id": teacher_id,
                    },
                )
            self.session.execute(
                text(
                    """
                    UPDATE pedagogical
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
                INSERT INTO pedagogical (
                    year,
                    period,
                    group_id,
                    strategy_id,
                    other_strategy_detail,
                    goal,
                    description,
                    population,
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
                    :strategy_id,
                    :other_strategy_detail,
                    :goal,
                    :description,
                    :population,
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
                "strategy_id": record.strategy_ids[0],
                "other_strategy_detail": record.other_strategy_detail,
                "goal": record.goal,
                "description": record.description,
                "population": record.population,
                "obtained_results": record.obtained_results,
                "support_resource": record.support_resource,
                "high_result": record.high_result,
                "medium_result": record.medium_result,
                "low_result": record.low_result,
                "evidence": record.evidence,
                "teacher_id": teacher_id,
            },
        ).scalar_one()
        for strategy_id in record.strategy_ids:
            self.session.execute(
                text(
                    """
                    INSERT INTO pedagogical_strategy_selection (
                        pedagogical_id,
                        strategy_id,
                        created_by_user_id,
                        updated_by_user_id
                    )
                    VALUES (
                        :pedagogical_id,
                        :strategy_id,
                        :teacher_id,
                        :teacher_id
                    )
                    ON CONFLICT (pedagogical_id, strategy_id)
                    DO UPDATE SET
                        active = TRUE,
                        deleted_at = NULL,
                        updated_at = NOW(),
                        updated_by_user_id = EXCLUDED.updated_by_user_id
                    """
                ),
                {
                    "pedagogical_id": record_id,
                    "strategy_id": strategy_id,
                    "teacher_id": teacher_id,
                },
            )
        self.session.commit()
        return int(record_id)

    def create_classroom_project(self, project: ClassroomProject, teacher_id: int) -> int:
        """Persist a classroom project after validating teacher access.

        Args:
            project: Classroom project to persist.
            teacher_id: Teacher creating the project.

        Returns:
            int: Created classroom project identifier.
        """

        self._assert_teacher_owns_group(teacher_id, project.group_id)
        existing_project_id = self.session.execute(
            text(
                """
                SELECT id
                FROM classroom_project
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
                "year": project.year,
                "period": project.period,
                "group_id": project.group_id,
                "teacher_id": teacher_id,
            },
        ).scalar()
        if existing_project_id is not None:
            self.session.execute(
                text(
                    """
                    UPDATE classroom_project
                    SET
                        project = :project,
                        implementation = :implementation,
                        high_result = :high_result,
                        medium_result = :medium_result,
                        low_result = :low_result,
                        evidence = :evidence,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE id = :project_id
                    """
                ),
                {
                    "project_id": existing_project_id,
                    "project": project.project,
                    "implementation": project.implementation,
                    "high_result": project.high_result,
                    "medium_result": project.medium_result,
                    "low_result": project.low_result,
                    "evidence": project.evidence,
                    "teacher_id": teacher_id,
                },
            )
            self.session.execute(
                text(
                    """
                    UPDATE classroom_project
                    SET active = FALSE,
                        deleted_at = NOW(),
                        deleted_by_user_id = :teacher_id,
                        updated_by_user_id = :teacher_id,
                        updated_at = NOW()
                    WHERE year = :year
                      AND period = :period
                      AND group_id = :group_id
                      AND created_by_user_id = :teacher_id
                      AND id <> :project_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {
                    "project_id": existing_project_id,
                    "year": project.year,
                    "period": project.period,
                    "group_id": project.group_id,
                    "teacher_id": teacher_id,
                },
            )
            self.session.commit()
            return int(existing_project_id)

        project_id = self.session.execute(
            text(
                """
                INSERT INTO classroom_project (
                    year,
                    period,
                    group_id,
                    project,
                    implementation,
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
                    :project,
                    :implementation,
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
                "year": project.year,
                "period": project.period,
                "group_id": project.group_id,
                "project": project.project,
                "implementation": project.implementation,
                "high_result": project.high_result,
                "medium_result": project.medium_result,
                "low_result": project.low_result,
                "evidence": project.evidence,
                "teacher_id": teacher_id,
            },
        ).scalar_one()
        self.session.commit()
        return int(project_id)

    def attach_evidence(
        self,
        record_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach evidence metadata to a pedagogical record.

        Args:
            record_id: Pedagogical record identifier.
            evidence: Stored evidence metadata.
            uploaded_by_user_id: User who uploaded the evidence.

        Returns:
            int: Evidence metadata identifier.
        """

        owner = self.session.execute(
            text(
                """
                SELECT group_id
                FROM pedagogical
                WHERE id = :record_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"record_id": record_id},
        ).mappings().first()
        if owner is None:
            raise ValueError("Pedagogical record was not found or is inactive.")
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
                    'pedagogical',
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
                UPDATE pedagogical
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

    def attach_classroom_project_evidence(
        self,
        project_id: int,
        evidence: StoredEvidence,
        uploaded_by_user_id: int,
    ) -> int:
        """Attach evidence metadata to a classroom project.

        Args:
            project_id: Classroom project identifier.
            evidence: Stored evidence metadata.
            uploaded_by_user_id: User who uploaded the evidence.

        Returns:
            int: Evidence metadata identifier.
        """

        owner = self.session.execute(
            text(
                """
                SELECT group_id
                FROM classroom_project
                WHERE id = :project_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"project_id": project_id},
        ).mappings().first()
        if owner is None:
            raise ValueError("Classroom project was not found or is inactive.")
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
                    'classroom_project',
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
                "owner_id": project_id,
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
                UPDATE classroom_project
                SET evidence = :evidence, updated_by_user_id = :uploaded_by_user_id
                WHERE id = :project_id
                """
            ),
            {
                "project_id": project_id,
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
        """Return KPI, result averages, strategy distribution, and records.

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
                    COUNT(DISTINCT ped.id) AS records_count,
                    COUNT(DISTINCT ped.group_id) AS groups_count,
                    COUNT(DISTINCT g.teacher_id) AS teachers_count,
                    COUNT(DISTINCT sub.id) AS subjects_count,
                    COUNT(DISTINCT ef.id) AS evidence_count,
                    COALESCE(SUM(ped.population), 0) AS population_count,
                    COALESCE(ROUND(AVG(ped.high_result), 2), 0) AS avg_high,
                    COALESCE(ROUND(AVG(ped.medium_result), 2), 0) AS avg_medium,
                    COALESCE(ROUND(AVG(ped.low_result), 2), 0) AS avg_low
                FROM pedagogical ped
                JOIN pedagogical_strategy ps ON ps.id = ped.strategy_id
                JOIN groups g ON g.id = ped.group_id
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
                  ON ef.owner_type = 'pedagogical'
                 AND ef.owner_id = ped.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
                WHERE ped.active = TRUE
                  AND ped.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().one()

        strategy_rows = self.session.execute(
            text(
                f"""
                SELECT
                    ps.id AS strategy_id,
                    ps.name AS strategy_name,
                    COUNT(DISTINCT ped.id) AS total
                FROM pedagogical ped
                LEFT JOIN pedagogical_strategy_selection pss
                  ON pss.pedagogical_id = ped.id
                 AND pss.active = TRUE
                 AND pss.deleted_at IS NULL
                JOIN pedagogical_strategy ps ON ps.id = COALESCE(pss.strategy_id, ped.strategy_id)
                JOIN groups g ON g.id = ped.group_id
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
                WHERE ped.active = TRUE
                  AND ped.deleted_at IS NULL
                  {where_sql}
                GROUP BY ps.id, ps.name
                ORDER BY total DESC, ps.name
                """
            ),
            params,
        ).mappings().all()

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    ped.id,
                    ped.year,
                    ped.period,
                    ped.strategy_id,
                    ps.name AS strategy_name,
                    COALESCE(strategy_group.strategy_names, ps.name) AS strategy_names,
                    ps.requires_custom_detail,
                    ped.other_strategy_detail,
                    ped.goal,
                    ped.description,
                    ped.population,
                    ped.obtained_results,
                    ped.support_resource,
                    ped.high_result,
                    ped.medium_result,
                    ped.low_result,
                    ped.evidence,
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
                FROM pedagogical ped
                JOIN pedagogical_strategy ps ON ps.id = ped.strategy_id
                LEFT JOIN LATERAL (
                    SELECT string_agg(strategy_item.name, ', ' ORDER BY strategy_item.id) AS strategy_names
                    FROM pedagogical_strategy_selection selected_strategy
                    JOIN pedagogical_strategy strategy_item ON strategy_item.id = selected_strategy.strategy_id
                    WHERE selected_strategy.pedagogical_id = ped.id
                      AND selected_strategy.active = TRUE
                      AND selected_strategy.deleted_at IS NULL
                      AND strategy_item.active = TRUE
                      AND strategy_item.deleted_at IS NULL
                ) strategy_group ON TRUE
                JOIN groups g ON g.id = ped.group_id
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
                  ON ef.owner_type = 'pedagogical'
                 AND ef.owner_id = ped.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
                WHERE ped.active = TRUE
                  AND ped.deleted_at IS NULL
                  {where_sql}
                GROUP BY
                    ped.id,
                    ps.id,
                    strategy_group.strategy_names,
                    g.id,
                    sub.id,
                    teacher.id,
                    p.id,
                    faculty.id,
                    hq.id
                ORDER BY ped.year DESC, ped.period DESC, sub.name, g.name
                """
            ),
            params,
        ).mappings().all()

        project_where_sql, project_params = self._build_classroom_project_filter_sql(filters)
        project_rows = self.session.execute(
            text(
                f"""
                SELECT
                    cp.id,
                    cp.year,
                    cp.period,
                    cp.project,
                    cp.implementation,
                    cp.high_result,
                    cp.medium_result,
                    cp.low_result,
                    cp.evidence,
                    g.id AS group_id,
                    g.name AS group_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    sub.semester,
                    teacher.id AS teacher_id,
                    teacher.name AS teacher_name,
                    p.id AS program_id,
                    p.name AS program_name,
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
                FROM classroom_project cp
                JOIN groups g ON g.id = cp.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                LEFT JOIN evidence_file ef
                  ON ef.owner_type = 'classroom_project'
                 AND ef.owner_id = cp.id
                 AND ef.active = TRUE
                 AND ef.deleted_at IS NULL
                WHERE cp.active = TRUE
                  AND cp.deleted_at IS NULL
                  {project_where_sql}
                GROUP BY
                    cp.id,
                    g.id,
                    sub.id,
                    teacher.id,
                    p.id
                ORDER BY cp.year DESC, cp.period DESC, sub.semester, sub.name
                """
            ),
            project_params,
        ).mappings().all()

        project_dicts = [dict(row) for row in project_rows]
        record_dicts = [dict(row) for row in rows]
        project_evidence_count = sum(int(row.get("evidence_files_count") or 0) for row in project_dicts)
        evidence_count = int(kpis["evidence_count"] or 0) + project_evidence_count
        if filters.get("_approved_evidence_only"):
            evidence_count = _keep_only_approved_evidence(record_dicts) + _keep_only_approved_evidence(project_dicts)

        return {
            "filters": filters,
            "kpis": {
                "records_count": int(kpis["records_count"] or 0),
                "groups_count": int(kpis["groups_count"] or 0),
                "teachers_count": int(kpis["teachers_count"] or 0),
                "subjects_count": int(kpis["subjects_count"] or 0),
                "evidence_count": evidence_count,
                "population_count": int(kpis["population_count"] or 0),
            },
            "result_distribution": {
                "high": float(kpis["avg_high"] or 0),
                "medium": float(kpis["avg_medium"] or 0),
                "low": float(kpis["avg_low"] or 0),
            },
            "strategy_distribution": [dict(row) for row in strategy_rows],
            "records": record_dicts,
            "classroom_projects": project_dicts,
        }

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return filter values used by pedagogical dashboards.

        Returns:
            dict[str, Any]: Filter option groups.
        """

        extra_queries = {
            "strategies": "SELECT id, name FROM pedagogical_strategy WHERE active = TRUE AND deleted_at IS NULL ORDER BY id",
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
            raise ValueError("The teacher is not assigned to this group.")

    def _build_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable pedagogical dashboard filters.

        Args:
            filters: Raw filter dictionary from the API.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "ped.year",
            "period": "ped.period",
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
        if filters.get("strategy_id") is not None:
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM pedagogical_strategy_selection selected_strategy_filter
                    WHERE selected_strategy_filter.pedagogical_id = ped.id
                      AND selected_strategy_filter.strategy_id = :strategy_id
                      AND selected_strategy_filter.active = TRUE
                      AND selected_strategy_filter.deleted_at IS NULL
                )
                """
            )
            params["strategy_id"] = filters["strategy_id"]
        if filters.get("_approved_evidence_only"):
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM evidence_file approved_ef
                    WHERE approved_ef.owner_type = 'pedagogical'
                      AND approved_ef.owner_id = ped.id
                      AND approved_ef.review_status = 'approved'
                      AND approved_ef.active = TRUE
                      AND approved_ef.deleted_at IS NULL
                )
                """
            )
        return "\n".join(clauses), params

    def _assert_strategies_exist(self, strategy_ids: list[int]) -> None:
        """Validate that all selected pedagogical strategies exist and are active."""

        for strategy_id in strategy_ids:
            found = self.session.execute(
                text(
                    """
                    SELECT 1
                    FROM pedagogical_strategy
                    WHERE id = :strategy_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    """
                ),
                {"strategy_id": strategy_id},
            ).scalar()
            if not found:
                raise ValueError("One or more selected pedagogical strategies are inactive or do not exist.")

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
        if filters.get("_approved_evidence_only"):
            clauses.append(
                """
                AND EXISTS (
                    SELECT 1
                    FROM evidence_file approved_ef
                    WHERE approved_ef.owner_type = 'classroom_project'
                      AND approved_ef.owner_id = cp.id
                      AND approved_ef.review_status = 'approved'
                      AND approved_ef.active = TRUE
                      AND approved_ef.deleted_at IS NULL
                )
                """
            )
        return "\n".join(clauses), params

    def _build_classroom_project_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable classroom-project filters for pedagogical reports."""

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "cp.year",
            "period": "cp.period",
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

    def _map_strategy(self, row: Any) -> PedagogicalStrategy:
        """Convert a SQL row into a strategy domain entity.

        Args:
            row: SQLAlchemy mapping with strategy columns.

        Returns:
            PedagogicalStrategy: Domain entity.
        """

        return PedagogicalStrategy(
            id=int(row["id"]),
            code=row["code"],
            name=row["name"],
            description=row["description"],
            theoretical_basis=row["theoretical_basis"],
            typical_evidence=row["typical_evidence"],
            requires_custom_detail=bool(row["requires_custom_detail"]),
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
