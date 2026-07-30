"""HTTP routes for curricular evidence review."""

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db_session
from app.domain.auth.entities import AuthUser
from app.interfaces.api.dependencies import apply_academic_scope, require_roles
from app.interfaces.api.schemas import AuthMessageOut, EvidenceReviewDecisionIn


router = APIRouter(prefix="/evidence-review", tags=["Evidence Review"])


@router.get("/pending")
def list_pending_evidence(
    session: Annotated[Session, Depends(get_db_session)],
    current_user: Annotated[AuthUser, Depends(require_roles("Docente Currículo"))],
) -> list[dict[str, Any]]:
    """List teacher-submitted evidence waiting for curricular leader review."""

    scoped_filters = apply_academic_scope(current_user, {})
    rows = session.execute(
        text(
            """
            WITH reviewable AS (
                SELECT id, owner_type, owner_id, original_filename, storage_path, content_type,
                       file_size, review_status, review_note, created_at
                FROM evidence_file
                WHERE owner_type IN (
                    'environmental',
                    'pedagogical',
                    'classroom_project',
                    'internationalization',
                    'saber_pro',
                    'innovation_entrepreneurship'
                  )
                  AND review_status IN ('pending_review', 'changes_requested')
                  AND active = TRUE
                  AND deleted_at IS NULL
            )
            SELECT *
            FROM (
                SELECT
                    ef.id AS evidence_id,
                    ef.owner_type,
                    ef.original_filename,
                    ef.storage_path,
                    ef.content_type,
                    ef.file_size,
                    ef.review_status,
                    ef.review_note,
                    ef.created_at,
                    jsonb_build_object(
                        'estrategia', env.strategy,
                        'descripcion', env.description,
                        'resultados', env.obtained_results,
                        'recurso_soporte', env.support_resource,
                        'evidencia_texto', env.evidence,
                        'alto', env.high_result,
                        'medio', env.medium_result,
                        'bajo', env.low_result
                    ) AS record_payload,
                    env.year,
                    env.period,
                    env.description AS record_description,
                    g.id AS group_id,
                    g.name AS group_name,
                    teacher.id AS teacher_id,
                    teacher.name AS teacher_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    p.id AS program_id,
                    p.name AS program_name,
                    fl.id AS formation_level_id,
                    faculty.id AS faculty_id,
                    faculty.name AS faculty_name,
                    division.id AS division_id,
                    division.name AS division_name,
                    hq.id AS headquarter_id,
                    hq.name AS headquarter_name
                FROM reviewable ef
                JOIN environmental env ON ef.owner_type = 'environmental' AND env.id = ef.owner_id
                JOIN groups g ON g.id = env.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE env.active = TRUE AND env.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id, ef.owner_type, ef.original_filename, ef.storage_path, ef.content_type,
                    ef.file_size, ef.review_status, ef.review_note, ef.created_at,
                    jsonb_build_object(
                        'estrategias', COALESCE(strategy_group.strategy_names, ps.name),
                        'objetivo', ped.goal,
                        'descripcion', ped.description,
                        'poblacion', ped.population,
                        'resultados', ped.obtained_results,
                        'recurso_soporte', ped.support_resource,
                        'evidencia_texto', ped.evidence,
                        'alto', ped.high_result,
                        'medio', ped.medium_result,
                        'bajo', ped.low_result
                    ),
                    ped.year, ped.period, ped.description, g.id, g.name, teacher.id, teacher.name,
                    sub.id, sub.name, p.id, p.name, fl.id, faculty.id, faculty.name,
                    division.id, division.name, hq.id, hq.name
                FROM reviewable ef
                JOIN pedagogical ped ON ef.owner_type = 'pedagogical' AND ped.id = ef.owner_id
                JOIN pedagogical_strategy ps ON ps.id = ped.strategy_id
                LEFT JOIN LATERAL (
                    SELECT string_agg(strategy_item.name, ', ' ORDER BY strategy_item.id) AS strategy_names
                    FROM pedagogical_strategy_selection selected_strategy
                    JOIN pedagogical_strategy strategy_item ON strategy_item.id = selected_strategy.strategy_id
                    WHERE selected_strategy.pedagogical_id = ped.id
                      AND selected_strategy.active = TRUE
                      AND selected_strategy.deleted_at IS NULL
                ) strategy_group ON TRUE
                JOIN groups g ON g.id = ped.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE ped.active = TRUE AND ped.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id, ef.owner_type, ef.original_filename, ef.storage_path, ef.content_type,
                    ef.file_size, ef.review_status, ef.review_note, ef.created_at,
                    jsonb_build_object(
                        'proyecto', cp.project,
                        'implementacion', cp.implementation,
                        'evidencia_texto', cp.evidence,
                        'alto', cp.high_result,
                        'medio', cp.medium_result,
                        'bajo', cp.low_result
                    ),
                    cp.year, cp.period, cp.project, g.id, g.name, teacher.id, teacher.name,
                    sub.id, sub.name, p.id, p.name, fl.id, faculty.id, faculty.name,
                    division.id, division.name, hq.id, hq.name
                FROM reviewable ef
                JOIN classroom_project cp ON ef.owner_type = 'classroom_project' AND cp.id = ef.owner_id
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
                WHERE cp.active = TRUE AND cp.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id, ef.owner_type, ef.original_filename, ef.storage_path, ef.content_type,
                    ef.file_size, ef.review_status, ef.review_note, ef.created_at,
                    jsonb_build_object(
                        'categorias', COALESCE(category_group.category_names, ist.name),
                        'descripcion', intl.description,
                        'recurso_soporte', intl.support_resource,
                        'evidencia_texto', intl.evidence,
                        'alto', intl.high_result,
                        'medio', intl.medium_result,
                        'bajo', intl.low_result
                    ),
                    intl.year, intl.period, intl.description, g.id, g.name,
                    COALESCE(group_teacher.id, creator.id), COALESCE(group_teacher.name, creator.name),
                    sub.id, sub.name, p.id, p.name, fl.id, faculty.id, faculty.name,
                    division.id, division.name, hq.id, hq.name
                FROM reviewable ef
                JOIN internationalization intl ON ef.owner_type = 'internationalization' AND intl.id = ef.owner_id
                JOIN internationalization_strategy ist ON ist.id = intl.category_id
                LEFT JOIN LATERAL (
                    SELECT string_agg(category_item.name, ', ' ORDER BY category_item.id) AS category_names
                    FROM internationalization_category_selection selected_category
                    JOIN internationalization_strategy category_item ON category_item.id = selected_category.category_id
                    WHERE selected_category.internationalization_id = intl.id
                      AND selected_category.active = TRUE
                      AND selected_category.deleted_at IS NULL
                ) category_group ON TRUE
                LEFT JOIN groups g ON g.id = intl.group_id
                LEFT JOIN users group_teacher ON group_teacher.id = g.teacher_id
                JOIN users creator ON creator.id = intl.created_by_user_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(intl.program_id, sp.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE intl.active = TRUE AND intl.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id, ef.owner_type, ef.original_filename, ef.storage_path, ef.content_type,
                    ef.file_size, ef.review_status, ef.review_note, ef.created_at,
                    jsonb_build_object(
                        'implementado', spx.implemented,
                        'competencia', skill.name,
                        'descripcion', spx.description,
                        'recurso_soporte', spx.support_resource,
                        'evidencia_texto', spx.evidence,
                        'alto', spx.high_result,
                        'medio', spx.medium_result,
                        'bajo', spx.low_result
                    ),
                    spx.year, spx.period, spx.description, g.id, g.name,
                    COALESCE(group_teacher.id, creator.id), COALESCE(group_teacher.name, creator.name),
                    sub.id, sub.name, p.id, p.name, fl.id, faculty.id, faculty.name,
                    division.id, division.name, hq.id, hq.name
                FROM reviewable ef
                JOIN saber_pro spx ON ef.owner_type = 'saber_pro' AND spx.id = ef.owner_id
                LEFT JOIN saber_pro_skill skill ON skill.id = spx.skill_id
                LEFT JOIN groups g ON g.id = spx.group_id
                LEFT JOIN users group_teacher ON group_teacher.id = g.teacher_id
                JOIN users creator ON creator.id = spx.created_by_user_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(spx.program_id, plan.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE spx.active = TRUE AND spx.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id, ef.owner_type, ef.original_filename, ef.storage_path, ef.content_type,
                    ef.file_size, ef.review_status, ef.review_note, ef.created_at,
                    jsonb_build_object(
                        'implementado', inv.implemented,
                        'estrategia', inv.strategy,
                        'descripcion', inv.description,
                        'evidencia_texto', inv.evidence,
                        'alto', inv.high_result,
                        'medio', inv.medium_result,
                        'bajo', inv.low_result
                    ),
                    inv.year, inv.period, inv.description, g.id, g.name,
                    COALESCE(group_teacher.id, creator.id), COALESCE(group_teacher.name, creator.name),
                    sub.id, sub.name, p.id, p.name, fl.id, faculty.id, faculty.name,
                    division.id, division.name, hq.id, hq.name
                FROM reviewable ef
                JOIN innovation_entrepreneurship inv
                  ON ef.owner_type = 'innovation_entrepreneurship'
                 AND inv.id = ef.owner_id
                LEFT JOIN groups g ON g.id = inv.group_id
                LEFT JOIN users group_teacher ON group_teacher.id = g.teacher_id
                JOIN users creator ON creator.id = inv.created_by_user_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(inv.program_id, plan.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE inv.active = TRUE AND inv.deleted_at IS NULL
            ) pending_evidence
            ORDER BY created_at ASC
            """
        )
    ).mappings().all()
    return [dict(row) for row in rows if _context_matches_scope(dict(row), scoped_filters)]


@router.get("/evidence/{evidence_id}/download")
def download_evidence(
    evidence_id: int,
    session: Annotated[Session, Depends(get_db_session)],
    current_user: Annotated[AuthUser, Depends(require_roles("Docente Currículo"))],
) -> FileResponse:
    """Download one reviewable evidence file inside the curricular leader scope."""

    context = _get_evidence_context(session, evidence_id)
    if context is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file was not found.")
    _assert_evidence_in_scope(context, apply_academic_scope(current_user, {}))
    row = session.execute(
        text(
            """
            SELECT original_filename, storage_path, content_type
            FROM evidence_file
            WHERE id = :evidence_id
              AND active = TRUE
              AND deleted_at IS NULL
            """
        ),
        {"evidence_id": evidence_id},
    ).mappings().first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file was not found.")
    path = Path(str(row["storage_path"]))
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file is missing from storage.")
    return FileResponse(
        path,
        media_type=row["content_type"] or "application/octet-stream",
        filename=row["original_filename"],
    )


@router.patch("/evidence/{evidence_id}", response_model=AuthMessageOut)
def review_evidence(
    evidence_id: int,
    payload: EvidenceReviewDecisionIn,
    session: Annotated[Session, Depends(get_db_session)],
    current_user: Annotated[AuthUser, Depends(require_roles("Docente Currículo"))],
) -> AuthMessageOut:
    """Approve, reject, or request changes for evidence in the curricular modules."""

    note = (payload.review_note or "").strip()
    if payload.review_status in {"changes_requested", "rejected"} and len(note) < 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La observación es obligatoria para solicitar cambios o rechazar una evidencia.",
        )

    context = _get_evidence_context(session, evidence_id)
    if context is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence file was not found.")
    _assert_evidence_in_scope(context, apply_academic_scope(current_user, {}))

    session.execute(
        text(
            """
            UPDATE evidence_file
            SET review_status = :review_status,
                review_note = :review_note,
                reviewed_at = NOW(),
                reviewed_by_user_id = :reviewed_by_user_id,
                updated_by_user_id = :reviewed_by_user_id,
                updated_at = NOW()
            WHERE id = :evidence_id
              AND active = TRUE
              AND deleted_at IS NULL
            """
        ),
        {
            "evidence_id": evidence_id,
            "review_status": payload.review_status,
            "review_note": note or None,
            "reviewed_by_user_id": current_user.id,
        },
    )
    session.commit()
    return AuthMessageOut(message="Estado de revisión de evidencia actualizado.")


def _get_evidence_context(session: Session, evidence_id: int) -> dict[str, Any] | None:
    """Return academic scope values for one reviewable evidence file."""

    row = session.execute(
        text(
            """
            WITH evidence AS (
                SELECT id, owner_type, owner_id
                FROM evidence_file
                WHERE id = :evidence_id
                  AND owner_type IN (
                    'environmental',
                    'pedagogical',
                    'classroom_project',
                    'internationalization',
                    'saber_pro',
                    'innovation_entrepreneurship'
                  )
                  AND active = TRUE
                  AND deleted_at IS NULL
            )
            SELECT *
            FROM (
                SELECT
                    ef.id AS evidence_id,
                    ef.owner_type,
                    env.year,
                    env.period,
                    g.id AS group_id,
                    g.teacher_id,
                    sub.id AS subject_id,
                    sub.semester,
                    p.id AS program_id,
                    fl.id AS formation_level_id,
                    faculty.id AS faculty_id,
                    division.id AS division_id,
                    hq.id AS headquarter_id
                FROM evidence ef
                JOIN environmental env ON ef.owner_type = 'environmental' AND env.id = ef.owner_id
                JOIN groups g ON g.id = env.group_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE env.active = TRUE AND env.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id,
                    ef.owner_type,
                    ped.year,
                    ped.period,
                    g.id,
                    g.teacher_id,
                    sub.id,
                    sub.semester,
                    p.id,
                    fl.id,
                    faculty.id,
                    division.id,
                    hq.id
                FROM evidence ef
                JOIN pedagogical ped ON ef.owner_type = 'pedagogical' AND ped.id = ef.owner_id
                JOIN groups g ON g.id = ped.group_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE ped.active = TRUE AND ped.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id,
                    ef.owner_type,
                    cp.year,
                    cp.period,
                    g.id,
                    g.teacher_id,
                    sub.id,
                    sub.semester,
                    p.id,
                    fl.id,
                    faculty.id,
                    division.id,
                    hq.id
                FROM evidence ef
                JOIN classroom_project cp ON ef.owner_type = 'classroom_project' AND cp.id = ef.owner_id
                JOIN groups g ON g.id = cp.group_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE cp.active = TRUE AND cp.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id,
                    ef.owner_type,
                    intl.year,
                    intl.period,
                    g.id,
                    COALESCE(g.teacher_id, intl.created_by_user_id),
                    sub.id,
                    sub.semester,
                    p.id,
                    fl.id,
                    faculty.id,
                    division.id,
                    hq.id
                FROM evidence ef
                JOIN internationalization intl ON ef.owner_type = 'internationalization' AND intl.id = ef.owner_id
                LEFT JOIN groups g ON g.id = intl.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(intl.program_id, sp.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE intl.active = TRUE AND intl.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id,
                    ef.owner_type,
                    spx.year,
                    spx.period,
                    g.id,
                    COALESCE(g.teacher_id, spx.created_by_user_id),
                    sub.id,
                    sub.semester,
                    p.id,
                    fl.id,
                    faculty.id,
                    division.id,
                    hq.id
                FROM evidence ef
                JOIN saber_pro spx ON ef.owner_type = 'saber_pro' AND spx.id = ef.owner_id
                LEFT JOIN groups g ON g.id = spx.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(spx.program_id, plan.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE spx.active = TRUE AND spx.deleted_at IS NULL

                UNION ALL

                SELECT
                    ef.id,
                    ef.owner_type,
                    inv.year,
                    inv.period,
                    g.id,
                    COALESCE(g.teacher_id, inv.created_by_user_id),
                    sub.id,
                    sub.semester,
                    p.id,
                    fl.id,
                    faculty.id,
                    division.id,
                    hq.id
                FROM evidence ef
                JOIN innovation_entrepreneurship inv
                  ON ef.owner_type = 'innovation_entrepreneurship'
                 AND inv.id = ef.owner_id
                LEFT JOIN groups g ON g.id = inv.group_id
                LEFT JOIN subject sub ON sub.id = g.subject_id
                LEFT JOIN areas ar ON ar.id = sub.area_id
                LEFT JOIN study_plan plan ON plan.id = ar.study_plan_id
                JOIN programs p ON p.id = COALESCE(inv.program_id, plan.program_id)
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE inv.active = TRUE AND inv.deleted_at IS NULL
            ) scoped_evidence
            LIMIT 1
            """
        ),
        {"evidence_id": evidence_id},
    ).mappings().first()
    return dict(row) if row is not None else None


def _assert_evidence_in_scope(context: dict[str, Any], scoped_filters: dict[str, Any]) -> None:
    """Reject evidence review when it is outside the leader's academic scope."""

    for key, expected_value in scoped_filters.items():
        actual_value = context.get(key)
        if actual_value is None or int(actual_value) != int(expected_value):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="La evidencia está fuera del alcance académico del líder curricular.",
            )


def _context_matches_scope(context: dict[str, Any], scoped_filters: dict[str, Any]) -> bool:
    """Return whether one evidence row belongs to the active curricular leader scope."""

    for key, expected_value in scoped_filters.items():
        actual_value = context.get(key)
        if actual_value is None or int(actual_value) != int(expected_value):
            return False
    return True
