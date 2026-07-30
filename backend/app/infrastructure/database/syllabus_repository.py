"""PostgreSQL repository for the syllabus follow-up module."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.domain.syllabus.entities import QuestionBank, SurveyPublication
from app.infrastructure.database.filter_option_queries import get_academic_filter_options


class PostgresSyllabusRepository:
    """PostgreSQL implementation of syllabus persistence.

    Args:
        session: SQLAlchemy session used to execute SQL statements.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_question_bank(self, bank: QuestionBank) -> int:
        """Persist a reusable question bank and all nested definitions.

        Args:
            bank: Question bank domain object.

        Returns:
            int: Created bank identifier.
        """

        self._assert_can_create_question_bank(bank)

        bank_id = self.session.execute(
            text(
                """
                INSERT INTO survey_question_bank (
                    name,
                    description,
                    bank_scope,
                    program_id,
                    creator_id
                )
                VALUES (
                    :name,
                    :description,
                    :bank_scope,
                    :program_id,
                    :creator_id
                )
                RETURNING id
                """
            ),
            {
                "name": bank.name,
                "description": bank.description,
                "bank_scope": bank.bank_scope,
                "program_id": bank.program_id,
                "creator_id": bank.creator_id,
            },
        ).scalar_one()

        for category in bank.categories:
            category_id = self.session.execute(
                text(
                    """
                    INSERT INTO survey_bank_category (question_bank_id, name, display_order)
                    VALUES (:question_bank_id, :name, :display_order)
                    RETURNING id
                    """
                ),
                {
                    "question_bank_id": bank_id,
                    "name": category.name,
                    "display_order": category.display_order,
                },
            ).scalar_one()

            for question in category.questions:
                question_id = self.session.execute(
                    text(
                        """
                        INSERT INTO survey_bank_question (
                            bank_category_id,
                            description,
                            question_type,
                            single_answer,
                            display_order
                        )
                        VALUES (
                            :bank_category_id,
                            :description,
                            :question_type,
                            :single_answer,
                            :display_order
                        )
                        RETURNING id
                        """
                    ),
                    {
                        "bank_category_id": category_id,
                        "description": question.description,
                        "question_type": question.question_type,
                        "single_answer": question.single_answer,
                        "display_order": question.display_order,
                    },
                ).scalar_one()

                for option in question.options:
                    self.session.execute(
                        text(
                            """
                            INSERT INTO survey_bank_question_option (
                                bank_question_id,
                                label,
                                value,
                                display_order
                            )
                            VALUES (:bank_question_id, :label, :value, :display_order)
                            """
                        ),
                        {
                            "bank_question_id": question_id,
                            "label": option.label,
                            "value": option.value,
                            "display_order": option.display_order,
                        },
                    )

        self.session.commit()
        return int(bank_id)

    def publish_survey_from_bank(self, publication: SurveyPublication) -> int:
        """Publish a survey by copying reusable bank questions.

        Args:
            publication: Survey publication metadata.

        Returns:
            int: Created survey identifier.
        """

        bank = self.session.execute(
            text(
                """
                SELECT id, bank_scope, program_id
                FROM survey_question_bank
                WHERE id = :id AND active = TRUE AND deleted_at IS NULL
                """
            ),
            {"id": publication.question_bank_id},
        ).mappings().first()
        if bank is None:
            raise ValueError("Question bank was not found or is inactive.")
        if bank["bank_scope"] == "program" and bank["program_id"] != publication.program_id:
            raise ValueError("Program question banks can only be used by their owner program.")

        survey_id = self.session.execute(
            text(
                """
                INSERT INTO survey (
                    title,
                    welcome,
                    year,
                    period,
                    start_date,
                    end_date,
                    program_id,
                    creator_id,
                    question_bank_id,
                    survey_module,
                    status,
                    published_at
                )
                VALUES (
                    :title,
                    :welcome,
                    :year,
                    :period,
                    :start_date,
                    :end_date,
                    :program_id,
                    :creator_id,
                    :question_bank_id,
                    :survey_module,
                    'published',
                    NOW()
                )
                RETURNING id
                """
            ),
            {
                "title": publication.title,
                "welcome": publication.welcome,
                "year": publication.year,
                "period": publication.period,
                "start_date": publication.start_date,
                "end_date": publication.end_date,
                "program_id": publication.program_id,
                "creator_id": publication.creator_id,
                "question_bank_id": publication.question_bank_id,
                "survey_module": publication.survey_module,
            },
        ).scalar_one()

        categories = self.session.execute(
            text(
                """
                SELECT id, name, display_order
                FROM survey_bank_category
                WHERE question_bank_id = :bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY display_order, id
                """
            ),
            {"bank_id": publication.question_bank_id},
        ).mappings().all()

        for category in categories:
            aspect_id = self.session.execute(
                text(
                    """
                    INSERT INTO survey_aspect (name, survey_id)
                    VALUES (:name, :survey_id)
                    RETURNING id
                    """
                ),
                {"name": category["name"], "survey_id": survey_id},
            ).scalar_one()

            questions = self.session.execute(
                text(
                    """
                    SELECT id, description, question_type, single_answer, display_order
                    FROM survey_bank_question
                    WHERE bank_category_id = :category_id
                      AND active = TRUE
                      AND deleted_at IS NULL
                    ORDER BY display_order, id
                    """
                ),
                {"category_id": category["id"]},
            ).mappings().all()

            for question in questions:
                options = self.session.execute(
                    text(
                        """
                        SELECT id, label, value, display_order
                        FROM survey_bank_question_option
                        WHERE bank_question_id = :question_id
                          AND active = TRUE
                          AND deleted_at IS NULL
                        ORDER BY display_order, id
                        """
                    ),
                    {"question_id": question["id"]},
                ).mappings().all()
                answer_text = "/".join(option["value"] for option in options)

                published_question_id = self.session.execute(
                    text(
                        """
                        INSERT INTO questions (
                            description,
                            answers,
                            question_type,
                            single_answer,
                            survey_aspect_id,
                            question_bank_question_id,
                            display_order
                        )
                        VALUES (
                            :description,
                            :answers,
                            :question_type,
                            :single_answer,
                            :survey_aspect_id,
                            :question_bank_question_id,
                            :display_order
                        )
                        RETURNING id
                        """
                    ),
                    {
                        "description": question["description"],
                        "answers": answer_text,
                        "question_type": question["question_type"],
                        "single_answer": question["single_answer"],
                        "survey_aspect_id": aspect_id,
                        "question_bank_question_id": question["id"],
                        "display_order": question["display_order"],
                    },
                ).scalar_one()

                for option in options:
                    self.session.execute(
                        text(
                            """
                            INSERT INTO survey_question_option (
                                question_id,
                                bank_option_id,
                                label,
                                value,
                                display_order
                            )
                            VALUES (
                                :question_id,
                                :bank_option_id,
                                :label,
                                :value,
                                :display_order
                            )
                            """
                        ),
                        {
                            "question_id": published_question_id,
                            "bank_option_id": option["id"],
                            "label": option["label"],
                            "value": option["value"],
                            "display_order": option["display_order"],
                        },
                    )

        self.session.commit()
        return int(survey_id)

    def list_question_banks(
        self,
        program_id: int | None = None,
        include_global: bool = True,
    ) -> list[dict[str, Any]]:
        """Return global and program-level question banks.

        Args:
            program_id: Program whose available banks should be returned.
            include_global: Whether global banks should be included.

        Returns:
            list[dict[str, Any]]: Question bank summaries.
        """

        clauses = ["qb.active = TRUE", "qb.deleted_at IS NULL"]
        params: dict[str, Any] = {}
        scope_clauses: list[str] = []
        if include_global:
            scope_clauses.append("qb.bank_scope = 'global'")
        if program_id is not None:
            scope_clauses.append("(qb.bank_scope = 'program' AND qb.program_id = :program_id)")
            params["program_id"] = program_id
        if scope_clauses:
            clauses.append("(" + " OR ".join(scope_clauses) + ")")

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    qb.id,
                    qb.name,
                    qb.description,
                    qb.bank_scope,
                    qb.program_id,
                    p.name AS program_name,
                    qb.creator_id,
                    u.name AS creator_name,
                    qb.created_at,
                    EXISTS (
                        SELECT 1
                        FROM survey_program_question_bank spqb
                        WHERE spqb.question_bank_id = qb.id
                          AND spqb.active = TRUE
                          AND spqb.deleted_at IS NULL
                          AND (
                            CAST(:program_id_for_selected AS BIGINT) IS NULL
                            OR spqb.program_id = :program_id_for_selected
                          )
                    ) AS selected
                FROM survey_question_bank qb
                LEFT JOIN programs p ON p.id = qb.program_id
                JOIN users u ON u.id = qb.creator_id
                WHERE {" AND ".join(clauses)}
                ORDER BY qb.bank_scope, qb.name
                """
            ),
            {**params, "program_id_for_selected": program_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def update_question_bank(self, bank_id: int, data: dict[str, Any], actor_id: int) -> int:
        """Update safe metadata for a question bank.

        Args:
            bank_id: Question bank identifier.
            data: Editable bank metadata.
            actor_id: User performing the update.

        Returns:
            int: Updated bank identifier.
        """

        bank = self._get_active_question_bank_for_management(bank_id)
        self._assert_can_manage_existing_question_bank(bank, actor_id)
        updated_id = self.session.execute(
            text(
                """
                UPDATE survey_question_bank
                SET name = :name,
                    description = :description,
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE id = :bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                RETURNING id
                """
            ),
            {
                "bank_id": bank_id,
                "name": data["name"],
                "description": data.get("description"),
                "actor_id": actor_id,
            },
        ).scalar_one()
        self.session.commit()
        return int(updated_id)

    def delete_question_bank(self, bank_id: int, actor_id: int) -> int:
        """Soft-delete a question bank and inactive its active program selections.

        Args:
            bank_id: Question bank identifier.
            actor_id: User performing the deletion.

        Returns:
            int: Deleted bank identifier.
        """

        bank = self._get_active_question_bank_for_management(bank_id)
        self._assert_can_manage_existing_question_bank(bank, actor_id)
        deleted_id = self.session.execute(
            text(
                """
                UPDATE survey_question_bank
                SET active = FALSE,
                    deleted_at = NOW(),
                    deleted_by_user_id = :actor_id,
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE id = :bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                RETURNING id
                """
            ),
            {"bank_id": bank_id, "actor_id": actor_id},
        ).scalar_one()
        self.session.execute(
            text(
                """
                UPDATE survey_program_question_bank
                SET active = FALSE,
                    deleted_at = NOW(),
                    deleted_by_user_id = :actor_id,
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE question_bank_id = :bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"bank_id": bank_id, "actor_id": actor_id},
        )
        self.session.commit()
        return int(deleted_id)

    def select_program_question_bank(
        self,
        program_id: int,
        question_bank_id: int,
        selected_by_user_id: int,
    ) -> int:
        """Select one active question bank for a program.

        Args:
            program_id: Program identifier.
            question_bank_id: Bank selected by the program.
            selected_by_user_id: User performing the selection.

        Returns:
            int: Selection identifier.
        """

        self._assert_can_select_program_bank(selected_by_user_id, program_id)
        bank = self.session.execute(
            text(
                """
                SELECT id, bank_scope, program_id
                FROM survey_question_bank
                WHERE id = :question_bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"question_bank_id": question_bank_id},
        ).mappings().first()
        if bank is None:
            raise ValueError("Question bank was not found or is inactive.")
        if bank["bank_scope"] != "global":
            raise ValueError("Syllabus programs can only use global question banks.")

        self.session.execute(
            text(
                """
                UPDATE survey_program_question_bank
                SET active = FALSE, deleted_at = NOW(), deleted_by_user_id = :selected_by_user_id
                WHERE program_id = :program_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"program_id": program_id, "selected_by_user_id": selected_by_user_id},
        )
        selection_id = self.session.execute(
            text(
                """
                INSERT INTO survey_program_question_bank (
                    program_id,
                    question_bank_id,
                    selected_by_user_id
                )
                VALUES (
                    :program_id,
                    :question_bank_id,
                    :selected_by_user_id
                )
                RETURNING id
                """
            ),
            {
                "program_id": program_id,
                "question_bank_id": question_bank_id,
                "selected_by_user_id": selected_by_user_id,
            },
        ).scalar_one()
        self.session.commit()
        return int(selection_id)

    def list_surveys(self, program_id: int | None = None, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """Return survey summaries.

        Args:
            program_id: Optional program filter.

        Returns:
            list[dict[str, Any]]: Survey summary rows.
        """

        where_clause = "WHERE s.deleted_at IS NULL AND s.survey_module = :survey_module"
        params: dict[str, Any] = {"survey_module": survey_module}
        if program_id is not None:
            where_clause += " AND s.program_id = :program_id"
            params["program_id"] = program_id

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    s.id,
                    s.program_id,
                    s.title,
                    s.welcome,
                    s.year,
                    s.period,
                    s.start_date,
                    s.end_date,
                    s.status,
                    s.active,
                    s.survey_module,
                    p.name AS program_name
                FROM survey s
                JOIN programs p ON p.id = s.program_id
                {where_clause}
                ORDER BY s.year DESC, s.period DESC, s.id DESC
                """
            ),
            params,
        ).mappings().all()
        return [dict(row) for row in rows]

    def update_survey(self, survey_id: int, data: dict[str, Any], actor_id: int, survey_module: str = "syllabus") -> int:
        """Update survey metadata while keeping copied questions intact.

        Args:
            survey_id: Survey identifier.
            data: Editable survey fields.
            actor_id: User performing the update.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Updated survey identifier.
        """

        allowed_fields = {"title", "welcome", "year", "period", "start_date", "end_date"}
        updates = {key: data[key] for key in allowed_fields if key in data}
        if not updates:
            raise ValueError("No editable survey fields were provided.")
        set_clause = ", ".join(f"{field} = :{field}" for field in sorted(updates))
        row = self.session.execute(
            text(
                f"""
                UPDATE survey
                SET {set_clause},
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE id = :survey_id
                  AND survey_module = :survey_module
                  AND deleted_at IS NULL
                RETURNING id
                """
            ),
            {
                **updates,
                "actor_id": actor_id,
                "survey_id": survey_id,
                "survey_module": survey_module,
            },
        ).mappings().first()
        if row is None:
            raise ValueError("Survey was not found.")
        self.session.commit()
        return int(row["id"])

    def unpublish_survey(self, survey_id: int, actor_id: int, survey_module: str = "syllabus") -> int:
        """Close a survey and hide it from the student-facing list.

        Args:
            survey_id: Survey identifier.
            actor_id: User performing the update.
            survey_module: Functional module that owns the survey.

        Returns:
            int: Closed survey identifier.
        """

        row = self.session.execute(
            text(
                """
                UPDATE survey
                SET status = 'closed',
                    active = FALSE,
                    updated_by_user_id = :actor_id,
                    updated_at = NOW()
                WHERE id = :survey_id
                  AND survey_module = :survey_module
                  AND deleted_at IS NULL
                RETURNING id
                """
            ),
            {"actor_id": actor_id, "survey_id": survey_id, "survey_module": survey_module},
        ).mappings().first()
        if row is None:
            raise ValueError("Survey was not found.")
        self.session.commit()
        return int(row["id"])

    def list_student_surveys(self, student_email: str, survey_module: str = "syllabus") -> list[dict[str, Any]]:
        """Return published surveys available to a student's enrolled programs.

        Args:
            student_email: Student email used to locate enrollments.

        Returns:
            list[dict[str, Any]]: Survey summary rows.
        """

        student = self._get_active_user_by_email(student_email)
        rows = self.session.execute(
            text(
                """
                SELECT DISTINCT
                    s.id,
                    s.program_id,
                    s.title,
                    s.welcome,
                    s.year,
                    s.period,
                    s.start_date,
                    s.end_date,
                    s.status,
                    s.active,
                    s.survey_module,
                    p.name AS program_name
                FROM survey s
                JOIN programs p ON p.id = s.program_id
                WHERE s.status = 'published'
                  AND s.active = TRUE
                  AND s.survey_module = :survey_module
                  AND s.deleted_at IS NULL
                  AND EXISTS (
                    SELECT 1
                    FROM enroll e
                    JOIN groups g ON g.id = e.group_id
                    JOIN subject sub ON sub.id = g.subject_id
                    JOIN areas area ON area.id = sub.area_id
                    JOIN study_plan sp ON sp.id = area.study_plan_id
                    WHERE e.student_id = :student_id
                      AND sp.program_id = s.program_id
                      AND e.active = TRUE
                      AND e.deleted_at IS NULL
                      AND g.active = TRUE
                      AND g.deleted_at IS NULL
                  )
                ORDER BY s.year DESC, s.period DESC, s.id DESC
                """
            ),
            {"student_id": student["id"], "survey_module": survey_module},
        ).mappings().all()
        return [dict(row) for row in rows]

    def get_student_survey(self, survey_id: int, student_email: str, survey_module: str = "syllabus") -> dict[str, Any]:
        """Return a published survey and student eligible groups.

        Args:
            survey_id: Survey identifier.
            student_email: Student email.

        Returns:
            dict[str, Any]: Survey payload.
        """

        survey = self.session.execute(
            text(
                """
                SELECT id, title, welcome, year, period, start_date, end_date, program_id, survey_module
                FROM survey
                WHERE id = :survey_id
                  AND status = 'published'
                  AND active = TRUE
                  AND survey_module = :survey_module
                  AND deleted_at IS NULL
                """
            ),
            {"survey_id": survey_id, "survey_module": survey_module},
        ).mappings().first()
        if survey is None:
            raise ValueError("Published survey was not found.")

        student = self._get_active_user_by_email(student_email)
        groups = self.session.execute(
            text(
                """
                SELECT
                    g.id,
                    g.name,
                    sub.name AS subject_name,
                    sub.semester,
                    teacher.name AS teacher_name,
                    COALESCE(answer_summary.answered_count, 0) AS answered_count,
                    answer_summary.last_answered_at,
                    (COALESCE(answer_summary.answered_count, 0) > 0) AS answered,
                    COALESCE(attempt_summary.attempt_count, 0) AS attempt_count,
                    request_summary.request_id,
                    request_summary.request_status,
                    request_summary.request_reason,
                    request_summary.decision_note
                FROM enroll e
                JOIN groups g ON g.id = e.group_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas a ON a.id = sub.area_id
                JOIN study_plan sp ON sp.id = a.study_plan_id
                JOIN users teacher ON teacher.id = g.teacher_id
                LEFT JOIN (
                    SELECT
                        sa.group_id,
                        COUNT(DISTINCT sa.question_id) AS answered_count,
                        MAX(sa.created_at) AS last_answered_at
                    FROM survey_answer sa
                    JOIN questions q ON q.id = sa.question_id
                    JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                    WHERE sa.student_id = :student_id
                      AND asp.survey_id = :survey_id
                      AND sa.active = TRUE
                      AND sa.deleted_at IS NULL
                    GROUP BY sa.group_id
                ) answer_summary ON answer_summary.group_id = g.id
                LEFT JOIN LATERAL (
                    SELECT COUNT(*) AS attempt_count
                    FROM survey_attempt attempt
                    WHERE attempt.survey_id=:survey_id AND attempt.group_id=g.id
                      AND attempt.student_id=:student_id
                ) attempt_summary ON TRUE
                LEFT JOIN LATERAL (
                    SELECT request.id AS request_id, request.status AS request_status,
                           request.reason AS request_reason, request.decision_note
                    FROM survey_reopen_request request
                    JOIN survey_attempt attempt ON attempt.id=request.attempt_id
                    WHERE attempt.survey_id=:survey_id AND attempt.group_id=g.id
                      AND attempt.student_id=:student_id AND request.active=TRUE
                      AND request.deleted_at IS NULL
                    ORDER BY request.created_at DESC LIMIT 1
                ) request_summary ON TRUE
                WHERE e.student_id = :student_id
                  AND sp.program_id = :program_id
                  AND e.active = TRUE
                  AND g.active = TRUE
                  AND e.deleted_at IS NULL
                  AND g.deleted_at IS NULL
                ORDER BY sub.semester, sub.name, g.name
                """
            ),
            {
                "student_id": student["id"],
                "program_id": survey["program_id"],
                "survey_id": survey_id,
            },
        ).mappings().all()
        if not groups:
            raise ValueError("The student is not enrolled in groups for this survey program.")

        categories = self._get_survey_categories(survey_id)
        return {
            "survey": dict(survey),
            "student": {
                "id": student["id"],
                "email": student["email"],
                "name": student["name"],
            },
            "groups": [dict(row) for row in groups],
            "categories": categories,
        }

    def submit_student_answers(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        answers: list[dict[str, Any]],
        submission_key: str,
        survey_module: str = "syllabus",
    ) -> int:
        """Store student answers when the student has not answered before.

        Args:
            survey_id: Survey identifier.
            group_id: Group identifier.
            student_email: Student email.
            answers: Submitted answers.

        Returns:
            int: Inserted answer rows.
        """

        self._assert_survey_module(survey_id, survey_module)
        student = self._get_active_user_by_email(student_email)
        self._assert_group_belongs_to_student_and_survey(
            group_id=group_id,
            student_id=student["id"],
            survey_id=survey_id,
        )
        self._lock_student_survey_attempt(
            survey_id=survey_id,
            group_id=group_id,
            student_id=student["id"],
        )
        existing_attempt = self.session.execute(
            text(
                """
                SELECT id FROM survey_attempt
                WHERE submission_key=CAST(:submission_key AS UUID)
                  AND survey_id=:survey_id AND group_id=:group_id AND student_id=:student_id
                """
            ),
            {"submission_key": submission_key, "survey_id": survey_id, "group_id": group_id,
             "student_id": student["id"]},
        ).scalar_one_or_none()
        if existing_attempt is not None:
            return int(self.session.execute(
                text("SELECT COUNT(*) FROM survey_answer WHERE attempt_id=:attempt_id"),
                {"attempt_id": existing_attempt},
            ).scalar_one())
        if self._student_has_active_answers(
            survey_id=survey_id,
            group_id=group_id,
            student_id=student["id"],
        ):
            raise ValueError(
                "This survey has already been answered for this group. "
                "Ask an authorized user to reopen the attempt if support is needed."
            )
        question_ids = [int(answer["question_id"]) for answer in answers]
        valid_questions = self._get_question_options(survey_id, question_ids)
        if set(question_ids) - set(valid_questions.keys()):
            raise ValueError("One or more questions do not belong to the survey.")

        attempt_id = self.session.execute(
            text(
                """
                INSERT INTO survey_attempt (
                    survey_id, group_id, student_id, attempt_number, submission_key,
                    created_by_user_id, updated_by_user_id
                )
                SELECT :survey_id, :group_id, :student_id,
                       COALESCE(MAX(attempt_number), 0) + 1, CAST(:submission_key AS UUID),
                       :student_id, :student_id
                FROM survey_attempt
                WHERE survey_id=:survey_id AND group_id=:group_id AND student_id=:student_id
                RETURNING id
                """
            ),
            {"survey_id": survey_id, "group_id": group_id, "student_id": student["id"],
             "submission_key": submission_key},
        ).scalar_one()

        inserted = 0
        for answer in answers:
            question_id = int(answer["question_id"])
            values = answer.get("values") or []
            if isinstance(values, str):
                values = [values]
            if not values:
                raise ValueError("Each answer must include at least one value.")

            if valid_questions[question_id]["single_answer"] and len(values) > 1:
                raise ValueError("A single-answer question received multiple values.")

            option_by_value = valid_questions[question_id]["options"]
            for value in values:
                option = option_by_value.get(value)
                if option is None:
                    raise ValueError(f"Invalid answer option: {value}")
                self.session.execute(
                    text(
                        """
                        INSERT INTO survey_answer (
                            group_id,
                            question_id,
                            option_id,
                            student_id,
                            answer,
                            attempt_id
                        )
                        VALUES (
                            :group_id,
                            :question_id,
                            :option_id,
                            :student_id,
                            :answer,
                            :attempt_id
                        )
                        """
                    ),
                    {
                        "group_id": group_id,
                        "question_id": question_id,
                        "option_id": option["id"],
                        "student_id": student["id"],
                        "answer": value,
                        "attempt_id": attempt_id,
                    },
                )
                inserted += 1

        self.session.commit()
        return inserted

    def reopen_student_survey_attempt(
        self,
        survey_id: int,
        group_id: int,
        student_email: str,
        reopened_by_user_id: int,
    ) -> int:
        """Soft-delete active answers so a student can answer one survey again."""

        self._assert_responsible_can_manage(survey_id, group_id, reopened_by_user_id)
        student = self._get_active_user_by_email(student_email)
        self._assert_group_belongs_to_student_and_survey(
            group_id=group_id,
            student_id=student["id"],
            survey_id=survey_id,
        )
        self._lock_student_survey_attempt(
            survey_id=survey_id,
            group_id=group_id,
            student_id=student["id"],
        )
        result = self.session.execute(
            text(
                """
                UPDATE survey_answer sa
                SET
                    active = FALSE,
                    deleted_at = NOW(),
                    deleted_by_user_id = :reopened_by_user_id
                FROM questions q
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                WHERE sa.question_id = q.id
                  AND asp.survey_id = :survey_id
                  AND sa.group_id = :group_id
                  AND sa.student_id = :student_id
                  AND sa.active = TRUE
                  AND sa.deleted_at IS NULL
                """
            ),
            {
                "survey_id": survey_id,
                "group_id": group_id,
                "student_id": student["id"],
                "reopened_by_user_id": reopened_by_user_id,
            },
        )
        self.session.execute(
            text(
                """
                UPDATE survey_attempt SET active=FALSE, deleted_at=NOW(),
                  deleted_by_user_id=:actor_id, updated_by_user_id=:actor_id
                WHERE survey_id=:survey_id AND group_id=:group_id AND student_id=:student_id
                  AND active=TRUE AND deleted_at IS NULL
                """
            ),
            {"survey_id": survey_id, "group_id": group_id, "student_id": student["id"],
             "actor_id": reopened_by_user_id},
        )
        self.session.commit()
        return int(result.rowcount or 0)

    def request_attempt_reopening(
        self, survey_id: int, group_id: int, student_email: str, reason: str,
        survey_module: str = "syllabus"
    ) -> int:
        """Create one pending request for the student's latest active attempt."""

        self._assert_survey_module(survey_id, survey_module)
        if len(reason) < 10:
            raise ValueError("Reopening reason must contain at least 10 characters.")
        student = self._get_active_user_by_email(student_email)
        self._assert_group_belongs_to_student_and_survey(group_id, student["id"], survey_id)
        attempt_id = self.session.execute(
            text(
                """
                SELECT id FROM survey_attempt
                WHERE survey_id=:survey_id AND group_id=:group_id AND student_id=:student_id
                  AND active=TRUE AND deleted_at IS NULL
                ORDER BY attempt_number DESC LIMIT 1
                """
            ),
            {"survey_id": survey_id, "group_id": group_id, "student_id": student["id"]},
        ).scalar_one_or_none()
        if attempt_id is None:
            raise ValueError("A submitted attempt is required before requesting reopening.")
        existing = self.session.execute(
            text(
                """
                SELECT id FROM survey_reopen_request
                WHERE attempt_id=:attempt_id AND status='pending' AND active=TRUE AND deleted_at IS NULL
                """
            ),
            {"attempt_id": attempt_id},
        ).scalar_one_or_none()
        if existing is not None:
            return int(existing)
        request_id = self.session.execute(
            text(
                """
                INSERT INTO survey_reopen_request (
                  attempt_id, reason, created_by_user_id, updated_by_user_id
                ) VALUES (:attempt_id, :reason, :student_id, :student_id)
                RETURNING id
                """
            ),
            {"attempt_id": attempt_id, "reason": reason, "student_id": student["id"]},
        ).scalar_one()
        self.session.commit()
        return int(request_id)

    def list_attempt_roster(
        self, survey_id: int, group_id: int, responsible_user_id: int
    ) -> list[dict[str, Any]]:
        """Return enrolled students and latest submission/request state."""

        self._assert_responsible_can_manage(survey_id, group_id, responsible_user_id)
        rows = self.session.execute(
            text(
                """
                SELECT student.id AS student_id, student.name AS student_name, student.email,
                       CASE WHEN attempt.id IS NULL THEN 'pending'
                            WHEN request.status='pending' THEN 'reopen_requested'
                            ELSE 'submitted' END AS status,
                       attempt.id AS attempt_id, attempt.attempt_number, attempt.submitted_at,
                       request.id AS request_id, request.status AS request_status,
                       request.reason AS request_reason, request.requested_at,
                       request.decision_note
                FROM enroll enrollment
                JOIN users student ON student.id=enrollment.student_id
                LEFT JOIN LATERAL (
                  SELECT * FROM survey_attempt candidate
                  WHERE candidate.survey_id=:survey_id AND candidate.group_id=:group_id
                    AND candidate.student_id=student.id AND candidate.active=TRUE
                    AND candidate.deleted_at IS NULL
                  ORDER BY candidate.attempt_number DESC LIMIT 1
                ) attempt ON TRUE
                LEFT JOIN LATERAL (
                  SELECT candidate.id, candidate.status, candidate.reason,
                         candidate.requested_at, candidate.decision_note
                  FROM survey_reopen_request candidate
                  WHERE candidate.attempt_id=attempt.id AND candidate.active=TRUE
                    AND candidate.deleted_at IS NULL
                  ORDER BY candidate.created_at DESC LIMIT 1
                ) request ON TRUE
                WHERE enrollment.group_id=:group_id AND enrollment.active=TRUE
                  AND enrollment.deleted_at IS NULL AND student.active=TRUE
                  AND student.deleted_at IS NULL
                ORDER BY student.name
                """
            ),
            {"survey_id": survey_id, "group_id": group_id},
        ).mappings().all()
        return [dict(row) for row in rows]

    def decide_reopening_request(
        self, request_id: int, decision: str, note: str | None, responsible_user_id: int
    ) -> int:
        """Approve or reject one request and reopen answers atomically when approved."""

        request = self.session.execute(
            text(
                """
                SELECT request.id, request.attempt_id, attempt.survey_id, attempt.group_id,
                       attempt.student_id
                FROM survey_reopen_request request
                JOIN survey_attempt attempt ON attempt.id=request.attempt_id
                WHERE request.id=:request_id AND request.status='pending'
                  AND request.active=TRUE AND request.deleted_at IS NULL
                FOR UPDATE OF request
                """
            ),
            {"request_id": request_id},
        ).mappings().first()
        if request is None:
            raise ValueError("Pending reopening request was not found.")
        self._assert_responsible_can_manage(
            int(request["survey_id"]), int(request["group_id"]), responsible_user_id
        )
        self.session.execute(
            text(
                """
                UPDATE survey_reopen_request SET status=:decision, decided_at=NOW(),
                  decided_by_user_id=:actor_id, decision_note=:note, updated_by_user_id=:actor_id
                WHERE id=:request_id
                """
            ),
            {"decision": decision, "actor_id": responsible_user_id, "note": note,
             "request_id": request_id},
        )
        reopened_answers = 0
        if decision == "approved":
            result = self.session.execute(
                text(
                    """
                    UPDATE survey_answer SET active=FALSE, deleted_at=NOW(),
                      deleted_by_user_id=:actor_id, updated_by_user_id=:actor_id
                    WHERE attempt_id=:attempt_id AND active=TRUE AND deleted_at IS NULL
                    """
                ),
                {"attempt_id": request["attempt_id"], "actor_id": responsible_user_id},
            )
            reopened_answers = int(result.rowcount or 0)
            self.session.execute(
                text(
                    """
                    UPDATE survey_attempt SET active=FALSE, deleted_at=NOW(),
                      deleted_by_user_id=:actor_id, updated_by_user_id=:actor_id
                    WHERE id=:attempt_id
                    """
                ),
                {"attempt_id": request["attempt_id"], "actor_id": responsible_user_id},
            )
        self.session.commit()
        return reopened_answers

    def save_group_analysis(
        self,
        survey_id: int,
        group_id: int,
        analysis: str,
        student_comments: str | None,
    ) -> int:
        """Save or update group-level qualitative analysis.

        Args:
            survey_id: Survey identifier.
            group_id: Group identifier.
            analysis: Qualitative analysis.
            student_comments: Optional comments.

        Returns:
            int: Analysis row identifier.
        """

        survey = self.session.execute(
            text("SELECT year, period FROM survey WHERE id = :survey_id"),
            {"survey_id": survey_id},
        ).mappings().first()
        if survey is None:
            raise ValueError("Survey was not found.")

        existing = self.session.execute(
            text(
                """
                SELECT id
                FROM survey_analysis
                WHERE year = :year
                  AND period = :period
                  AND group_id = :group_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                ORDER BY id DESC
                LIMIT 1
                """
            ),
            {"year": survey["year"], "period": survey["period"], "group_id": group_id},
        ).scalar()

        if existing:
            self.session.execute(
                text(
                    """
                    UPDATE survey_analysis
                    SET analysis = :analysis, student_comments = :student_comments
                    WHERE id = :id
                    """
                ),
                {
                    "id": existing,
                    "analysis": analysis,
                    "student_comments": student_comments,
                },
            )
            analysis_id = existing
        else:
            analysis_id = self.session.execute(
                text(
                    """
                    INSERT INTO survey_analysis (
                        year,
                        period,
                        group_id,
                        analysis,
                        student_comments
                    )
                    VALUES (
                        :year,
                        :period,
                        :group_id,
                        :analysis,
                        :student_comments
                    )
                    RETURNING id
                    """
                ),
                {
                    "year": survey["year"],
                    "period": survey["period"],
                    "group_id": group_id,
                    "analysis": analysis,
                    "student_comments": student_comments,
                },
            ).scalar_one()

        self.session.commit()
        return int(analysis_id)

    def upsert_weekly_tracking(self, data: dict[str, Any]) -> int:
        """Create or update one weekly syllabus tracking row."""

        self._assert_group_exists(data["group_id"])
        tracking_id = self.session.execute(
            text(
                """
                INSERT INTO syllabus_weekly_tracking (
                    year,
                    period,
                    group_id,
                    week_number,
                    week_end_number,
                    completed,
                    compliance_percentage,
                    strategies_used,
                    deliverables,
                    observation,
                    created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :year,
                    :period,
                    :group_id,
                    :week_number,
                    :week_end_number,
                    :completed,
                    :compliance_percentage,
                    :strategies_used,
                    :deliverables,
                    :observation,
                    :created_by_user_id,
                    :created_by_user_id
                )
                ON CONFLICT (year, period, group_id, week_number, week_end_number)
                DO UPDATE SET
                    completed = EXCLUDED.completed,
                    compliance_percentage = EXCLUDED.compliance_percentage,
                    strategies_used = EXCLUDED.strategies_used,
                    deliverables = EXCLUDED.deliverables,
                    observation = EXCLUDED.observation,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
        self.session.commit()
        return int(tracking_id)

    def upsert_subject_qualitative(self, data: dict[str, Any]) -> int:
        """Create or update subject-level syllabus SWOT analysis."""

        self._assert_group_exists(data["group_id"])
        qualitative_id = self.session.execute(
            text(
                """
                INSERT INTO syllabus_subject_qualitative (
                    year,
                    period,
                    group_id,
                    strengths,
                    weaknesses,
                    opportunities,
                    threats,
                    created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :year,
                    :period,
                    :group_id,
                    :strengths,
                    :weaknesses,
                    :opportunities,
                    :threats,
                    :created_by_user_id,
                    :created_by_user_id
                )
                ON CONFLICT (year, period, group_id)
                DO UPDATE SET
                    strengths = EXCLUDED.strengths,
                    weaknesses = EXCLUDED.weaknesses,
                    opportunities = EXCLUDED.opportunities,
                    threats = EXCLUDED.threats,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
        self.session.commit()
        return int(qualitative_id)

    def upsert_structural_observation(self, data: dict[str, Any]) -> int:
        """Create or update a syllabus structural observation."""

        self._assert_program_exists(data["program_id"])
        self._assert_subject_exists(data["subject_id"])
        observation_id = self.session.execute(
            text(
                """
                INSERT INTO syllabus_structural_observation (
                    year,
                    period,
                    program_id,
                    subject_id,
                    instrument_applied,
                    offered_in_period,
                    cohort_active,
                    observation,
                    created_by_user_id,
                    updated_by_user_id
                )
                VALUES (
                    :year,
                    :period,
                    :program_id,
                    :subject_id,
                    :instrument_applied,
                    :offered_in_period,
                    :cohort_active,
                    :observation,
                    :created_by_user_id,
                    :created_by_user_id
                )
                ON CONFLICT (year, period, program_id, subject_id)
                DO UPDATE SET
                    instrument_applied = EXCLUDED.instrument_applied,
                    offered_in_period = EXCLUDED.offered_in_period,
                    cohort_active = EXCLUDED.cohort_active,
                    observation = EXCLUDED.observation,
                    updated_by_user_id = EXCLUDED.updated_by_user_id
                RETURNING id
                """
            ),
            data,
        ).scalar_one()
        self.session.commit()
        return int(observation_id)

    def get_tracking_report(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return weekly, qualitative, and structural syllabus report data."""

        tracking_where, tracking_params = self._build_tracking_filter_sql(filters, "swt")
        structural_where, structural_params = self._build_structural_filter_sql(filters)

        weekly_rows = self.session.execute(
            text(
                f"""
                SELECT
                    swt.*,
                    g.name AS group_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    sub.credits,
                    sub.semester,
                    teacher.id AS teacher_id,
                    teacher.name AS teacher_name,
                    p.id AS program_id,
                    p.name AS program_name,
                    fl.name AS formation_level_name,
                    faculty.name AS faculty_name,
                    division.name AS division_name
                FROM syllabus_weekly_tracking swt
                JOIN groups g ON g.id = swt.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE swt.active = TRUE
                  AND swt.deleted_at IS NULL
                  {tracking_where}
                ORDER BY sub.semester, sub.name, g.name, swt.week_number, swt.week_end_number
                """
            ),
            tracking_params,
        ).mappings().all()

        qualitative_rows = self.session.execute(
            text(
                f"""
                SELECT
                    ssq.*,
                    g.name AS group_name,
                    sub.id AS subject_id,
                    sub.name AS subject_name,
                    sub.credits,
                    sub.semester,
                    teacher.id AS teacher_id,
                    teacher.name AS teacher_name,
                    p.id AS program_id,
                    p.name AS program_name,
                    fl.name AS formation_level_name,
                    faculty.name AS faculty_name,
                    division.name AS division_name
                FROM syllabus_subject_qualitative ssq
                JOIN groups g ON g.id = ssq.group_id
                JOIN users teacher ON teacher.id = g.teacher_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN programs p ON p.id = sp.program_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE ssq.active = TRUE
                  AND ssq.deleted_at IS NULL
                  {self._build_tracking_filter_sql(filters, "ssq")[0]}
                ORDER BY sub.semester, sub.name, g.name
                """
            ),
            tracking_params,
        ).mappings().all()

        structural_rows = self.session.execute(
            text(
                f"""
                SELECT
                    sso.*,
                    sub.name AS subject_name,
                    sub.semester,
                    sub.credits,
                    p.id AS program_id,
                    p.name AS program_name,
                    fl.name AS formation_level_name,
                    faculty.name AS faculty_name,
                    division.name AS division_name
                FROM syllabus_structural_observation sso
                JOIN programs p ON p.id = sso.program_id
                JOIN subject sub ON sub.id = sso.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN formation_level fl ON fl.id = p.formation_level_id
                JOIN department faculty ON faculty.id = p.faculty_id
                LEFT JOIN department division ON division.id = faculty.department_parent
                JOIN headquarter hq ON hq.id = faculty.headquarter_id
                WHERE sso.active = TRUE
                  AND sso.deleted_at IS NULL
                  {structural_where}
                ORDER BY sub.semester, sub.name
                """
            ),
            structural_params,
        ).mappings().all()

        weekly = [dict(row) for row in weekly_rows]
        return {
            "weekly_tracking": weekly,
            "subject_qualitative": [dict(row) for row in qualitative_rows],
            "structural_observations": [dict(row) for row in structural_rows],
            "tracking_kpis": self._build_tracking_kpis(weekly, [dict(row) for row in structural_rows]),
        }

    def get_dashboard(self, filters: dict[str, Any]) -> dict[str, Any]:
        """Return KPI and stacked-bar data for dashboards and reports.

        Args:
            filters: Dashboard filters.

        Returns:
            dict[str, Any]: Dashboard aggregate data.
        """

        where_sql, params = self._build_dashboard_filter_sql(filters)

        kpis = self.session.execute(
            text(
                f"""
                SELECT
                    COUNT(DISTINCT sa.student_id) AS students_answered,
                    COUNT(DISTINCT g.teacher_id) AS teachers_count,
                    COUNT(DISTINCT sub.id) AS active_subjects_count,
                    COUNT(sa.id) AS answers_count
                FROM survey_answer sa
                JOIN questions q ON q.id = sa.question_id
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                JOIN survey sv ON sv.id = asp.survey_id
                JOIN groups g ON g.id = sa.group_id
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
                WHERE sa.active = TRUE
                  AND sa.deleted_at IS NULL
                  AND q.deleted_at IS NULL
                  AND asp.deleted_at IS NULL
                  AND sv.deleted_at IS NULL
                  {where_sql}
                """
            ),
            params,
        ).mappings().one()

        answer_rows = self.session.execute(
            text(
                f"""
                SELECT
                    asp.id AS category_id,
                    asp.name AS category_name,
                    q.id AS question_id,
                    q.description AS question,
                    sa.answer AS answer,
                    COUNT(*) AS total
                FROM survey_answer sa
                JOIN questions q ON q.id = sa.question_id
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                JOIN survey sv ON sv.id = asp.survey_id
                JOIN groups g ON g.id = sa.group_id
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
                WHERE sa.active = TRUE
                  AND sa.deleted_at IS NULL
                  AND q.deleted_at IS NULL
                  AND asp.deleted_at IS NULL
                  AND sv.deleted_at IS NULL
                  {where_sql}
                GROUP BY asp.id, asp.name, q.id, q.description, sa.answer
                ORDER BY asp.name, q.display_order, q.id, sa.answer
                """
            ),
            params,
        ).mappings().all()

        qualitative_rows = self.session.execute(
            text(
                f"""
                SELECT DISTINCT
                    g.id AS group_id,
                    sub.name AS subject_name,
                    g.name AS group_name,
                    teacher.name AS teacher_name,
                    p.name AS program_name,
                    faculty.name AS faculty_name,
                    division.name AS division_name,
                    sv.year,
                    sv.period,
                    COALESCE(sa2.analysis, '') AS analysis,
                    COALESCE(sa2.student_comments, '') AS student_comments
                FROM groups g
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
                JOIN survey sv ON sv.program_id = p.id
                LEFT JOIN survey_analysis sa2
                  ON sa2.group_id = g.id
                 AND sa2.year = sv.year
                 AND sa2.period = sv.period
                 AND sa2.active = TRUE
                 AND sa2.deleted_at IS NULL
                WHERE g.active = TRUE
                  AND g.deleted_at IS NULL
                  AND sv.deleted_at IS NULL
                  {where_sql}
                ORDER BY sub.name, g.name
                """
            ),
            params,
        ).mappings().all()

        answer_program_rows = self.session.execute(
            text(
                f"""
                SELECT
                    p.id AS program_id,
                    p.name AS program_name,
                    fl.name AS formation_level_name,
                    COUNT(sa.id) AS answers_count,
                    COUNT(DISTINCT sa.student_id) AS students_answered,
                    COUNT(DISTINCT g.teacher_id) AS teachers_count,
                    COUNT(DISTINCT sub.id) AS active_subjects_count
                FROM survey_answer sa
                JOIN questions q ON q.id = sa.question_id
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                JOIN survey sv ON sv.id = asp.survey_id
                JOIN groups g ON g.id = sa.group_id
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
                WHERE sa.active = TRUE
                  AND sa.deleted_at IS NULL
                  AND q.deleted_at IS NULL
                  AND asp.deleted_at IS NULL
                  AND sv.deleted_at IS NULL
                  {where_sql}
                GROUP BY p.id, p.name, fl.name
                ORDER BY p.name
                """
            ),
            params,
        ).mappings().all()

        tracking_report = self.get_tracking_report(filters)
        qualitative = [dict(row) for row in qualitative_rows]
        return {
            "filters": filters,
            "report_context": self._build_report_context(filters, tracking_report, qualitative),
            "kpis": {
                "students_answered": int(kpis["students_answered"] or 0),
                "teachers_count": int(kpis["teachers_count"] or 0),
                "active_subjects_count": int(kpis["active_subjects_count"] or 0),
                "answers_count": int(kpis["answers_count"] or 0),
            },
            "stacked_bars": self._build_stacked_bars(answer_rows),
            "answer_counts": [dict(row) for row in answer_rows],
            "qualitative_reports": qualitative,
            "tracking_report": tracking_report,
            "program_summaries": self._build_dashboard_program_summaries(
                [dict(row) for row in answer_program_rows],
                tracking_report,
            ),
        }

    def get_filter_options(self, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return available dashboard filter values.

        Returns:
            dict[str, Any]: Filter option groups.
        """

        extra_queries = {
            "categories": "SELECT id, name FROM survey_aspect WHERE active = TRUE AND deleted_at IS NULL ORDER BY name",
        }
        return get_academic_filter_options(
            self.session,
            filters,
            extra_queries=extra_queries,
            include_subject_modalities=True,
        )

    def _assert_can_create_question_bank(self, bank: QuestionBank) -> None:
        """Validate who can create the global Syllabus bank.

        Args:
            bank: Question bank being created.
        """

        if bank.survey_module != "syllabus":
            return
        if bank.bank_scope != "global" or bank.program_id is not None:
            raise ValueError("Syllabus question banks must be global.")
        if not self._user_has_any_role(bank.creator_id, {"Director DEA"}):
            raise ValueError("Only Director DEA can create Syllabus question banks.")

    def _get_active_question_bank_for_management(self, bank_id: int) -> dict[str, Any]:
        """Load one active question bank for management operations.

        Args:
            bank_id: Question bank identifier.

        Returns:
            dict[str, Any]: Question bank metadata.
        """

        bank = self.session.execute(
            text(
                """
                SELECT id, bank_scope, program_id
                FROM survey_question_bank
                WHERE id = :bank_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"bank_id": bank_id},
        ).mappings().first()
        if bank is None:
            raise ValueError("Question bank was not found or is inactive.")
        return dict(bank)

    def _assert_can_manage_existing_question_bank(self, bank: dict[str, Any], user_id: int) -> None:
        """Validate whether a user can update or delete an existing bank.

        Args:
            bank: Question bank metadata.
            user_id: User performing the management action.
        """

        if bank["bank_scope"] == "global":
            if not self._user_has_any_role(user_id, {"Director DEA"}):
                raise ValueError("Only Director DEA can manage Syllabus question banks.")
            return

        raise ValueError("Syllabus question banks must be global.")

    def _assert_can_select_program_bank(self, user_id: int, program_id: int) -> None:
        """Validate who can select a bank for a program.

        Args:
            user_id: User performing the selection.
            program_id: Program that will use the selected bank.
        """

        if not self._can_manage_program_bank(user_id, program_id):
            raise ValueError("The user cannot select question banks for this program.")

    def _can_manage_program_bank(self, user_id: int, program_id: int) -> bool:
        """Check whether a user can manage a program's syllabus bank.

        Args:
            user_id: User identifier.
            program_id: Program identifier.

        Returns:
            bool: True when the user has a high-level role or a curriculum role
            associated with the program faculty.
        """

        if self._user_has_any_role(
            user_id,
            {"Admin", "Director DEA", "Vicerrector Académico", "Rector"},
        ):
            return True

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM assigned_roles ar
                JOIN roles r ON r.id = ar.role_id
                JOIN programs p ON p.faculty_id = ar.department_id
                WHERE ar.user_id = :user_id
                  AND p.id = :program_id
                  AND r.name = 'Docente Currículo'
                  AND ar.active = TRUE
                  AND ar.deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"user_id": user_id, "program_id": program_id},
        ).scalar()
        return bool(found)

    def _user_has_any_role(self, user_id: int, role_names: set[str]) -> bool:
        """Check whether a user has one of the requested roles.

        Args:
            user_id: User identifier.
            role_names: Accepted role names.

        Returns:
            bool: True when at least one active role matches.
        """

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM assigned_roles ar
                JOIN roles r ON r.id = ar.role_id
                WHERE ar.user_id = :user_id
                  AND r.name = ANY(:role_names)
                  AND ar.active = TRUE
                  AND ar.deleted_at IS NULL
                LIMIT 1
                """
            ),
            {"user_id": user_id, "role_names": list(role_names)},
        ).scalar()
        return bool(found)

    def _assert_responsible_can_manage(
        self, survey_id: int, group_id: int, responsible_user_id: int
    ) -> None:
        """Validate module-specific responsibility for roster and reopening actions."""

        allowed = self.session.execute(
            text(
                """
                SELECT EXISTS (
                  SELECT 1
                  FROM survey survey_row
                  JOIN programs program ON program.id=survey_row.program_id
                  JOIN department faculty ON faculty.id=program.faculty_id
                  JOIN groups group_row ON group_row.id=:group_id
                  JOIN subject subject_row ON subject_row.id=group_row.subject_id
                  JOIN areas area ON area.id=subject_row.area_id
                  JOIN study_plan plan ON plan.id=area.study_plan_id AND plan.program_id=program.id
                  WHERE survey_row.id=:survey_id
                    AND (
                      EXISTS (
                        SELECT 1 FROM assigned_roles assignment
                        JOIN roles role ON role.id=assignment.role_id
                        WHERE assignment.user_id=:user_id AND assignment.active=TRUE
                          AND assignment.deleted_at IS NULL AND role.name='Admin'
                          AND role.active=TRUE AND role.deleted_at IS NULL
                      )
                      OR (
                        survey_row.survey_module='sea' AND EXISTS (
                          SELECT 1 FROM assigned_roles assignment
                          JOIN roles role ON role.id=assignment.role_id
                          WHERE assignment.user_id=:user_id AND assignment.active=TRUE
                            AND assignment.deleted_at IS NULL AND role.name='Docente SEA'
                            AND assignment.department_id=program.faculty_id
                        )
                      )
                      OR (
                        survey_row.survey_module='syllabus' AND (
                          group_row.teacher_id=:user_id
                          OR EXISTS (
                            SELECT 1 FROM assigned_roles assignment
                            JOIN roles role ON role.id=assignment.role_id
                            JOIN department scope ON scope.id=assignment.department_id
                            WHERE assignment.user_id=:user_id AND assignment.active=TRUE
                              AND assignment.deleted_at IS NULL
                              AND (
                                (role.name IN ('Docente Currículo','Decano Facultad')
                                  AND assignment.department_id=program.faculty_id)
                                OR (role.name='Decano División'
                                  AND faculty.department_parent=assignment.department_id)
                                OR (role.name IN ('Rector','Vicerrector Académico','Director DEA')
                                  AND scope.headquarter_id=faculty.headquarter_id)
                              )
                          )
                        )
                      )
                    )
                )
                """
            ),
            {"survey_id": survey_id, "group_id": group_id, "user_id": responsible_user_id},
        ).scalar_one()
        if not allowed:
            raise ValueError("You are not responsible for this survey group.")

    def _assert_survey_module(self, survey_id: int, survey_module: str) -> None:
        """Ensure an endpoint cannot operate on another module's assessment."""

        exists = self.session.execute(
            text(
                """
                SELECT 1 FROM survey
                WHERE id=:survey_id AND survey_module=:survey_module
                  AND active=TRUE AND deleted_at IS NULL
                """
            ),
            {"survey_id": survey_id, "survey_module": survey_module},
        ).first()
        if exists is None:
            raise ValueError("Published survey was not found for this module.")

    def _get_active_user_by_email(self, email: str) -> dict[str, Any]:
        """Load an active user by email.

        Args:
            email: User email.

        Returns:
            dict[str, Any]: User row.
        """

        user = self.session.execute(
            text(
                """
                SELECT id, email, name
                FROM users
                WHERE lower(email) = lower(:email)
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"email": email},
        ).mappings().first()
        if user is None:
            raise ValueError("User was not found or is inactive.")
        return dict(user)

    def _assert_group_exists(self, group_id: int) -> None:
        """Validate that a group exists and is active."""

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM groups
                WHERE id = :group_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"group_id": group_id},
        ).scalar()
        if not found:
            raise ValueError("Group was not found or is inactive.")

    def _assert_program_exists(self, program_id: int) -> None:
        """Validate that a program exists and is active."""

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

    def _assert_subject_exists(self, subject_id: int) -> None:
        """Validate that an academic space exists and is active."""

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM subject
                WHERE id = :subject_id
                  AND active = TRUE
                  AND deleted_at IS NULL
                """
            ),
            {"subject_id": subject_id},
        ).scalar()
        if not found:
            raise ValueError("Academic space was not found or is inactive.")

    def _build_tracking_filter_sql(self, filters: dict[str, Any], alias: str) -> tuple[str, dict[str, Any]]:
        """Build filters for weekly and qualitative syllabus tracking queries."""

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": f"{alias}.year",
            "period": f"{alias}.period",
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

    def _build_structural_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build filters for structural syllabus observation queries."""

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "year": "sso.year",
            "period": "sso.period",
            "headquarter_id": "hq.id",
            "division_id": "division.id",
            "faculty_id": "faculty.id",
            "formation_level_id": "fl.id",
            "program_id": "sso.program_id",
            "semester": "sub.semester",
            "subject_id": "sub.id",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def _build_tracking_kpis(
        self,
        weekly_rows: list[dict[str, Any]],
        structural_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build KPI values for the institutional syllabus tracking report."""

        applied = [row for row in structural_rows if row.get("instrument_applied")]
        not_applied = [row for row in structural_rows if not row.get("instrument_applied")]
        completed_weeks = [row for row in weekly_rows if row.get("completed")]
        avg_compliance = 0.0
        if weekly_rows:
            avg_compliance = round(
                sum(float(row.get("compliance_percentage") or 0) for row in weekly_rows) / len(weekly_rows),
                2,
            )
        return {
            "weekly_rows_count": len(weekly_rows),
            "completed_weeks_count": len(completed_weeks),
            "average_compliance": avg_compliance,
            "applied_subjects_count": len(applied),
            "not_applied_subjects_count": len(not_applied),
        }

    def _build_dashboard_program_summaries(
        self,
        answer_program_rows: list[dict[str, Any]],
        tracking_report: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Build one Syllabus dashboard summary per academic program.

        Args:
            answer_program_rows: Answer aggregates grouped by program.
            tracking_report: Weekly, qualitative, and structural tracking data.

        Returns:
            list[dict[str, Any]]: Program rows used by the institutional dashboard.
        """

        programs: dict[int, dict[str, Any]] = {}

        def ensure_program(row: dict[str, Any]) -> dict[str, Any] | None:
            """Return the mutable summary row for a program-bearing source row."""

            program_id = row.get("program_id")
            if program_id is None:
                return None
            key = int(program_id)
            summary = programs.setdefault(
                key,
                {
                    "program_id": key,
                    "program_name": row.get("program_name") or "Programa sin nombre",
                    "formation_level_name": row.get("formation_level_name"),
                    "weekly_tracking_count": 0,
                    "qualitative_count": 0,
                    "structural_count": 0,
                    "answers_count": 0,
                    "students_answered": 0,
                    "teachers_count": 0,
                    "active_subjects_count": 0,
                    "average_compliance": 0.0,
                    "_compliance_total": 0.0,
                    "_compliance_rows": 0,
                },
            )
            if not summary.get("formation_level_name") and row.get("formation_level_name"):
                summary["formation_level_name"] = row.get("formation_level_name")
            return summary

        for row in answer_program_rows:
            summary = ensure_program(row)
            if summary is None:
                continue
            summary["answers_count"] += int(row.get("answers_count") or 0)
            summary["students_answered"] += int(row.get("students_answered") or 0)
            summary["teachers_count"] += int(row.get("teachers_count") or 0)
            summary["active_subjects_count"] += int(row.get("active_subjects_count") or 0)

        for row in tracking_report.get("weekly_tracking", []) or []:
            summary = ensure_program(row)
            if summary is None:
                continue
            summary["weekly_tracking_count"] += 1
            summary["_compliance_total"] += float(row.get("compliance_percentage") or 0)
            summary["_compliance_rows"] += 1

        for row in tracking_report.get("subject_qualitative", []) or []:
            summary = ensure_program(row)
            if summary is not None:
                summary["qualitative_count"] += 1

        for row in tracking_report.get("structural_observations", []) or []:
            summary = ensure_program(row)
            if summary is not None:
                summary["structural_count"] += 1

        result: list[dict[str, Any]] = []
        for summary in programs.values():
            compliance_rows = int(summary.pop("_compliance_rows"))
            compliance_total = float(summary.pop("_compliance_total"))
            if compliance_rows:
                summary["average_compliance"] = round(compliance_total / compliance_rows, 2)
            elif summary["answers_count"] or summary["qualitative_count"] or summary["structural_count"]:
                summary["average_compliance"] = 100.0
            result.append(summary)

        return sorted(result, key=lambda item: str(item.get("program_name") or ""))

    def _build_report_context(
        self,
        filters: dict[str, Any],
        tracking_report: dict[str, Any],
        qualitative_rows: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build human-readable report context from available report rows.

        Args:
            filters: Dashboard/report filters used by the request.
            tracking_report: Syllabus tracking data.
            qualitative_rows: Survey qualitative rows.

        Returns:
            dict[str, Any]: Program, faculty, division, year, and period when found.
        """

        context: dict[str, Any] = {
            "year": filters.get("year"),
            "period": filters.get("period"),
        }
        candidate_rows = (
            tracking_report.get("weekly_tracking", [])
            + tracking_report.get("structural_observations", [])
            + tracking_report.get("subject_qualitative", [])
            + qualitative_rows
        )
        for row in candidate_rows:
            for key in ["program_name", "faculty_name", "division_name", "year", "period"]:
                value = row.get(key)
                if value and not context.get(key):
                    context[key] = value
        return context

    def _get_survey_categories(self, survey_id: int) -> list[dict[str, Any]]:
        """Load categories, questions, and options for a survey.

        Args:
            survey_id: Survey identifier.

        Returns:
            list[dict[str, Any]]: Nested category payload.
        """

        rows = self.session.execute(
            text(
                """
                SELECT
                    asp.id AS category_id,
                    asp.name AS category_name,
                    q.id AS question_id,
                    q.description,
                    q.question_type,
                    q.single_answer,
                    opt.id AS option_id,
                    opt.label,
                    opt.value
                FROM survey_aspect asp
                JOIN questions q ON q.survey_aspect_id = asp.id
                LEFT JOIN survey_question_option opt ON opt.question_id = q.id
                  AND opt.active = TRUE
                  AND opt.deleted_at IS NULL
                WHERE asp.survey_id = :survey_id
                  AND asp.active = TRUE
                  AND q.active = TRUE
                  AND asp.deleted_at IS NULL
                  AND q.deleted_at IS NULL
                ORDER BY asp.id, q.display_order, q.id, opt.display_order, opt.id
                """
            ),
            {"survey_id": survey_id},
        ).mappings().all()

        categories: dict[int, dict[str, Any]] = {}
        questions: dict[int, dict[str, Any]] = {}
        for row in rows:
            category = categories.setdefault(
                row["category_id"],
                {"id": row["category_id"], "name": row["category_name"], "questions": []},
            )
            question = questions.setdefault(
                row["question_id"],
                {
                    "id": row["question_id"],
                    "description": row["description"],
                    "question_type": row["question_type"],
                    "single_answer": row["single_answer"],
                    "options": [],
                },
            )
            if question not in category["questions"]:
                category["questions"].append(question)
            if row["option_id"] is not None:
                question["options"].append(
                    {
                        "id": row["option_id"],
                        "label": row["label"],
                        "value": row["value"],
                    }
                )
        return list(categories.values())

    def _assert_group_belongs_to_student_and_survey(
        self,
        group_id: int,
        student_id: int,
        survey_id: int,
    ) -> None:
        """Validate that the student can answer the survey for the group.

        Args:
            group_id: Group identifier.
            student_id: Student identifier.
            survey_id: Survey identifier.
        """

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM enroll e
                JOIN groups g ON g.id = e.group_id
                JOIN subject sub ON sub.id = g.subject_id
                JOIN areas ar ON ar.id = sub.area_id
                JOIN study_plan sp ON sp.id = ar.study_plan_id
                JOIN survey sv ON sv.program_id = sp.program_id
                WHERE e.student_id = :student_id
                  AND e.group_id = :group_id
                  AND sv.id = :survey_id
                  AND e.active = TRUE
                  AND g.active = TRUE
                  AND sv.status = 'published'
                  AND e.deleted_at IS NULL
                  AND g.deleted_at IS NULL
                  AND sv.deleted_at IS NULL
                """
            ),
            {
                "student_id": student_id,
                "group_id": group_id,
                "survey_id": survey_id,
            },
        ).scalar()
        if not found:
            raise ValueError("The student is not allowed to answer this survey group.")

    def _student_has_active_answers(self, survey_id: int, group_id: int, student_id: int) -> bool:
        """Check whether a student already has active answers for a survey group."""

        found = self.session.execute(
            text(
                """
                SELECT 1
                FROM survey_answer sa
                JOIN questions q ON q.id = sa.question_id
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                WHERE asp.survey_id = :survey_id
                  AND sa.group_id = :group_id
                  AND sa.student_id = :student_id
                  AND sa.active = TRUE
                  AND sa.deleted_at IS NULL
                LIMIT 1
                """
            ),
            {
                "survey_id": survey_id,
                "group_id": group_id,
                "student_id": student_id,
            },
        ).scalar()
        return bool(found)

    def _lock_student_survey_attempt(self, survey_id: int, group_id: int, student_id: int) -> None:
        """Serialize answer and reopen operations for one student survey attempt."""

        self.session.execute(
            text(
                """
                SELECT pg_advisory_xact_lock(
                    CAST(:survey_id AS INTEGER),
                    hashtext(:attempt_key)
                )
                """
            ),
            {
                "survey_id": survey_id,
                "attempt_key": f"{group_id}:{student_id}",
            },
        )

    def _get_question_options(
        self,
        survey_id: int,
        question_ids: list[int],
    ) -> dict[int, dict[str, Any]]:
        """Load allowed answer options for selected survey questions.

        Args:
            survey_id: Survey identifier.
            question_ids: Question IDs submitted by the student.

        Returns:
            dict[int, dict[str, Any]]: Question metadata keyed by question ID.
        """

        rows = self.session.execute(
            text(
                """
                SELECT
                    q.id AS question_id,
                    q.single_answer,
                    opt.id AS option_id,
                    opt.value
                FROM questions q
                JOIN survey_aspect asp ON asp.id = q.survey_aspect_id
                JOIN survey sv ON sv.id = asp.survey_id
                JOIN survey_question_option opt ON opt.question_id = q.id
                WHERE sv.id = :survey_id
                  AND q.id = ANY(:question_ids)
                  AND q.active = TRUE
                  AND opt.active = TRUE
                  AND q.deleted_at IS NULL
                  AND opt.deleted_at IS NULL
                """
            ),
            {"survey_id": survey_id, "question_ids": question_ids},
        ).mappings().all()

        questions: dict[int, dict[str, Any]] = {}
        for row in rows:
            question = questions.setdefault(
                row["question_id"],
                {"single_answer": row["single_answer"], "options": {}},
            )
            question["options"][row["value"]] = {"id": row["option_id"], "value": row["value"]}
        return questions

    def _build_dashboard_filter_sql(self, filters: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Build reusable SQL filters for dashboard queries.

        Args:
            filters: Raw filter dictionary from the API.

        Returns:
            tuple[str, dict[str, Any]]: SQL fragment and bound parameters.
        """

        clauses: list[str] = []
        params: dict[str, Any] = {}
        mapping = {
            "survey_id": "sv.id",
            "year": "sv.year",
            "period": "sv.period",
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
            "category_id": "asp.id",
        }
        for key, column in mapping.items():
            value = filters.get(key)
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def _build_stacked_bars(self, rows: list[Any]) -> list[dict[str, Any]]:
        """Transform grouped answer rows into stacked-bar friendly data.

        Args:
            rows: Aggregated answer rows.

        Returns:
            list[dict[str, Any]]: Chart series by question.
        """

        questions: dict[int, dict[str, Any]] = {}
        for row in rows:
            item = questions.setdefault(
                row["question_id"],
                {
                    "question_id": row["question_id"],
                    "question": row["question"],
                    "category_id": row["category_id"],
                    "category_name": row["category_name"],
                    "answers": {},
                },
            )
            item["answers"][row["answer"]] = int(row["total"])
        return list(questions.values())
