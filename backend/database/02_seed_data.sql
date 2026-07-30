-- gcSantoto public MVP seed data.
-- All people, emails, documents and academic records in this file are fictitious.

BEGIN;

INSERT INTO processes (id, name) VALUES
(1, 'Direccionamiento Academico'),
(2, 'Aseguramiento de la Calidad'),
(3, 'Ensenanza - Aprendizaje'),
(4, 'Internacionalizacion')
ON CONFLICT DO NOTHING;

INSERT INTO headquarter (id, name, headquarter_type) VALUES
(1, 'Sede Demo', 'Sede')
ON CONFLICT DO NOTHING;

INSERT INTO department_type (id, name) VALUES
(1, 'Rectoria'),
(2, 'Division'),
(3, 'Facultad'),
(4, 'Direccion')
ON CONFLICT DO NOTHING;

INSERT INTO department (id, name, code, email, headquarter_id, process_id, department_parent, department_type_id) VALUES
(1, 'Rectoria Demo', 'DEMO-RECT', 'rectoria.demo@example.edu', 1, 1, NULL, 1),
(2, 'Division Academica Demo', 'DEMO-DIV', 'division.demo@example.edu', 1, 1, 1, 2),
(3, 'Facultad Demo de Ingenieria', 'DEMO-FAC', 'facultad.demo@example.edu', 1, 3, 2, 3),
(4, 'Direccion Academica Demo', 'DEMO-DEA', 'direccion.demo@example.edu', 1, 2, 1, 4)
ON CONFLICT DO NOTHING;

INSERT INTO formation_level (id, name) VALUES
(1, 'Universitario'),
(2, 'Especializacion'),
(3, 'Maestria')
ON CONFLICT DO NOTHING;

INSERT INTO modality (id, name) VALUES
(1, 'Presencial'),
(2, 'Virtual')
ON CONFLICT DO NOTHING;

INSERT INTO academic_period (id, year, period, name, starts_on, ends_on) VALUES
(1, 2026, 1, '2026-I', DATE '2026-01-15', DATE '2026-06-15')
ON CONFLICT DO NOTHING;

INSERT INTO roles (id, name) VALUES
(1, 'Admin'),
(2, 'Estudiante'),
(3, 'Docente'),
(4, 'Docente Curriculo'),
(5, 'Docente SEA'),
(6, 'Decano Facultad'),
(7, 'Decano Division'),
(8, 'Director DEA'),
(9, 'Vicerrector Academico'),
(10, 'Rector')
ON CONFLICT DO NOTHING;

INSERT INTO users (id, document_number, email, name, password_hash, must_change_password, password_changed_at) VALUES
(1, '100000001', 'admin.demo@example.edu', 'Admin Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW()),
(2, '100000002', 'director.demo@example.edu', 'Director Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW()),
(3, '100000003', 'lider.demo@example.edu', 'Lider Curricular Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW()),
(4, '100000004', 'docente.demo@example.edu', 'Docente Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW()),
(5, '100000005', 'estudiante.demo@example.edu', 'Estudiante Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW()),
(6, '100000006', 'sea.demo@example.edu', 'Docente SEA Demo', crypt('DemoPublic2026!', gen_salt('bf')), FALSE, NOW())
ON CONFLICT (id) DO UPDATE SET
  email = EXCLUDED.email,
  name = EXCLUDED.name,
  password_hash = EXCLUDED.password_hash,
  must_change_password = FALSE,
  password_changed_at = NOW(),
  active = TRUE,
  deleted_at = NULL;

INSERT INTO assigned_roles (id, user_id, role_id, department_id) VALUES
(1, 1, 1, 1),
(2, 2, 8, 4),
(3, 3, 4, 3),
(4, 4, 3, 3),
(5, 5, 2, 3),
(6, 6, 5, 3)
ON CONFLICT (user_id, role_id, department_id) DO NOTHING;

INSERT INTO programs (id, name, faculty_id, snies_code, single_registration, status, academic_level, formation_level_id, modality_id, recognition) VALUES
(1, 'Ingenieria Demo', 3, 100001, NULL, 'Activo', 'Pregrado', 1, 1, 'Registro calificado')
ON CONFLICT DO NOTHING;

INSERT INTO study_plan (id, name, program_id, credits, subjects, semesters, creation_year, entry_profile) VALUES
(1, 'Plan Demo 2026', 1, 150, 4, 4, 2026, 'Perfil de ingreso ficticio para pruebas publicas.')
ON CONFLICT DO NOTHING;

INSERT INTO curriculum_term (id, study_plan_id, term_number, name) VALUES
(1, 1, 1, 'Semestre 1'),
(2, 1, 2, 'Semestre 2')
ON CONFLICT DO NOTHING;

INSERT INTO areas (id, name, study_plan_id) VALUES
(1, 'Fundamentacion', 1),
(2, 'Ingenieria Aplicada', 1)
ON CONFLICT DO NOTHING;

INSERT INTO subject (id, name, area_id, study_plan_id, curriculum_term_id, semester, credits, hours_aw, hours_iw, subject_type, subject_modality, subject_component) VALUES
(1, 'Introduccion a Proyectos', 1, 1, 1, 1, 3, 4, 5, 'Teórico – Práctica', 1, 'Obligatoria'),
(2, 'Analitica Curricular', 2, 1, 2, 2, 3, 4, 5, 'Teórico – Práctica', 1, 'Obligatoria')
ON CONFLICT DO NOTHING;

INSERT INTO cohort (id, program_id, study_plan_id, admission_period_id, code, name) VALUES
(1, 1, 1, 1, 'DEMO-2026', 'Cohorte Demo 2026')
ON CONFLICT DO NOTHING;

INSERT INTO cohort_term_offering (id, cohort_id, study_plan_id, curriculum_term_id, academic_period_id) VALUES
(1, 1, 1, 1, 1),
(2, 1, 1, 2, 1)
ON CONFLICT DO NOTHING;

INSERT INTO subject_offering (id, cohort_term_offering_id, curriculum_term_id, subject_id) VALUES
(1, 1, 1, 1),
(2, 2, 2, 2)
ON CONFLICT DO NOTHING;

INSERT INTO groups (id, subject_id, academic_period_id, subject_offering_id, name, year, period, teacher_id) VALUES
(1, 1, 1, 1, 'A', 2026, 1, 4),
(2, 2, 1, 2, 'A', 2026, 1, 4)
ON CONFLICT DO NOTHING;

INSERT INTO enroll (id, group_id, student_id) VALUES
(1, 1, 5),
(2, 2, 5)
ON CONFLICT DO NOTHING;

INSERT INTO student_program_enrollment (id, student_id, program_id, study_plan_id, cohort_id, admission_period_id) VALUES
(1, 5, 1, 1, 1, 1)
ON CONFLICT DO NOTHING;

INSERT INTO survey_question_bank (id, name, description, bank_scope, program_id, creator_id) VALUES
(1, 'Banco Demo Syllabus', 'Preguntas ficticias para seguimiento publico.', 'program', 1, 3)
ON CONFLICT DO NOTHING;

INSERT INTO survey_program_question_bank (id, program_id, question_bank_id, selected_by_user_id) VALUES
(1, 1, 1, 3)
ON CONFLICT DO NOTHING;

INSERT INTO survey (id, title, welcome, year, period, start_date, end_date, program_id, creator_id, question_bank_id, status, published_at) VALUES
(1, 'Seguimiento Demo a Syllabus', 'Encuesta ficticia para validar el flujo publico.', 2026, 1, DATE '2026-01-15', DATE '2026-12-15', 1, 3, 1, 'published', NOW())
ON CONFLICT DO NOTHING;

INSERT INTO survey_aspect (id, name, survey_id) VALUES
(1, 'Seguimiento general', 1)
ON CONFLICT DO NOTHING;

INSERT INTO questions (id, description, answers, question_type, single_answer, survey_aspect_id, display_order) VALUES
(1, 'El syllabus fue socializado al inicio del periodo?', 'Si|No', 'single_choice', TRUE, 1, 1),
(2, 'Las actividades desarrolladas corresponden a los resultados de aprendizaje?', 'Si|Parcialmente|No', 'single_choice', TRUE, 1, 2)
ON CONFLICT DO NOTHING;

INSERT INTO survey_question_option (id, question_id, label, value, display_order) VALUES
(1, 1, 'Si', 'Si', 1),
(2, 1, 'No', 'No', 2),
(3, 2, 'Si', 'Si', 1),
(4, 2, 'Parcialmente', 'Parcialmente', 2),
(5, 2, 'No', 'No', 3)
ON CONFLICT DO NOTHING;

INSERT INTO survey_result (id, year, period, group_id, question_id, answer, total) VALUES
(1, 2026, 1, 1, 1, 'Si', 18),
(2, 2026, 1, 1, 1, 'No', 2),
(3, 2026, 1, 1, 2, 'Si', 16),
(4, 2026, 1, 1, 2, 'Parcialmente', 4)
ON CONFLICT DO NOTHING;

INSERT INTO survey_analysis (id, year, period, group_id, analysis, student_comments) VALUES
(1, 2026, 1, 1, 'El seguimiento evidencia cumplimiento alto con oportunidades de mejora en retroalimentacion.', 'Comentarios ficticios de estudiantes demo.')
ON CONFLICT DO NOTHING;

INSERT INTO syllabus_weekly_tracking (id, year, period, group_id, week_number, week_end_number, completed, compliance_percentage, strategies_used, deliverables, observation) VALUES
(1, 2026, 1, 1, 1, 4, TRUE, 87.50, 'Aprendizaje basado en proyectos', 'Bitacora y rubrica demo', 'Registro ficticio para validar reportes.'),
(2, 2026, 1, 2, 1, 4, TRUE, 82.00, 'Taller guiado', 'Evidencia demo', 'Registro ficticio para validar reportes.')
ON CONFLICT DO NOTHING;

INSERT INTO syllabus_subject_qualitative (id, year, period, group_id, strengths, weaknesses, opportunities, threats) VALUES
(1, 2026, 1, 1, 'Participacion constante.', 'Requiere mayor cierre de retroalimentacion.', 'Integrar casos de contexto.', 'Carga academica concentrada.')
ON CONFLICT DO NOTHING;

INSERT INTO sdg (id, name) VALUES
(1, 'ODS 4 - Educacion de calidad'),
(2, 'ODS 12 - Produccion y consumo responsables')
ON CONFLICT DO NOTHING;

INSERT INTO environmental (id, year, period, group_id, strategy, sdg_id, description, obtained_results, support_resource, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 'Caso de sostenibilidad aplicado', 2, 'Actividad ficticia de analisis ambiental en aula.', 'Prototipos conceptuales y reflexion documentada.', 'Guia de trabajo demo', 70, 25, 5, 'evidencia-ambiental-demo.pdf')
ON CONFLICT DO NOTHING;

INSERT INTO pedagogical_strategy (id, code, name, description, theoretical_basis, typical_evidence) VALUES
(1, 'ABP', 'Aprendizaje basado en proyectos', 'Estrategia demo para resolver retos academicos.', 'Aprendizaje activo', 'Rubricas, entregables y actas'),
(2, 'AULA-INVERTIDA', 'Aula invertida', 'Estrategia demo de preparacion autonoma y sesion practica.', 'Aprendizaje activo', 'Guias y resultados')
ON CONFLICT DO NOTHING;

INSERT INTO pedagogical (id, year, period, group_id, strategy_id, goal, description, population, obtained_results, support_resource, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 1, 'Fortalecer aplicacion practica', 'Proyecto academico ficticio con rubrica de seguimiento.', 20, 'Mejora visible en entregables demo.', 'Rubrica demo', 75, 20, 5, 'evidencia-pedagogica-demo.pdf')
ON CONFLICT DO NOTHING;

INSERT INTO classroom_project (id, year, period, group_id, project, implementation, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 'Proyecto integrador demo', 'Implementacion ficticia en aula para seguimiento curricular.', 72, 23, 5, 'proyecto-aula-demo.pdf')
ON CONFLICT DO NOTHING;

INSERT INTO internationalization_strategy (id, code, name, description, typical_evidence) VALUES
(1, 'COIL-DEMO', 'Clase espejo demo', 'Actividad ficticia de internacionalizacion curricular.', 'Plan de clase y reflexion'),
(2, 'BIBLIO-DEMO', 'Bibliografia internacional demo', 'Uso ficticio de fuentes internacionales.', 'Syllabus actualizado')
ON CONFLICT DO NOTHING;

INSERT INTO internationalization (id, year, period, program_id, group_id, category_id, description, obtained_results, support_resource, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 1, 1, 'Sesion espejo ficticia para contraste academico.', 'Participacion y producto reflexivo demo.', 'Agenda de clase demo', 68, 27, 5, 'internacionalizacion-demo.pdf')
ON CONFLICT DO NOTHING;

INSERT INTO innovation_entrepreneurship (id, year, period, program_id, group_id, implemented, strategy, description, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 1, TRUE, 'Reto de innovacion demo', 'Actividad ficticia de ideacion y validacion temprana.', 64, 30, 6, 'innovacion-demo.pdf')
ON CONFLICT DO NOTHING;

INSERT INTO saber_pro_skill (id, name, description, test_type) VALUES
(1, 'Razonamiento cuantitativo demo', 'Competencia ficticia de seguimiento.', 'Genérica'),
(2, 'Competencia especifica demo', 'Competencia ficticia disciplinar.', 'Específica')
ON CONFLICT DO NOTHING;

INSERT INTO saber_pro (id, year, period, program_id, group_id, description, skill_id, implemented, competences, support_resource, high_result, medium_result, low_result, evidence) VALUES
(1, 2026, 1, 1, 1, 'Simulacro tipo Saber Pro con datos ficticios.', 1, TRUE, 'Interpretacion de resultados y toma de decisiones.', 'Cuadernillo demo', 60, 35, 5, 'saber-pro-demo.pdf')
ON CONFLICT DO NOTHING;

SELECT setval(pg_get_serial_sequence('processes', 'id'), COALESCE((SELECT MAX(id) FROM processes), 1), TRUE);
SELECT setval(pg_get_serial_sequence('headquarter', 'id'), COALESCE((SELECT MAX(id) FROM headquarter), 1), TRUE);
SELECT setval(pg_get_serial_sequence('department_type', 'id'), COALESCE((SELECT MAX(id) FROM department_type), 1), TRUE);
SELECT setval(pg_get_serial_sequence('formation_level', 'id'), COALESCE((SELECT MAX(id) FROM formation_level), 1), TRUE);
SELECT setval(pg_get_serial_sequence('modality', 'id'), COALESCE((SELECT MAX(id) FROM modality), 1), TRUE);
SELECT setval(pg_get_serial_sequence('academic_period', 'id'), COALESCE((SELECT MAX(id) FROM academic_period), 1), TRUE);
SELECT setval(pg_get_serial_sequence('roles', 'id'), COALESCE((SELECT MAX(id) FROM roles), 1), TRUE);
SELECT setval(pg_get_serial_sequence('users', 'id'), COALESCE((SELECT MAX(id) FROM users), 1), TRUE);
SELECT setval(pg_get_serial_sequence('department', 'id'), COALESCE((SELECT MAX(id) FROM department), 1), TRUE);
SELECT setval(pg_get_serial_sequence('programs', 'id'), COALESCE((SELECT MAX(id) FROM programs), 1), TRUE);
SELECT setval(pg_get_serial_sequence('study_plan', 'id'), COALESCE((SELECT MAX(id) FROM study_plan), 1), TRUE);
SELECT setval(pg_get_serial_sequence('curriculum_term', 'id'), COALESCE((SELECT MAX(id) FROM curriculum_term), 1), TRUE);
SELECT setval(pg_get_serial_sequence('areas', 'id'), COALESCE((SELECT MAX(id) FROM areas), 1), TRUE);
SELECT setval(pg_get_serial_sequence('subject', 'id'), COALESCE((SELECT MAX(id) FROM subject), 1), TRUE);
SELECT setval(pg_get_serial_sequence('cohort', 'id'), COALESCE((SELECT MAX(id) FROM cohort), 1), TRUE);
SELECT setval(pg_get_serial_sequence('cohort_term_offering', 'id'), COALESCE((SELECT MAX(id) FROM cohort_term_offering), 1), TRUE);
SELECT setval(pg_get_serial_sequence('subject_offering', 'id'), COALESCE((SELECT MAX(id) FROM subject_offering), 1), TRUE);
SELECT setval(pg_get_serial_sequence('assigned_roles', 'id'), COALESCE((SELECT MAX(id) FROM assigned_roles), 1), TRUE);
SELECT setval(pg_get_serial_sequence('groups', 'id'), COALESCE((SELECT MAX(id) FROM groups), 1), TRUE);
SELECT setval(pg_get_serial_sequence('enroll', 'id'), COALESCE((SELECT MAX(id) FROM enroll), 1), TRUE);
SELECT setval(pg_get_serial_sequence('student_program_enrollment', 'id'), COALESCE((SELECT MAX(id) FROM student_program_enrollment), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_question_bank', 'id'), COALESCE((SELECT MAX(id) FROM survey_question_bank), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_program_question_bank', 'id'), COALESCE((SELECT MAX(id) FROM survey_program_question_bank), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey', 'id'), COALESCE((SELECT MAX(id) FROM survey), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_aspect', 'id'), COALESCE((SELECT MAX(id) FROM survey_aspect), 1), TRUE);
SELECT setval(pg_get_serial_sequence('questions', 'id'), COALESCE((SELECT MAX(id) FROM questions), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_question_option', 'id'), COALESCE((SELECT MAX(id) FROM survey_question_option), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_result', 'id'), COALESCE((SELECT MAX(id) FROM survey_result), 1), TRUE);
SELECT setval(pg_get_serial_sequence('survey_analysis', 'id'), COALESCE((SELECT MAX(id) FROM survey_analysis), 1), TRUE);
SELECT setval(pg_get_serial_sequence('syllabus_weekly_tracking', 'id'), COALESCE((SELECT MAX(id) FROM syllabus_weekly_tracking), 1), TRUE);
SELECT setval(pg_get_serial_sequence('syllabus_subject_qualitative', 'id'), COALESCE((SELECT MAX(id) FROM syllabus_subject_qualitative), 1), TRUE);
SELECT setval(pg_get_serial_sequence('sdg', 'id'), COALESCE((SELECT MAX(id) FROM sdg), 1), TRUE);
SELECT setval(pg_get_serial_sequence('environmental', 'id'), COALESCE((SELECT MAX(id) FROM environmental), 1), TRUE);
SELECT setval(pg_get_serial_sequence('pedagogical_strategy', 'id'), COALESCE((SELECT MAX(id) FROM pedagogical_strategy), 1), TRUE);
SELECT setval(pg_get_serial_sequence('pedagogical', 'id'), COALESCE((SELECT MAX(id) FROM pedagogical), 1), TRUE);
SELECT setval(pg_get_serial_sequence('classroom_project', 'id'), COALESCE((SELECT MAX(id) FROM classroom_project), 1), TRUE);
SELECT setval(pg_get_serial_sequence('internationalization_strategy', 'id'), COALESCE((SELECT MAX(id) FROM internationalization_strategy), 1), TRUE);
SELECT setval(pg_get_serial_sequence('internationalization', 'id'), COALESCE((SELECT MAX(id) FROM internationalization), 1), TRUE);
SELECT setval(pg_get_serial_sequence('innovation_entrepreneurship', 'id'), COALESCE((SELECT MAX(id) FROM innovation_entrepreneurship), 1), TRUE);
SELECT setval(pg_get_serial_sequence('saber_pro_skill', 'id'), COALESCE((SELECT MAX(id) FROM saber_pro_skill), 1), TRUE);
SELECT setval(pg_get_serial_sequence('saber_pro', 'id'), COALESCE((SELECT MAX(id) FROM saber_pro), 1), TRUE);

COMMIT;
