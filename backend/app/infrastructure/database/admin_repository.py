"""PostgreSQL adapter for administrator workflows."""

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.use_cases.admin import AdminValidationError


class PostgresAdminRepository:
    """Stores administrator changes with soft deletion and audit metadata."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_summary(self) -> dict[str, int]:
        """Return active and inactive record counts for the admin home."""

        row = self.session.execute(text("""
            SELECT
              COUNT(*) FILTER (WHERE active AND deleted_at IS NULL) AS active_users,
              COUNT(*) FILTER (WHERE NOT active OR deleted_at IS NOT NULL) AS inactive_users,
              (SELECT COUNT(*) FROM roles WHERE active AND deleted_at IS NULL) AS roles,
              (SELECT COUNT(*) FROM department WHERE active AND deleted_at IS NULL) AS departments,
              (SELECT COUNT(*) FROM programs WHERE active AND deleted_at IS NULL) AS programs,
              (SELECT COUNT(*) FROM groups WHERE active AND deleted_at IS NULL) AS groups
            FROM users
        """)).mappings().one()
        return {key: int(value or 0) for key, value in row.items()}

    def list_users(self, search: str | None, active: bool | None) -> list[dict[str, Any]]:
        """Return users and their scoped role assignments."""

        rows = self.session.execute(text("""
            SELECT u.id, u.document_type, u.document_number, u.email, u.name,
                   u.must_change_password, u.last_login_at, u.active, u.created_at,
                   COALESCE(jsonb_agg(jsonb_build_object(
                     'assignment_id', ar.id, 'role_id', r.id, 'role_name', r.name,
                     'department_id', d.id, 'department_name', d.name
                   ) ORDER BY r.name, d.name) FILTER (WHERE ar.id IS NOT NULL), '[]'::jsonb) AS roles
            FROM users u
            LEFT JOIN assigned_roles ar ON ar.user_id=u.id AND ar.active AND ar.deleted_at IS NULL
            LEFT JOIN roles r ON r.id=ar.role_id AND r.active AND r.deleted_at IS NULL
            LEFT JOIN department d ON d.id=ar.department_id AND d.active AND d.deleted_at IS NULL
            WHERE (CAST(:active AS BOOLEAN) IS NULL OR u.active=CAST(:active AS BOOLEAN))
              AND (CAST(:search AS TEXT) IS NULL OR u.name ILIKE '%' || CAST(:search AS TEXT) || '%'
                   OR u.email ILIKE '%' || CAST(:search AS TEXT) || '%'
                   OR COALESCE(u.document_number, '') ILIKE '%' || CAST(:search AS TEXT) || '%')
            GROUP BY u.id
            ORDER BY u.name
            LIMIT 500
        """), {"search": search, "active": active}).mappings().all()
        return [dict(row) for row in rows]

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        """Return one user profile regardless of activation state."""

        row = self.session.execute(text("""
            SELECT id, document_type, document_number, email, name, active
            FROM users WHERE id=:user_id AND deleted_at IS NULL
        """), {"user_id": user_id}).mappings().first()
        return dict(row) if row else None

    def create_user(self, data: dict[str, Any], password_hash: str, actor_id: int) -> dict[str, Any]:
        """Insert a local user and return the stored profile."""

        try:
            row = self.session.execute(text("""
                INSERT INTO users (document_type, document_number, email, name, password_hash,
                                   must_change_password, active, created_by_user_id, updated_by_user_id)
                VALUES (:document_type, :document_number, lower(:email), :name, :password_hash,
                        TRUE, TRUE, :actor_id, :actor_id)
                RETURNING id, document_type, document_number, email, name, active,
                          must_change_password, last_login_at, created_at, '[]'::jsonb AS roles
            """), {**data, "password_hash": password_hash, "actor_id": actor_id}).mappings().one()
            self.session.commit()
            return dict(row)
        except IntegrityError as exc:
            self.session.rollback()
            raise AdminValidationError("Email or document number is already registered.") from exc

    def update_user(self, user_id: int, data: dict[str, Any], actor_id: int) -> dict[str, Any] | None:
        """Update one user while preserving authentication secrets."""

        try:
            row = self.session.execute(text("""
                UPDATE users SET document_type=:document_type, document_number=:document_number,
                  email=lower(:email), name=:name, active=:active,
                  updated_at=NOW(), updated_by_user_id=:actor_id
                WHERE id=:user_id AND deleted_at IS NULL
                RETURNING id
            """), {**data, "user_id": user_id, "actor_id": actor_id}).mappings().first()
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise AdminValidationError("Email or document number is already registered.") from exc
        return self.get_user(user_id) if row else None

    def reset_user_password(self, user_id: int, password_hash: str, actor_id: int) -> bool:
        """Reset credentials and revoke active sessions for one user."""

        result = self.session.execute(text("""
            UPDATE users SET password_hash=:password_hash, must_change_password=TRUE,
              password_changed_at=NOW(), updated_at=NOW(), updated_by_user_id=:actor_id
            WHERE id=:user_id AND deleted_at IS NULL
        """), {"user_id": user_id, "password_hash": password_hash, "actor_id": actor_id})
        self.session.execute(text("""
            UPDATE auth_refresh_token SET active=FALSE, revoked_at=NOW(), updated_at=NOW()
            WHERE user_id=:user_id AND active AND revoked_at IS NULL
        """), {"user_id": user_id})
        self.session.commit()
        return bool(result.rowcount)

    def list_roles(self) -> list[dict[str, Any]]:
        """Return assignable active roles."""

        return [dict(row) for row in self.session.execute(text(
            "SELECT id, name FROM roles WHERE active AND deleted_at IS NULL ORDER BY name"
        )).mappings().all()]

    def list_departments(self) -> list[dict[str, Any]]:
        """Return units with their headquarters and department type."""

        return [dict(row) for row in self.session.execute(text("""
            SELECT d.id, d.name, d.code, h.name AS headquarter_name, dt.name AS department_type
            FROM department d JOIN headquarter h ON h.id=d.headquarter_id
            LEFT JOIN department_type dt ON dt.id=d.department_type_id
            WHERE d.active AND d.deleted_at IS NULL ORDER BY h.name, d.name
        """)).mappings().all()]

    def assign_role(self, user_id: int, role_id: int, department_id: int, actor_id: int) -> dict[str, Any]:
        """Insert or reactivate a unique scoped role assignment."""

        try:
            row = self.session.execute(text("""
                INSERT INTO assigned_roles (user_id, role_id, department_id, active,
                  created_by_user_id, updated_by_user_id)
                VALUES (:user_id, :role_id, :department_id, TRUE, :actor_id, :actor_id)
                ON CONFLICT (user_id, role_id, department_id) DO UPDATE SET
                  active=TRUE, deleted_at=NULL, deleted_by_user_id=NULL, updated_at=NOW(),
                  updated_by_user_id=EXCLUDED.updated_by_user_id
                RETURNING id AS assignment_id, user_id, role_id, department_id, active
            """), {"user_id": user_id, "role_id": role_id, "department_id": department_id,
                      "actor_id": actor_id}).mappings().one()
            self.session.commit()
            return dict(row)
        except IntegrityError as exc:
            self.session.rollback()
            raise AdminValidationError("User, role, or department does not exist.") from exc

    def deactivate_assignment(self, user_id: int, assignment_id: int, actor_id: int) -> bool:
        """Soft-deactivate one role assignment."""

        result = self.session.execute(text("""
            UPDATE assigned_roles SET active=FALSE, deleted_at=NOW(), deleted_by_user_id=:actor_id,
              updated_at=NOW(), updated_by_user_id=:actor_id
            WHERE id=:assignment_id AND user_id=:user_id AND deleted_at IS NULL
        """), {"assignment_id": assignment_id, "user_id": user_id, "actor_id": actor_id})
        self.session.commit()
        return bool(result.rowcount)

    def get_academic_structure(self) -> dict[str, list[dict[str, Any]]]:
        """Return academic catalogs with labels and parent relationships."""

        queries = {
            "headquarters": "SELECT id,name,headquarter_type,active FROM headquarter WHERE deleted_at IS NULL ORDER BY name",
            "processes": "SELECT id,name,active FROM processes WHERE deleted_at IS NULL ORDER BY name",
            "department_types": "SELECT id,name,active FROM department_type WHERE deleted_at IS NULL ORDER BY name",
            "formation_levels": "SELECT id,name,active FROM formation_level WHERE deleted_at IS NULL ORDER BY name",
            "modalities": "SELECT id,name,active FROM modality WHERE deleted_at IS NULL ORDER BY name",
            "departments": """
                SELECT d.id,d.name,d.code,d.email,d.headquarter_id,d.process_id,d.department_parent,
                       d.department_type_id,d.active,h.name AS headquarter_name,dt.name AS department_type,
                       parent.name AS parent_name
                FROM department d JOIN headquarter h ON h.id=d.headquarter_id
                LEFT JOIN department_type dt ON dt.id=d.department_type_id
                LEFT JOIN department parent ON parent.id=d.department_parent
                WHERE d.deleted_at IS NULL ORDER BY h.name,d.name
            """,
            "programs": """
                SELECT p.*,faculty.name AS faculty_name,level.name AS formation_level_name,modality.name AS modality_name
                FROM programs p JOIN department faculty ON faculty.id=p.faculty_id
                JOIN formation_level level ON level.id=p.formation_level_id
                JOIN modality ON modality.id=p.modality_id
                WHERE p.deleted_at IS NULL ORDER BY faculty.name,p.name
            """,
            "study_plans": """
                SELECT plan.*,program.name AS program_name FROM study_plan plan
                JOIN programs program ON program.id=plan.program_id
                WHERE plan.deleted_at IS NULL ORDER BY program.name,plan.creation_year DESC
            """,
            "curriculum_terms": """
                SELECT term.*,plan.name AS study_plan_name,program.id AS program_id,program.name AS program_name
                FROM curriculum_term term JOIN study_plan plan ON plan.id=term.study_plan_id
                JOIN programs program ON program.id=plan.program_id
                WHERE term.deleted_at IS NULL ORDER BY program.name,plan.name,term.term_number
            """,
            "areas": """
                SELECT area.*,plan.name AS study_plan_name,program.name AS program_name
                FROM areas area JOIN study_plan plan ON plan.id=area.study_plan_id
                JOIN programs program ON program.id=plan.program_id
                WHERE area.deleted_at IS NULL ORDER BY program.name,plan.name,area.name
            """,
            "subjects": """
                SELECT subject_row.*,area.name AS area_name,plan.name AS study_plan_name,
                       program.name AS program_name,term.name AS curriculum_term_name
                FROM subject subject_row JOIN areas area ON area.id=subject_row.area_id
                JOIN study_plan plan ON plan.id=area.study_plan_id JOIN programs program ON program.id=plan.program_id
                LEFT JOIN curriculum_term term ON term.id=subject_row.curriculum_term_id
                WHERE subject_row.deleted_at IS NULL ORDER BY program.name,subject_row.semester,subject_row.name
            """,
            "academic_periods": "SELECT * FROM academic_period WHERE deleted_at IS NULL ORDER BY year DESC,period DESC",
            "cohorts": """
                SELECT cohort_row.*,program.name AS program_name,plan.name AS study_plan_name,
                       period.name AS admission_period_name
                FROM cohort cohort_row JOIN programs program ON program.id=cohort_row.program_id
                JOIN study_plan plan ON plan.id=cohort_row.study_plan_id
                LEFT JOIN academic_period period ON period.id=cohort_row.admission_period_id
                WHERE cohort_row.deleted_at IS NULL ORDER BY program.name,cohort_row.code
            """,
            "term_offerings": """
                SELECT offering.*,cohort_row.code AS cohort_code,program.name AS program_name,
                       term.name AS curriculum_term_name,period.name AS academic_period_name
                FROM cohort_term_offering offering JOIN cohort cohort_row ON cohort_row.id=offering.cohort_id
                JOIN programs program ON program.id=cohort_row.program_id
                JOIN curriculum_term term ON term.id=offering.curriculum_term_id
                JOIN academic_period period ON period.id=offering.academic_period_id
                WHERE offering.deleted_at IS NULL ORDER BY period.year DESC,period.period DESC,program.name,term.term_number
            """,
            "subject_offerings": """
                SELECT offering.id,offering.cohort_term_offering_id,offering.subject_id,offering.active,
                       subject_row.name AS subject_name,term_offering.academic_period_id,term_offering.cohort_id,
                       cohort_row.code AS cohort_code,program.name AS program_name,period.name AS academic_period_name
                FROM subject_offering offering JOIN subject subject_row ON subject_row.id=offering.subject_id
                JOIN cohort_term_offering term_offering ON term_offering.id=offering.cohort_term_offering_id
                JOIN cohort cohort_row ON cohort_row.id=term_offering.cohort_id
                JOIN programs program ON program.id=cohort_row.program_id
                JOIN academic_period period ON period.id=term_offering.academic_period_id
                WHERE offering.deleted_at IS NULL ORDER BY period.year DESC,program.name,subject_row.name
            """,
            "groups": """
                SELECT group_row.id,group_row.name,group_row.year,group_row.period,group_row.teacher_id,
                       group_row.subject_offering_id,group_row.active,subject_row.name AS subject_name,
                       teacher.name AS teacher_name,program.name AS program_name
                FROM groups group_row JOIN subject subject_row ON subject_row.id=group_row.subject_id
                JOIN users teacher ON teacher.id=group_row.teacher_id
                JOIN areas area ON area.id=subject_row.area_id JOIN study_plan plan ON plan.id=area.study_plan_id
                JOIN programs program ON program.id=plan.program_id
                WHERE group_row.deleted_at IS NULL ORDER BY group_row.year DESC,group_row.period DESC,program.name,subject_row.name,group_row.name
            """,
            "student_programs": """
                SELECT assignment.id,assignment.student_id,assignment.program_id,assignment.study_plan_id,
                       assignment.cohort_id,assignment.status,assignment.active,student.name AS student_name,
                       student.email AS student_email,program.name AS program_name,cohort_row.code AS cohort_code
                FROM student_program_enrollment assignment JOIN users student ON student.id=assignment.student_id
                JOIN programs program ON program.id=assignment.program_id JOIN cohort cohort_row ON cohort_row.id=assignment.cohort_id
                WHERE assignment.deleted_at IS NULL ORDER BY program.name,cohort_row.code,student.name
            """,
            "enrollments": """
                SELECT enrollment.id,enrollment.group_id,enrollment.student_id,enrollment.active,
                       student.name AS student_name,group_row.name AS group_name,subject_row.name AS subject_name,
                       program.name AS program_name,group_row.year,group_row.period
                FROM enroll enrollment JOIN users student ON student.id=enrollment.student_id
                JOIN groups group_row ON group_row.id=enrollment.group_id
                JOIN subject subject_row ON subject_row.id=group_row.subject_id
                JOIN areas area ON area.id=subject_row.area_id JOIN study_plan plan ON plan.id=area.study_plan_id
                JOIN programs program ON program.id=plan.program_id
                WHERE enrollment.deleted_at IS NULL
                ORDER BY group_row.year DESC,group_row.period DESC,program.name,subject_row.name,group_row.name,student.name
            """,
            "teachers": """
                SELECT DISTINCT user_row.id,user_row.name,user_row.email FROM users user_row
                JOIN assigned_roles assignment ON assignment.user_id=user_row.id AND assignment.active AND assignment.deleted_at IS NULL
                JOIN roles role_row ON role_row.id=assignment.role_id
                WHERE user_row.active AND user_row.deleted_at IS NULL AND role_row.name IN ('Docente','Docente Currículo','Docente SEA')
                ORDER BY user_row.name
            """,
            "students": """
                SELECT DISTINCT user_row.id,user_row.name,user_row.email FROM users user_row
                JOIN assigned_roles assignment ON assignment.user_id=user_row.id AND assignment.active AND assignment.deleted_at IS NULL
                JOIN roles role_row ON role_row.id=assignment.role_id
                WHERE user_row.active AND user_row.deleted_at IS NULL AND role_row.name='Estudiante'
                ORDER BY user_row.name
            """,
        }
        return {
            key: [dict(row) for row in self.session.execute(text(query)).mappings().all()]
            for key, query in queries.items()
        }

    def create_academic_entity(self, entity_type: str, data: dict[str, Any], actor_id: int) -> dict[str, Any]:
        """Create one academic row and commit all generated dependent records."""

        try:
            result = self._create_academic_entity(entity_type, data, actor_id)
            self.session.commit()
            return result
        except IntegrityError as exc:
            self.session.rollback()
            raise AdminValidationError(self._academic_integrity_message(entity_type)) from exc

    def update_academic_entity(
        self,
        entity_type: str,
        entity_id: int,
        data: dict[str, Any],
        actor_id: int,
    ) -> dict[str, Any] | None:
        """Update one academic row using the same allowlist as creation.

        Args:
            entity_type: Academic entity key.
            entity_id: Existing row identifier.
            data: Normalized entity data.
            actor_id: Administrator applying the update.

        Returns:
            dict[str, Any] | None: Updated identifier payload, or None when not found.
        """

        try:
            result = self._update_academic_entity(entity_type, entity_id, data, actor_id)
            self.session.commit()
            return result
        except IntegrityError as exc:
            self.session.rollback()
            raise AdminValidationError(self._academic_integrity_message(entity_type)) from exc

    def _create_academic_entity(self, entity_type: str, data: dict[str, Any], actor_id: int) -> dict[str, Any]:
        """Insert one allowlisted academic entity without controlling the transaction."""

        defaults = {"active": True, "actor_id": actor_id}
        values = {**defaults, **data}
        self._validate_active_references(entity_type, values)
        statements = {
            "departments": """
                INSERT INTO department(name,code,email,headquarter_id,process_id,department_parent,department_type_id,active,created_by_user_id,updated_by_user_id)
                VALUES(:name,:code,:email,:headquarter_id,:process_id,:department_parent,:department_type_id,:active,:actor_id,:actor_id) RETURNING id
            """,
            "programs": """
                INSERT INTO programs(name,faculty_id,snies_code,single_registration,status,academic_level,formation_level_id,modality_id,recognition,active,created_by_user_id,updated_by_user_id)
                VALUES(:name,:faculty_id,:snies_code,:single_registration,:status,:academic_level,:formation_level_id,:modality_id,:recognition,:active,:actor_id,:actor_id) RETURNING id
            """,
            "study_plans": """
                INSERT INTO study_plan(name,program_id,credits,subjects,semesters,creation_year,entry_profile,active,created_by_user_id,updated_by_user_id)
                VALUES(:name,:program_id,:credits,:subjects,:semesters,:creation_year,:entry_profile,:active,:actor_id,:actor_id) RETURNING id
            """,
            "areas": """
                INSERT INTO areas(name,study_plan_id,active,created_by_user_id,updated_by_user_id)
                VALUES(:name,:study_plan_id,:active,:actor_id,:actor_id) RETURNING id
            """,
            "curriculum_terms": """
                INSERT INTO curriculum_term(study_plan_id,term_number,name,active,created_by_user_id,updated_by_user_id)
                VALUES(:study_plan_id,:term_number,:name,:active,:actor_id,:actor_id) RETURNING id
            """,
            "academic_periods": """
                INSERT INTO academic_period(year,period,name,starts_on,ends_on,active,created_by_user_id,updated_by_user_id)
                VALUES(:year,:period,:name,:starts_on,:ends_on,:active,:actor_id,:actor_id) RETURNING id
            """,
            "cohorts": """
                INSERT INTO cohort(program_id,study_plan_id,admission_period_id,code,name,active,created_by_user_id,updated_by_user_id)
                VALUES(:program_id,:study_plan_id,:admission_period_id,:code,:name,:active,:actor_id,:actor_id) RETURNING id
            """,
        }
        values.setdefault("department_parent", None)
        values.setdefault("single_registration", None)
        values.setdefault("status", "Activo")
        values.setdefault("recognition", "n/a")
        values.setdefault("starts_on", None)
        values.setdefault("ends_on", None)
        values.setdefault("admission_period_id", None)
        values.setdefault("entry_profile", None)
        values.setdefault("name", values.get("code"))

        if entity_type in statements:
            entity_id = int(self.session.execute(text(statements[entity_type]), values).scalar_one())
            if entity_type == "study_plans":
                self.session.execute(text("""
                    INSERT INTO curriculum_term(study_plan_id,term_number,name,created_by_user_id,updated_by_user_id)
                    SELECT :plan_id,number,'Semestre ' || number,:actor_id,:actor_id
                    FROM generate_series(1,:semesters) number
                    ON CONFLICT(study_plan_id,term_number) DO NOTHING
                """), {"plan_id": entity_id, "semesters": values["semesters"], "actor_id": actor_id})
            return {"id": entity_id, "entity_type": entity_type}

        if entity_type == "subjects":
            values.setdefault("requirements", None)
            entity_id = self.session.execute(text("""
                INSERT INTO subject(name,area_id,study_plan_id,curriculum_term_id,semester,credits,hours_aw,hours_iw,
                  subject_type,subject_modality,subject_component,requirements,active,created_by_user_id,updated_by_user_id)
                SELECT :name,area.id,area.study_plan_id,term.id,term.term_number,:credits,:hours_aw,:hours_iw,
                  :subject_type,:subject_modality,:subject_component,:requirements,:active,:actor_id,:actor_id
                FROM areas area JOIN curriculum_term term ON term.id=:curriculum_term_id AND term.study_plan_id=area.study_plan_id
                WHERE area.id=:area_id AND area.active AND area.deleted_at IS NULL AND term.active AND term.deleted_at IS NULL
                RETURNING id
            """), values).scalar_one_or_none()
            if entity_id is None:
                raise AdminValidationError("The area and semester must belong to the same active study plan.")
            return {"id": int(entity_id), "entity_type": entity_type}

        if entity_type == "term_offerings":
            offering_id = self.session.execute(text("""
                INSERT INTO cohort_term_offering(cohort_id,study_plan_id,curriculum_term_id,academic_period_id,active,created_by_user_id,updated_by_user_id)
                SELECT cohort_row.id,cohort_row.study_plan_id,term.id,:academic_period_id,:active,:actor_id,:actor_id
                FROM cohort cohort_row JOIN curriculum_term term ON term.id=:curriculum_term_id AND term.study_plan_id=cohort_row.study_plan_id
                JOIN academic_period period ON period.id=:academic_period_id
                WHERE cohort_row.id=:cohort_id AND cohort_row.active AND cohort_row.deleted_at IS NULL
                  AND term.active AND term.deleted_at IS NULL
                  AND period.active AND period.deleted_at IS NULL
                ON CONFLICT(cohort_id,curriculum_term_id,academic_period_id) DO UPDATE SET
                  active=EXCLUDED.active,deleted_at=NULL,updated_at=NOW(),updated_by_user_id=EXCLUDED.updated_by_user_id
                RETURNING id,curriculum_term_id
            """), values).mappings().first()
            if offering_id is None:
                raise AdminValidationError("The cohort, semester, and period must be active and belong to the same plan.")
            self.session.execute(text("""
                INSERT INTO subject_offering(cohort_term_offering_id,curriculum_term_id,subject_id,created_by_user_id,updated_by_user_id)
                SELECT :offering_id,:term_id,subject_row.id,:actor_id,:actor_id FROM subject subject_row
                WHERE subject_row.curriculum_term_id=:term_id AND subject_row.active AND subject_row.deleted_at IS NULL
                ON CONFLICT(cohort_term_offering_id,subject_id) DO UPDATE SET
                  active=TRUE,deleted_at=NULL,updated_at=NOW(),updated_by_user_id=EXCLUDED.updated_by_user_id
            """), {"offering_id": offering_id["id"], "term_id": offering_id["curriculum_term_id"], "actor_id": actor_id})
            return {"id": int(offering_id["id"]), "entity_type": entity_type}

        if entity_type == "subject_offerings":
            entity_id = self.session.execute(text("""
                INSERT INTO subject_offering(cohort_term_offering_id,curriculum_term_id,subject_id,active,created_by_user_id,updated_by_user_id)
                SELECT term_offering.id,term_offering.curriculum_term_id,subject_row.id,:active,:actor_id,:actor_id
                FROM cohort_term_offering term_offering
                JOIN subject subject_row ON subject_row.id=:subject_id
                  AND subject_row.curriculum_term_id=term_offering.curriculum_term_id
                WHERE term_offering.id=:cohort_term_offering_id
                  AND term_offering.active AND term_offering.deleted_at IS NULL
                  AND subject_row.active AND subject_row.deleted_at IS NULL
                ON CONFLICT(cohort_term_offering_id,subject_id) DO UPDATE SET
                  active=EXCLUDED.active,deleted_at=NULL,updated_at=NOW(),updated_by_user_id=EXCLUDED.updated_by_user_id
                RETURNING id
            """), values).scalar_one_or_none()
            if entity_id is None:
                raise AdminValidationError("The term offering and subject must be active and belong to the same semester.")
            return {"id": int(entity_id), "entity_type": entity_type}

        if entity_type == "groups":
            entity_id = self.session.execute(text("""
                INSERT INTO groups(subject_id,academic_period_id,subject_offering_id,name,year,period,teacher_id,active,created_by_user_id,updated_by_user_id)
                SELECT subject_offering.subject_id,term_offering.academic_period_id,subject_offering.id,:name,
                       period.year,period.period,teacher.id,:active,:actor_id,:actor_id
                FROM subject_offering JOIN cohort_term_offering term_offering ON term_offering.id=subject_offering.cohort_term_offering_id
                JOIN academic_period period ON period.id=term_offering.academic_period_id
                JOIN users teacher ON teacher.id=:teacher_id AND teacher.active AND teacher.deleted_at IS NULL
                WHERE subject_offering.id=:subject_offering_id AND subject_offering.active AND term_offering.active
                  AND subject_offering.deleted_at IS NULL AND term_offering.deleted_at IS NULL
                  AND period.active AND period.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM assigned_roles assignment JOIN roles role_row ON role_row.id=assignment.role_id
                    WHERE assignment.user_id=teacher.id AND assignment.active AND assignment.deleted_at IS NULL
                      AND role_row.name IN ('Docente','Docente Currículo','Docente SEA'))
                RETURNING id
            """), values).scalar_one_or_none()
            if entity_id is None:
                raise AdminValidationError("The subject offering or teacher assignment is not active.")
            return {"id": int(entity_id), "entity_type": entity_type}

        if entity_type == "student_programs":
            values.setdefault("status", "active")
            entity_id = self.session.execute(text("""
                INSERT INTO student_program_enrollment(student_id,program_id,study_plan_id,cohort_id,admission_period_id,status,active,created_by_user_id,updated_by_user_id)
                SELECT student.id,cohort_row.program_id,cohort_row.study_plan_id,cohort_row.id,cohort_row.admission_period_id,
                       :status,:active,:actor_id,:actor_id
                FROM users student JOIN cohort cohort_row ON cohort_row.id=:cohort_id AND cohort_row.active
                WHERE student.id=:student_id AND student.active AND student.deleted_at IS NULL
                  AND cohort_row.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM assigned_roles assignment JOIN roles role_row ON role_row.id=assignment.role_id
                    WHERE assignment.user_id=student.id AND assignment.active AND assignment.deleted_at IS NULL AND role_row.name='Estudiante')
                ON CONFLICT(student_id,cohort_id) DO UPDATE SET status=EXCLUDED.status,active=TRUE,deleted_at=NULL,
                  updated_at=NOW(),updated_by_user_id=EXCLUDED.updated_by_user_id RETURNING id
            """), values).scalar_one_or_none()
            if entity_id is None:
                raise AdminValidationError("The selected user must have an active Student role and the cohort must be active.")
            return {"id": int(entity_id), "entity_type": entity_type}

        if entity_type == "enrollments":
            entity_id = self.session.execute(text("""
                INSERT INTO enroll(group_id,student_id,active,created_by_user_id,updated_by_user_id)
                SELECT group_row.id,:student_id,:active,:actor_id,:actor_id FROM groups group_row
                JOIN subject_offering subject_offering ON subject_offering.id=group_row.subject_offering_id
                JOIN cohort_term_offering term_offering ON term_offering.id=subject_offering.cohort_term_offering_id
                WHERE group_row.id=:group_id AND group_row.active AND group_row.deleted_at IS NULL
                  AND subject_offering.active AND subject_offering.deleted_at IS NULL
                  AND term_offering.active AND term_offering.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM student_program_enrollment assignment
                    WHERE assignment.student_id=:student_id AND assignment.cohort_id=term_offering.cohort_id
                      AND assignment.active AND assignment.deleted_at IS NULL)
                ON CONFLICT(group_id,student_id) DO UPDATE SET active=TRUE,deleted_at=NULL,
                  updated_at=NOW(),updated_by_user_id=EXCLUDED.updated_by_user_id RETURNING id
            """), values).scalar_one_or_none()
            if entity_id is None:
                raise AdminValidationError("The student must belong to the same cohort as the selected active group.")
            return {"id": int(entity_id), "entity_type": entity_type}

        raise AdminValidationError("Unsupported academic entity type.")

    def _update_academic_entity(
        self,
        entity_type: str,
        entity_id: int,
        data: dict[str, Any],
        actor_id: int,
    ) -> dict[str, Any] | None:
        """Update one allowlisted academic entity without controlling transaction."""

        values = {**data, "entity_id": entity_id, "actor_id": actor_id}
        values.setdefault("department_parent", None)
        values.setdefault("single_registration", None)
        values.setdefault("status", "Activo")
        values.setdefault("recognition", "n/a")
        values.setdefault("starts_on", None)
        values.setdefault("ends_on", None)
        values.setdefault("admission_period_id", None)
        values.setdefault("name", values.get("code"))
        self._validate_active_references(entity_type, values)

        statements = {
            "departments": """
                UPDATE department SET name=:name,code=:code,email=:email,headquarter_id=:headquarter_id,
                  process_id=:process_id,department_parent=:department_parent,department_type_id=:department_type_id,
                  active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "programs": """
                UPDATE programs SET name=:name,faculty_id=:faculty_id,snies_code=:snies_code,
                  single_registration=:single_registration,status=:status,academic_level=:academic_level,
                  formation_level_id=:formation_level_id,modality_id=:modality_id,recognition=:recognition,
                  active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "study_plans": """
                UPDATE study_plan SET name=:name,program_id=:program_id,credits=:credits,subjects=:subjects,
                  semesters=:semesters,creation_year=:creation_year,entry_profile=:entry_profile,
                  active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "areas": """
                UPDATE areas SET name=:name,study_plan_id=:study_plan_id,active=:active,
                  updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "curriculum_terms": """
                UPDATE curriculum_term SET study_plan_id=:study_plan_id,term_number=:term_number,name=:name,
                  active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "academic_periods": """
                UPDATE academic_period SET year=:year,period=:period,name=:name,starts_on=:starts_on,ends_on=:ends_on,
                  active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
            "cohorts": """
                UPDATE cohort SET program_id=:program_id,study_plan_id=:study_plan_id,
                  admission_period_id=:admission_period_id,code=:code,name=:name,active=:active,
                  updated_at=NOW(),updated_by_user_id=:actor_id
                WHERE id=:entity_id AND deleted_at IS NULL RETURNING id
            """,
        }
        if entity_type in statements:
            updated_id = self.session.execute(text(statements[entity_type]), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "subjects":
            values.setdefault("requirements", None)
            updated_id = self.session.execute(text("""
                UPDATE subject AS subject_row
                SET name=:name,area_id=area.id,study_plan_id=area.study_plan_id,curriculum_term_id=term.id,
                    semester=term.term_number,credits=:credits,hours_aw=:hours_aw,hours_iw=:hours_iw,
                    subject_type=:subject_type,subject_modality=:subject_modality,
                    subject_component=:subject_component,requirements=:requirements,active=:active,
                    updated_at=NOW(),updated_by_user_id=:actor_id
                FROM areas area
                JOIN curriculum_term term ON term.id=:curriculum_term_id AND term.study_plan_id=area.study_plan_id
                WHERE subject_row.id=:entity_id AND area.id=:area_id
                  AND subject_row.deleted_at IS NULL AND area.active AND area.deleted_at IS NULL
                  AND term.active AND term.deleted_at IS NULL
                RETURNING subject_row.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "term_offerings":
            updated_id = self.session.execute(text("""
                UPDATE cohort_term_offering AS offering
                SET cohort_id=cohort_row.id,study_plan_id=cohort_row.study_plan_id,
                    curriculum_term_id=term.id,academic_period_id=period.id,active=:active,
                    updated_at=NOW(),updated_by_user_id=:actor_id
                FROM cohort cohort_row
                JOIN curriculum_term term ON term.id=:curriculum_term_id AND term.study_plan_id=cohort_row.study_plan_id
                JOIN academic_period period ON period.id=:academic_period_id
                WHERE offering.id=:entity_id AND cohort_row.id=:cohort_id
                  AND offering.deleted_at IS NULL
                  AND cohort_row.active AND cohort_row.deleted_at IS NULL
                  AND term.active AND term.deleted_at IS NULL
                  AND period.active AND period.deleted_at IS NULL
                RETURNING offering.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "subject_offerings":
            updated_id = self.session.execute(text("""
                UPDATE subject_offering AS offering
                SET cohort_term_offering_id=term_offering.id,curriculum_term_id=term_offering.curriculum_term_id,
                    subject_id=subject_row.id,active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                FROM cohort_term_offering term_offering
                JOIN subject subject_row ON subject_row.id=:subject_id
                  AND subject_row.curriculum_term_id=term_offering.curriculum_term_id
                WHERE offering.id=:entity_id AND term_offering.id=:cohort_term_offering_id
                  AND offering.deleted_at IS NULL
                  AND term_offering.active AND term_offering.deleted_at IS NULL
                  AND subject_row.active AND subject_row.deleted_at IS NULL
                RETURNING offering.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "groups":
            updated_id = self.session.execute(text("""
                UPDATE groups AS group_row
                SET subject_id=subject_offering.subject_id,academic_period_id=term_offering.academic_period_id,
                    subject_offering_id=subject_offering.id,name=:name,year=period.year,period=period.period,
                    teacher_id=teacher.id,active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                FROM subject_offering
                JOIN cohort_term_offering term_offering ON term_offering.id=subject_offering.cohort_term_offering_id
                JOIN academic_period period ON period.id=term_offering.academic_period_id
                JOIN users teacher ON teacher.id=:teacher_id AND teacher.active AND teacher.deleted_at IS NULL
                WHERE group_row.id=:entity_id AND subject_offering.id=:subject_offering_id
                  AND group_row.deleted_at IS NULL
                  AND subject_offering.active AND subject_offering.deleted_at IS NULL
                  AND term_offering.active AND term_offering.deleted_at IS NULL
                  AND period.active AND period.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM assigned_roles assignment JOIN roles role_row ON role_row.id=assignment.role_id
                    WHERE assignment.user_id=teacher.id AND assignment.active AND assignment.deleted_at IS NULL
                      AND role_row.name IN ('Docente','Docente Currículo','Docente SEA'))
                RETURNING group_row.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "student_programs":
            values.setdefault("status", "active")
            updated_id = self.session.execute(text("""
                UPDATE student_program_enrollment AS assignment
                SET student_id=student.id,program_id=cohort_row.program_id,study_plan_id=cohort_row.study_plan_id,
                    cohort_id=cohort_row.id,admission_period_id=cohort_row.admission_period_id,status=:status,
                    active=:active,updated_at=NOW(),updated_by_user_id=:actor_id
                FROM users student
                JOIN cohort cohort_row ON cohort_row.id=:cohort_id AND cohort_row.active
                WHERE assignment.id=:entity_id AND student.id=:student_id
                  AND assignment.deleted_at IS NULL AND student.active AND student.deleted_at IS NULL
                  AND cohort_row.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM assigned_roles role_assignment JOIN roles role_row ON role_row.id=role_assignment.role_id
                    WHERE role_assignment.user_id=student.id AND role_assignment.active AND role_assignment.deleted_at IS NULL
                      AND role_row.name='Estudiante')
                RETURNING assignment.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        if entity_type == "enrollments":
            updated_id = self.session.execute(text("""
                UPDATE enroll AS enrollment
                SET group_id=group_row.id,student_id=:student_id,active=:active,
                    updated_at=NOW(),updated_by_user_id=:actor_id
                FROM groups group_row
                JOIN subject_offering subject_offering ON subject_offering.id=group_row.subject_offering_id
                JOIN cohort_term_offering term_offering ON term_offering.id=subject_offering.cohort_term_offering_id
                WHERE enrollment.id=:entity_id AND group_row.id=:group_id
                  AND enrollment.deleted_at IS NULL AND group_row.active AND group_row.deleted_at IS NULL
                  AND subject_offering.active AND subject_offering.deleted_at IS NULL
                  AND term_offering.active AND term_offering.deleted_at IS NULL
                  AND EXISTS(SELECT 1 FROM student_program_enrollment assignment
                    WHERE assignment.student_id=:student_id AND assignment.cohort_id=term_offering.cohort_id
                      AND assignment.active AND assignment.deleted_at IS NULL)
                RETURNING enrollment.id
            """), values).scalar_one_or_none()
            return {"id": int(updated_id), "entity_type": entity_type} if updated_id is not None else None

        raise AdminValidationError("Unsupported academic entity type.")

    def set_academic_entity_status(self, entity_type: str, entity_id: int, active: bool, actor_id: int) -> bool:
        """Soft-activate or deactivate one allowlisted academic entity."""

        tables = {
            "departments": "department", "programs": "programs", "study_plans": "study_plan",
            "areas": "areas", "subjects": "subject", "curriculum_terms": "curriculum_term",
            "academic_periods": "academic_period", "cohorts": "cohort",
            "term_offerings": "cohort_term_offering", "subject_offerings": "subject_offering", "groups": "groups",
            "student_programs": "student_program_enrollment", "enrollments": "enroll",
        }
        table_name = tables.get(entity_type)
        if table_name is None:
            raise AdminValidationError("Unsupported academic entity type.")
        if active:
            self._validate_status_reactivation(entity_type, entity_id)
        result = self.session.execute(text(
            f"UPDATE {table_name} SET active=:active,updated_at=NOW(),updated_by_user_id=:actor_id "
            "WHERE id=:entity_id AND deleted_at IS NULL"
        ), {"active": active, "actor_id": actor_id, "entity_id": entity_id})
        self.session.commit()
        return bool(result.rowcount)

    def import_academic_rows(
        self,
        entity_type: str,
        rows: list[dict[str, Any]],
        actor_id: int,
        filename: str,
        dry_run: bool,
    ) -> dict[str, Any]:
        """Validate rows in savepoints and optionally commit all successful rows."""

        errors: list[dict[str, Any]] = []
        successful_rows = 0
        for index, row in enumerate(rows, start=2):
            try:
                with self.session.begin_nested():
                    self._create_academic_entity(entity_type, row, actor_id)
                successful_rows += 1
            except (IntegrityError, AdminValidationError) as exc:
                errors.append({"row": index, "message": str(exc.orig) if isinstance(exc, IntegrityError) else str(exc)})
        if dry_run or errors:
            self.session.rollback()
            status = "validated" if not errors else "failed"
        else:
            self.session.commit()
            status = "completed"

        batch_id = self.session.execute(text("""
            INSERT INTO admin_import_batch(entity_type,original_filename,dry_run,status,total_rows,successful_rows,
              failed_rows,errors,created_by_user_id,updated_by_user_id)
            VALUES(:entity_type,:filename,:dry_run,:status,:total,:successful,:failed,CAST(:errors AS JSONB),:actor_id,:actor_id)
            RETURNING id
        """), {
            "entity_type": entity_type, "filename": filename, "dry_run": dry_run, "status": status,
            "total": len(rows), "successful": successful_rows if not errors else 0,
            "failed": len(errors), "errors": json.dumps(errors[:100]), "actor_id": actor_id,
        }).scalar_one()
        self.session.commit()
        return {
            "batch_id": int(batch_id), "entity_type": entity_type, "dry_run": dry_run, "status": status,
            "total_rows": len(rows), "successful_rows": successful_rows if not errors else 0,
            "failed_rows": len(errors), "errors": errors[:100],
        }

    @staticmethod
    def _academic_integrity_message(entity_type: str) -> str:
        """Return a stable user-facing message for relational or uniqueness failures."""

        return f"The {entity_type} record duplicates existing data or references an incompatible hierarchy."

    def _validate_active_references(self, entity_type: str, data: dict[str, Any]) -> None:
        """Reject links to inactive parents before relying on foreign keys."""

        references = {
            "departments": [
                ("headquarter", "headquarter_id", "The selected headquarter is inactive."),
                ("processes", "process_id", "The selected institutional process is inactive."),
                ("department_type", "department_type_id", "The selected department type is inactive."),
                ("department", "department_parent", "The selected parent department is inactive."),
            ],
            "programs": [
                ("department", "faculty_id", "The selected faculty is inactive."),
                ("formation_level", "formation_level_id", "The selected formation level is inactive."),
                ("modality", "modality_id", "The selected modality is inactive."),
            ],
            "study_plans": [("programs", "program_id", "The selected program is inactive.")],
            "curriculum_terms": [("study_plan", "study_plan_id", "The selected study plan is inactive.")],
            "areas": [("study_plan", "study_plan_id", "The selected study plan is inactive.")],
            "cohorts": [
                ("programs", "program_id", "The selected program is inactive."),
                ("study_plan", "study_plan_id", "The selected study plan is inactive."),
                ("academic_period", "admission_period_id", "The selected admission period is inactive."),
            ],
            "term_offerings": [
                ("cohort", "cohort_id", "The selected cohort is inactive."),
                ("curriculum_term", "curriculum_term_id", "The selected semester is inactive."),
                ("academic_period", "academic_period_id", "The selected academic period is inactive."),
            ],
            "subject_offerings": [
                ("cohort_term_offering", "cohort_term_offering_id", "The selected term offering is inactive."),
                ("subject", "subject_id", "The selected subject is inactive."),
            ],
            "groups": [
                ("subject_offering", "subject_offering_id", "The selected subject offering is inactive."),
                ("users", "teacher_id", "The selected teacher is inactive."),
            ],
            "student_programs": [
                ("users", "student_id", "The selected student is inactive."),
                ("cohort", "cohort_id", "The selected cohort is inactive."),
            ],
            "enrollments": [
                ("groups", "group_id", "The selected group is inactive."),
                ("users", "student_id", "The selected student is inactive."),
            ],
        }
        for table_name, field_name, message in references.get(entity_type, []):
            value = data.get(field_name)
            if value is not None and not self._is_active_row(table_name, int(value)):
                raise AdminValidationError(message)

    def _is_active_row(self, table_name: str, row_id: int) -> bool:
        """Return whether a row can be used as a new active relationship target."""

        result = self.session.execute(text(
            f"SELECT 1 FROM {table_name} WHERE id=:row_id AND active=TRUE AND deleted_at IS NULL"
        ), {"row_id": row_id}).scalar_one_or_none()
        return result is not None

    def _validate_status_reactivation(self, entity_type: str, entity_id: int) -> None:
        """Ensure an inactive child cannot be reactivated under inactive parents."""

        row = self._status_reactivation_data(entity_type, entity_id)
        if row is None:
            return
        self._validate_active_references(entity_type, row)

    def _status_reactivation_data(self, entity_type: str, entity_id: int) -> dict[str, Any] | None:
        """Load reference fields needed to validate an activation request."""

        queries = {
            "departments": "SELECT headquarter_id,process_id,department_parent,department_type_id FROM department WHERE id=:entity_id AND deleted_at IS NULL",
            "programs": "SELECT faculty_id,formation_level_id,modality_id FROM programs WHERE id=:entity_id AND deleted_at IS NULL",
            "study_plans": "SELECT program_id FROM study_plan WHERE id=:entity_id AND deleted_at IS NULL",
            "curriculum_terms": "SELECT study_plan_id FROM curriculum_term WHERE id=:entity_id AND deleted_at IS NULL",
            "areas": "SELECT study_plan_id FROM areas WHERE id=:entity_id AND deleted_at IS NULL",
            "cohorts": "SELECT program_id,study_plan_id,admission_period_id FROM cohort WHERE id=:entity_id AND deleted_at IS NULL",
            "term_offerings": "SELECT cohort_id,curriculum_term_id,academic_period_id FROM cohort_term_offering WHERE id=:entity_id AND deleted_at IS NULL",
            "subject_offerings": "SELECT cohort_term_offering_id,subject_id FROM subject_offering WHERE id=:entity_id AND deleted_at IS NULL",
            "groups": "SELECT subject_offering_id,teacher_id FROM groups WHERE id=:entity_id AND deleted_at IS NULL",
            "student_programs": "SELECT student_id,cohort_id FROM student_program_enrollment WHERE id=:entity_id AND deleted_at IS NULL",
            "enrollments": "SELECT group_id,student_id FROM enroll WHERE id=:entity_id AND deleted_at IS NULL",
        }
        query = queries.get(entity_type)
        if query is None:
            return None
        row = self.session.execute(text(query), {"entity_id": entity_id}).mappings().first()
        return dict(row) if row else None
