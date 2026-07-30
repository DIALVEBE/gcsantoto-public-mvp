"""HTTP routes for teacher submission tracking and edits."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db_session
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import require_roles
from app.interfaces.api.schemas import AuthMessageOut


router = APIRouter(prefix="/teacher-submissions", tags=["Teacher Submissions"])


class TeacherSubmissionUpdateIn(BaseModel):
    """Editable teacher-submission fields shared by curricular modules."""

    strategy: str | None = Field(default=None, max_length=255)
    goal: str | None = Field(default=None, max_length=255)
    description: str | None = None
    obtained_results: str | None = None
    support_resource: str | None = None
    competences: str | None = None
    evidence: str | None = None
    high_result: int | None = Field(default=None, ge=0, le=100)
    medium_result: int | None = Field(default=None, ge=0, le=100)
    low_result: int | None = Field(default=None, ge=0, le=100)


MODULE_TABLES: dict[str, dict[str, Any]] = {
    "environmental": {
        "table": "environmental",
        "teacher_column": "g.teacher_id",
        "join": """
            JOIN groups g ON g.id = record.group_id
            JOIN subject sub ON sub.id = g.subject_id
            JOIN areas ar ON ar.id = sub.area_id
            JOIN study_plan sp ON sp.id = ar.study_plan_id
            JOIN programs p ON p.id = sp.program_id
        """,
        "fields": {"strategy", "description", "obtained_results", "support_resource", "high_result", "medium_result", "low_result", "evidence"},
    },
    "pedagogical": {
        "table": "pedagogical",
        "teacher_column": "g.teacher_id",
        "join": """
            JOIN groups g ON g.id = record.group_id
            JOIN subject sub ON sub.id = g.subject_id
            JOIN areas ar ON ar.id = sub.area_id
            JOIN study_plan sp ON sp.id = ar.study_plan_id
            JOIN programs p ON p.id = sp.program_id
        """,
        "fields": {"goal", "description", "obtained_results", "support_resource", "high_result", "medium_result", "low_result", "evidence"},
    },
    "internationalization": {
        "table": "internationalization",
        "teacher_column": "COALESCE(g.teacher_id, record.created_by_user_id)",
        "join": """
            LEFT JOIN groups g ON g.id = record.group_id
            LEFT JOIN subject sub ON sub.id = g.subject_id
            LEFT JOIN areas ar ON ar.id = sub.area_id
            LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
            JOIN programs p ON p.id = COALESCE(record.program_id, sp.program_id)
        """,
        "fields": {"description", "obtained_results", "support_resource", "high_result", "medium_result", "low_result", "evidence"},
    },
    "saber_pro": {
        "table": "saber_pro",
        "teacher_column": "COALESCE(g.teacher_id, record.created_by_user_id)",
        "join": """
            LEFT JOIN groups g ON g.id = record.group_id
            LEFT JOIN subject sub ON sub.id = g.subject_id
            LEFT JOIN areas ar ON ar.id = sub.area_id
            LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
            JOIN programs p ON p.id = COALESCE(record.program_id, sp.program_id)
        """,
        "fields": {"description", "competences", "support_resource", "high_result", "medium_result", "low_result", "evidence"},
    },
    "innovation_entrepreneurship": {
        "table": "innovation_entrepreneurship",
        "teacher_column": "COALESCE(g.teacher_id, record.created_by_user_id)",
        "join": """
            LEFT JOIN groups g ON g.id = record.group_id
            LEFT JOIN subject sub ON sub.id = g.subject_id
            LEFT JOIN areas ar ON ar.id = sub.area_id
            LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
            JOIN programs p ON p.id = COALESCE(record.program_id, sp.program_id)
        """,
        "fields": {"strategy", "description", "high_result", "medium_result", "low_result", "evidence"},
    },
}


@router.get("/mine")
def list_my_submissions(
    session: Annotated[Session, Depends(get_db_session)],
    current_user: Annotated[AuthUser, Depends(require_roles("Docente"))],
) -> list[dict[str, Any]]:
    """Return all curricular module submissions created by the authenticated teacher."""

    rows = session.execute(
        text(
            """
            SELECT *
            FROM (
                SELECT 'environmental' AS owner_type, env.id AS owner_id, env.year, env.period,
                       env.created_at, env.updated_at, env.strategy AS title, env.description,
                       env.obtained_results, env.support_resource, NULL::text AS competences,
                       NULL::text AS goal, env.evidence, env.high_result, env.medium_result, env.low_result,
                       g.id AS group_id, g.name AS group_name, sub.name AS subject_name, p.name AS program_name,
                       teacher.id AS teacher_id
                FROM environmental env
                JOIN groups g ON g.id = env.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                WHERE env.active = TRUE AND env.deleted_at IS NULL

                UNION ALL

                SELECT 'pedagogical', ped.id, ped.year, ped.period, ped.created_at, ped.updated_at,
                       ped.goal, ped.description, ped.obtained_results, ped.support_resource,
                       NULL::text, ped.goal, ped.evidence, ped.high_result, ped.medium_result, ped.low_result,
                       g.id, g.name, sub.name, p.name, teacher.id
                FROM pedagogical ped
                JOIN groups g ON g.id = ped.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                WHERE ped.active = TRUE AND ped.deleted_at IS NULL

                UNION ALL

                SELECT 'internationalization', intl.id, intl.year, intl.period, intl.created_at, intl.updated_at,
                       intl.description, intl.description, intl.obtained_results, intl.support_resource,
                       NULL::text, NULL::text, intl.evidence, intl.high_result, intl.medium_result, intl.low_result,
                       g.id, g.name, sub.name, p.name, COALESCE(g.teacher_id, intl.created_by_user_id)
                FROM internationalization intl
                LEFT JOIN groups g ON g.id = intl.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(intl.program_id, sp.program_id)
                WHERE intl.active = TRUE AND intl.deleted_at IS NULL

                UNION ALL

                SELECT 'saber_pro', spx.id, spx.year, spx.period, spx.created_at, spx.updated_at,
                       spx.description, spx.description, NULL::text, spx.support_resource,
                       spx.competences, NULL::text, spx.evidence, spx.high_result, spx.medium_result, spx.low_result,
                       g.id, g.name, sub.name, p.name, COALESCE(g.teacher_id, spx.created_by_user_id)
                FROM saber_pro spx
                LEFT JOIN groups g ON g.id = spx.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(spx.program_id, plan.program_id)
                WHERE spx.active = TRUE AND spx.deleted_at IS NULL

                UNION ALL

                SELECT 'innovation_entrepreneurship', inv.id, inv.year, inv.period, inv.created_at, inv.updated_at,
                       inv.strategy, inv.description, NULL::text, NULL::text, NULL::text, NULL::text,
                       inv.evidence, inv.high_result, inv.medium_result, inv.low_result,
                       g.id, g.name, sub.name, p.name, COALESCE(g.teacher_id, inv.created_by_user_id)
                FROM innovation_entrepreneurship inv
                LEFT JOIN groups g ON g.id = inv.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(inv.program_id, plan.program_id)
                WHERE inv.active = TRUE AND inv.deleted_at IS NULL
            ) submissions
            WHERE teacher_id = :teacher_id
            ORDER BY updated_at DESC, created_at DESC
            """
        ),
        {"teacher_id": current_user.id},
    ).mappings().all()
    submissions = [dict(row) for row in rows]
    if not submissions:
        return []
    status_by_owner = _load_review_statuses(session, submissions)
    changes_by_owner = _load_latest_changes(session, submissions)
    for submission in submissions:
        key = (submission["owner_type"], int(submission["owner_id"]))
        submission["review_summary"] = status_by_owner.get(key, _empty_review_summary())
        submission["latest_change"] = changes_by_owner.get(key)
    return submissions


@router.patch("/{owner_type}/{owner_id}", response_model=AuthMessageOut)
def update_my_submission(
    owner_type: str,
    owner_id: int,
    payload: TeacherSubmissionUpdateIn,
    session: Annotated[Session, Depends(get_db_session)],
    current_user: Annotated[AuthUser, Depends(require_roles("Docente"))],
) -> AuthMessageOut:
    """Update editable fields on one teacher submission and record changed fields."""

    config = MODULE_TABLES.get(owner_type)
    if config is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission module was not found.")
    allowed_fields = set(config["fields"])
    incoming = payload.model_dump(exclude_unset=True)
    updates = {key: value for key, value in incoming.items() if key in allowed_fields}
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No editable fields were provided.")

    existing = _load_owned_record(session, owner_type, owner_id, current_user.id, config)
    changed_fields = {
        key: value
        for key, value in updates.items()
        if _normalize_value(existing.get(key)) != _normalize_value(value)
    }
    if not changed_fields:
        return AuthMessageOut(message="No se detectaron cambios para guardar.")

    old_values = {key: existing.get(key) for key in changed_fields}
    assignments = ", ".join([f"{field} = :{field}" for field in changed_fields])
    params = {"owner_id": owner_id, "teacher_id": current_user.id, **changed_fields}
    session.execute(
        text(
            f"""
            UPDATE {config["table"]} record
            SET {assignments},
                updated_by_user_id = :teacher_id,
                updated_at = NOW()
            WHERE record.id = :owner_id
              AND record.active = TRUE
              AND record.deleted_at IS NULL
            """
        ),
        params,
    )
    session.execute(
        text(
            """
            INSERT INTO teacher_submission_audit (
                owner_type, owner_id, changed_by_user_id, changed_fields, old_values, new_values
            )
            VALUES (
                :owner_type, :owner_id, :teacher_id, CAST(:changed_fields AS JSONB),
                CAST(:old_values AS JSONB), CAST(:new_values AS JSONB)
            )
            """
        ),
        {
            "owner_type": owner_type,
            "owner_id": owner_id,
            "teacher_id": current_user.id,
            "changed_fields": __import__("json").dumps(list(changed_fields.keys())),
            "old_values": __import__("json").dumps(old_values),
            "new_values": __import__("json").dumps(changed_fields),
        },
    )
    session.commit()
    return AuthMessageOut(message="Entrega actualizada con trazabilidad de cambios.")


def _load_owned_record(session: Session, owner_type: str, owner_id: int, teacher_id: int, config: dict[str, Any]) -> dict[str, Any]:
    fields = sorted(config["fields"])
    row = session.execute(
        text(
            f"""
            SELECT record.id, {", ".join(f"record.{field}" for field in fields)}
            FROM {config["table"]} record
            {config["join"]}
            WHERE record.id = :owner_id
              AND {config["teacher_column"]} = :teacher_id
              AND record.active = TRUE
              AND record.deleted_at IS NULL
            """
        ),
        {"owner_id": owner_id, "teacher_id": teacher_id},
    ).mappings().first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="La entrega no existe o no pertenece al docente.")
    return dict(row)


def _load_review_statuses(session: Session, submissions: list[dict[str, Any]]) -> dict[tuple[str, int], dict[str, int | str]]:
    clauses = []
    params: dict[str, Any] = {}
    for index, submission in enumerate(submissions):
        clauses.append(f"(owner_type = :owner_type_{index} AND owner_id = :owner_id_{index})")
        params[f"owner_type_{index}"] = submission["owner_type"]
        params[f"owner_id_{index}"] = submission["owner_id"]
    rows = session.execute(
        text(
            f"""
            SELECT owner_type, owner_id, review_status, COUNT(*) AS total
            FROM evidence_file
            WHERE active = TRUE
              AND deleted_at IS NULL
              AND ({' OR '.join(clauses)})
            GROUP BY owner_type, owner_id, review_status
            """
        ),
        params,
    ).mappings().all()
    by_owner: dict[tuple[str, int], dict[str, int | str]] = {}
    for row in rows:
        key = (str(row["owner_type"]), int(row["owner_id"]))
        summary = by_owner.setdefault(key, _empty_review_summary())
        summary[str(row["review_status"])] = int(row["total"])
    for summary in by_owner.values():
        summary["overall_status"] = _overall_status(summary)
    return by_owner


def _load_latest_changes(session: Session, submissions: list[dict[str, Any]]) -> dict[tuple[str, int], dict[str, Any]]:
    clauses = []
    params: dict[str, Any] = {}
    for index, submission in enumerate(submissions):
        clauses.append(f"(audit.owner_type = :owner_type_{index} AND audit.owner_id = :owner_id_{index})")
        params[f"owner_type_{index}"] = submission["owner_type"]
        params[f"owner_id_{index}"] = submission["owner_id"]
    rows = session.execute(
        text(
            f"""
            SELECT DISTINCT ON (audit.owner_type, audit.owner_id)
                audit.owner_type, audit.owner_id, audit.changed_at, audit.changed_fields,
                audit.old_values, audit.new_values
            FROM teacher_submission_audit audit
            WHERE {' OR '.join(clauses)}
            ORDER BY audit.owner_type, audit.owner_id, audit.changed_at DESC
            """
        ),
        params,
    ).mappings().all()
    return {(str(row["owner_type"]), int(row["owner_id"])): dict(row) for row in rows}


def _empty_review_summary() -> dict[str, int | str]:
    return {
        "pending_review": 0,
        "changes_requested": 0,
        "rejected": 0,
        "approved": 0,
        "overall_status": "without_evidence",
    }


def _overall_status(summary: dict[str, int | str]) -> str:
    if int(summary.get("rejected") or 0):
        return "rejected"
    if int(summary.get("changes_requested") or 0):
        return "changes_requested"
    if int(summary.get("pending_review") or 0):
        return "pending_review"
    if int(summary.get("approved") or 0):
        return "approved"
    return "without_evidence"


def _normalize_value(value: Any) -> str:
    return "" if value is None else str(value).strip()
