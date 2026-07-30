"""Shared SQL helpers for scope-aware dashboard filter options."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


ACADEMIC_HIERARCHY_FROM_SQL = """
FROM groups g
JOIN subject sub ON sub.id = g.subject_id
JOIN areas area ON area.id = sub.area_id
JOIN study_plan sp ON sp.id = area.study_plan_id
JOIN programs p ON p.id = sp.program_id
JOIN formation_level fl ON fl.id = p.formation_level_id
JOIN department faculty ON faculty.id = p.faculty_id
LEFT JOIN department division ON division.id = faculty.department_parent
JOIN headquarter hq ON hq.id = faculty.headquarter_id
JOIN modality sm ON sm.id = sub.subject_modality
JOIN users teacher ON teacher.id = g.teacher_id
WHERE g.active = TRUE
  AND g.deleted_at IS NULL
  AND sub.active = TRUE
  AND sub.deleted_at IS NULL
  AND area.active = TRUE
  AND area.deleted_at IS NULL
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
"""


def get_academic_filter_options(
    session: Session,
    filters: dict[str, Any] | None = None,
    extra_queries: dict[str, str] | None = None,
    include_subject_modalities: bool = False,
) -> dict[str, list[dict[str, Any]]]:
    """Return hierarchy filter options constrained by an institutional scope.

    Args:
        session: Active SQLAlchemy session.
        filters: Scope or user-selected filters to apply to option queries.
        extra_queries: Global catalog queries that should not be hierarchy-scoped.
        include_subject_modalities: Whether to include subject modality options.

    Returns:
        dict[str, list[dict[str, Any]]]: Filter option groups ready for API responses.
    """

    where_sql, params = _build_academic_scope_sql(filters or {})
    hierarchy_queries = {
        "headquarters": f"SELECT DISTINCT hq.id, hq.name {ACADEMIC_HIERARCHY_FROM_SQL} {where_sql} ORDER BY hq.name",
        "divisions": f"""
            SELECT DISTINCT division.id, division.name
            {ACADEMIC_HIERARCHY_FROM_SQL}
            {where_sql}
              AND division.id IS NOT NULL
            ORDER BY division.name
        """,
        "faculties": f"SELECT DISTINCT faculty.id, faculty.name {ACADEMIC_HIERARCHY_FROM_SQL} {where_sql} ORDER BY faculty.name",
        "formation_levels": f"SELECT DISTINCT fl.id, fl.name {ACADEMIC_HIERARCHY_FROM_SQL} {where_sql} ORDER BY fl.name",
        "programs": f"SELECT DISTINCT p.id, p.name {ACADEMIC_HIERARCHY_FROM_SQL} {where_sql} ORDER BY p.name",
        "study_plans": f"""
            SELECT DISTINCT sp.id, sp.name, sp.program_id, p.name AS program_name, sp.entry_profile
            {ACADEMIC_HIERARCHY_FROM_SQL}
            {where_sql}
            ORDER BY p.name, sp.name
        """,
        "subjects": f"""
            SELECT DISTINCT sub.id, sub.name, sub.semester
            {ACADEMIC_HIERARCHY_FROM_SQL}
            {where_sql}
            ORDER BY sub.semester, sub.name
        """,
        "groups": f"""
            SELECT DISTINCT
                g.id,
                g.name,
                g.year,
                g.period,
                sub.id AS subject_id,
                sub.name AS subject_name,
                p.id AS program_id,
                p.name AS program_name,
                teacher.id AS teacher_id,
                teacher.name AS teacher_name
            {ACADEMIC_HIERARCHY_FROM_SQL}
            {where_sql}
            ORDER BY g.year DESC, g.period DESC, sub.name, g.name
        """,
        "teachers": f"""
            SELECT DISTINCT teacher.id, teacher.name
            {ACADEMIC_HIERARCHY_FROM_SQL}
            {where_sql}
            ORDER BY teacher.name
        """,
    }
    if include_subject_modalities:
        hierarchy_queries["subject_modalities"] = (
            f"SELECT DISTINCT sm.id, sm.name {ACADEMIC_HIERARCHY_FROM_SQL} {where_sql} ORDER BY sm.name"
        )

    options = {
        key: [dict(row) for row in session.execute(text(sql), params).mappings().all()]
        for key, sql in hierarchy_queries.items()
    }
    for key, sql in (extra_queries or {}).items():
        options[key] = [dict(row) for row in session.execute(text(sql)).mappings().all()]
    return options


def get_sea_filter_options(
    session: Session,
    filters: dict[str, Any] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Return SEA filter options constrained by institutional report scope."""

    academic_options = get_academic_filter_options(session, filters)
    where_sql, params = _build_sea_scope_sql(filters or {})
    base_join_sql = """
        FROM sea_reports sr
        JOIN programs p ON p.id = sr.program_id
        JOIN formation_level fl ON fl.id = p.formation_level_id
        JOIN department faculty ON faculty.id = p.faculty_id
        LEFT JOIN department division ON division.id = faculty.department_parent
        JOIN headquarter hq ON hq.id = faculty.headquarter_id
    """
    base_where_sql = """
        WHERE sr.active = TRUE
          AND sr.deleted_at IS NULL
          AND p.active = TRUE
          AND p.deleted_at IS NULL
          AND faculty.active = TRUE
          AND faculty.deleted_at IS NULL
          AND hq.active = TRUE
          AND hq.deleted_at IS NULL
    """
    queries = {
        "responsibles": f"""
            SELECT DISTINCT u.id, u.name
            {base_join_sql}
            JOIN users u ON u.id = sr.responsible_user_id
            {base_where_sql}
            {where_sql}
              AND u.active = TRUE
              AND u.deleted_at IS NULL
            ORDER BY u.name
        """,
    }
    sea_options = {
        key: [dict(row) for row in session.execute(text(sql), params).mappings().all()]
        for key, sql in queries.items()
    }
    return {
        "headquarters": academic_options.get("headquarters", []),
        "divisions": academic_options.get("divisions", []),
        "faculties": academic_options.get("faculties", []),
        "formation_levels": academic_options.get("formation_levels", []),
        "programs": academic_options.get("programs", []),
        "study_plans": academic_options.get("study_plans", []),
        "groups": academic_options.get("groups", []),
        "responsibles": sea_options.get("responsibles", []),
    }


def _build_academic_scope_sql(filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Build SQL clauses for hierarchy filters shared by academic modules."""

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
        "subject_modality_id": "sm.id",
        "group_id": "g.id",
        "teacher_id": "teacher.id",
    }
    return _build_scope_sql(filters, mapping)


def _build_sea_scope_sql(filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Build SQL clauses for SEA report filters."""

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
    return _build_scope_sql(filters, mapping)


def _build_scope_sql(filters: dict[str, Any], mapping: dict[str, str]) -> tuple[str, dict[str, Any]]:
    """Build a safe SQL fragment from known filter keys and columns."""

    clauses: list[str] = []
    params: dict[str, Any] = {}
    for key, column in mapping.items():
        value = filters.get(key)
        if value is not None:
            clauses.append(f"AND {column} = :{key}")
            params[key] = value
    return "\n".join(clauses), params
