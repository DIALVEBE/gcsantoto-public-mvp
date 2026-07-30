import { CheckCircle2, Edit3, Loader2, RefreshCw, X } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import { listMyTeacherSubmissions, updateMyTeacherSubmission } from "./teacher-submissions-api";
import type { TeacherSubmission, TeacherSubmissionStatus, TeacherSubmissionUpdate } from "../../types/teacher-submissions";

type EditForm = {
  strategy: string;
  goal: string;
  description: string;
  obtained_results: string;
  support_resource: string;
  competences: string;
  evidence: string;
  high_result: string;
  medium_result: string;
  low_result: string;
};

type EditDraft = {
  submission: TeacherSubmission;
  form: EditForm;
} | null;

const MODULE_LABELS: Record<string, string> = {
  environmental: "Dimensión Ambiental",
  pedagogical: "Estrategias Pedagógicas",
  internationalization: "Internacionalización",
  saber_pro: "Saber Pro",
  innovation_entrepreneurship: "Innovación",
};

export function TeacherSubmissionsPage() {
  const [submissions, setSubmissions] = useState<TeacherSubmission[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState<EditDraft>(null);

  async function loadSubmissions(): Promise<void> {
    setIsLoading(true);
    setError(null);
    try {
      setSubmissions(await listMyTeacherSubmissions());
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadSubmissions();
  }, []);

  const statusCounts = useMemo(() => {
    const counts: Record<TeacherSubmissionStatus, number> = {
      without_evidence: 0,
      pending_review: 0,
      changes_requested: 0,
      rejected: 0,
      approved: 0,
    };
    submissions.forEach((submission) => {
      counts[submission.review_summary.overall_status] += 1;
    });
    return counts;
  }, [submissions]);

  async function handleSaveEdit(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (!editDraft) {
      return;
    }
    setIsWorking(true);
    setError(null);
    setMessage(null);
    try {
      await updateMyTeacherSubmission(
        editDraft.submission.owner_type,
        editDraft.submission.owner_id,
        buildUpdatePayload(editDraft.submission, editDraft.form),
      );
      setEditDraft(null);
      setMessage("Entrega actualizada. La edición quedó registrada en la trazabilidad.");
      await loadSubmissions();
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Seguimiento docente</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">Mis entregas</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Consulta tus registros cargados, el estado de visto bueno curricular, la fecha de carga y la trazabilidad de
            ediciones realizadas.
          </p>
        </div>
        <button className="secondary-button px-4" disabled={isLoading || isWorking} type="button" onClick={() => void loadSubmissions()}>
          {isLoading ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <RefreshCw aria-hidden="true" className="h-4 w-4" />}
          Actualizar
        </button>
      </section>

      {error || message ? (
        <div className={`rounded-md border px-4 py-3 text-sm ${error ? "border-red-300 bg-red-50 text-red-900" : "border-emerald-300 bg-emerald-50 text-emerald-900"}`}>
          {error ?? message}
        </div>
      ) : null}

      <section className="grid gap-4 md:grid-cols-5">
        <MetricCard label="Aprobadas" value={statusCounts.approved} />
        <MetricCard label="Pendientes" value={statusCounts.pending_review} />
        <MetricCard label="Para cambio" value={statusCounts.changes_requested} />
        <MetricCard label="Rechazadas" value={statusCounts.rejected} />
        <MetricCard label="Sin evidencia" value={statusCounts.without_evidence} />
      </section>

      <section className="panel">
        <h2 className="panel-title">Registros cargados</h2>
        {isLoading ? (
          <div className="grid min-h-40 place-items-center">
            <Loader2 aria-hidden="true" className="h-7 w-7 animate-spin text-[var(--brand-accent)]" />
          </div>
        ) : submissions.length ? (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full border-separate border-spacing-0 text-left text-sm">
              <thead>
                <tr>
                  {["Módulo", "Registro", "Estado", "Fecha carga", "Última edición", "Qué editó", "Acción"].map((header) => (
                    <th className="border-b border-[var(--border-soft)] px-3 py-3 font-bold text-[var(--text-muted)]" key={header}>{header}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {submissions.map((submission) => (
                  <tr key={`${submission.owner_type}-${submission.owner_id}`}>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">{MODULE_LABELS[submission.owner_type] ?? submission.owner_type}</td>
                    <td className="max-w-sm border-b border-[var(--border-soft)] px-3 py-3">
                      <p className="font-semibold">{submission.subject_name ?? "Sin espacio"} · {submission.group_name ?? "Sin grupo"}</p>
                      <p className="mt-1 text-xs text-[var(--text-muted)]">{submission.program_name} · {submission.year}-{submission.period}</p>
                      <p className="mt-2 line-clamp-2 text-xs">{submission.description ?? submission.title}</p>
                    </td>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">{statusLabel(submission.review_summary.overall_status)}</td>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">{formatDateTime(submission.created_at)}</td>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">{formatDateTime(submission.updated_at)}</td>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">{formatChange(submission)}</td>
                    <td className="border-b border-[var(--border-soft)] px-3 py-3">
                      <button className="secondary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setEditDraft({ submission, form: toEditForm(submission) })}>
                        <Edit3 aria-hidden="true" className="h-4 w-4" />
                        Editar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-4 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-8 text-center text-sm text-[var(--text-muted)]">
            Todavía no tienes entregas registradas en los módulos curriculares.
          </p>
        )}
      </section>

      {editDraft ? (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/45 px-4">
          <section className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-lg border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="panel-title">Editar entrega</h2>
                <p className="mt-1 text-sm text-[var(--text-muted)]">{MODULE_LABELS[editDraft.submission.owner_type] ?? editDraft.submission.owner_type}</p>
              </div>
              <button className="icon-button" type="button" aria-label="Cerrar" onClick={() => setEditDraft(null)}>
                <X aria-hidden="true" className="h-4 w-4" />
              </button>
            </div>
            <form className="mt-5 grid gap-4" onSubmit={handleSaveEdit}>
              {editDraft.submission.owner_type === "environmental" || editDraft.submission.owner_type === "innovation_entrepreneurship" ? (
                <FormInput label="Estrategia" value={editDraft.form.strategy} onChange={(value) => patchEditForm(setEditDraft, { strategy: value })} />
              ) : null}
              {editDraft.submission.owner_type === "pedagogical" ? (
                <FormInput label="Objetivo" value={editDraft.form.goal} onChange={(value) => patchEditForm(setEditDraft, { goal: value })} />
              ) : null}
              <FormTextarea label="Descripción" value={editDraft.form.description} onChange={(value) => patchEditForm(setEditDraft, { description: value })} />
              {editDraft.submission.owner_type === "saber_pro" ? (
                <FormTextarea label="Competencias" value={editDraft.form.competences} onChange={(value) => patchEditForm(setEditDraft, { competences: value })} />
              ) : null}
              {editDraft.submission.owner_type !== "innovation_entrepreneurship" && editDraft.submission.owner_type !== "saber_pro" ? (
                <FormTextarea label="Resultados obtenidos" value={editDraft.form.obtained_results} onChange={(value) => patchEditForm(setEditDraft, { obtained_results: value })} />
              ) : null}
              {editDraft.submission.owner_type !== "innovation_entrepreneurship" ? (
                <FormTextarea label="Recurso de soporte" value={editDraft.form.support_resource} onChange={(value) => patchEditForm(setEditDraft, { support_resource: value })} />
              ) : null}
              <FormTextarea label="Evidencia textual" value={editDraft.form.evidence} onChange={(value) => patchEditForm(setEditDraft, { evidence: value })} />
              <div className="grid gap-4 md:grid-cols-3">
                <FormInput label="Alto %" type="number" value={editDraft.form.high_result} onChange={(value) => patchEditForm(setEditDraft, { high_result: value })} />
                <FormInput label="Medio %" type="number" value={editDraft.form.medium_result} onChange={(value) => patchEditForm(setEditDraft, { medium_result: value })} />
                <FormInput label="Bajo %" type="number" value={editDraft.form.low_result} onChange={(value) => patchEditForm(setEditDraft, { low_result: value })} />
              </div>
              <div className="flex flex-wrap justify-end gap-2">
                <button className="secondary-button px-4" disabled={isWorking} type="button" onClick={() => setEditDraft(null)}>Cancelar</button>
                <button className="primary-button px-5" disabled={isWorking} type="submit">
                  {isWorking ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <CheckCircle2 aria-hidden="true" className="h-4 w-4" />}
                  Guardar cambios
                </button>
              </div>
            </form>
          </section>
        </div>
      ) : null}
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: number }) {
  return <article className="panel"><p className="text-sm font-medium text-[var(--text-muted)]">{label}</p><p className="mt-3 text-2xl font-semibold">{value}</p></article>;
}

function FormInput({ label, value, onChange, type = "text" }: { label: string; value: string; onChange: (value: string) => void; type?: string }) {
  return <label className="block"><span className="form-label">{label}</span><input className="form-input" min={type === "number" ? 0 : undefined} max={type === "number" ? 100 : undefined} type={type} value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

function FormTextarea({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="block"><span className="form-label">{label}</span><textarea className="form-input min-h-28 resize-y" value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

function toEditForm(submission: TeacherSubmission): EditForm {
  return {
    strategy: submission.title ?? "",
    goal: submission.goal ?? "",
    description: submission.description ?? "",
    obtained_results: submission.obtained_results ?? "",
    support_resource: submission.support_resource ?? "",
    competences: submission.competences ?? "",
    evidence: submission.evidence ?? "",
    high_result: String(submission.high_result ?? 0),
    medium_result: String(submission.medium_result ?? 0),
    low_result: String(submission.low_result ?? 0),
  };
}

function buildUpdatePayload(submission: TeacherSubmission, form: EditForm): TeacherSubmissionUpdate {
  const payload: TeacherSubmissionUpdate = {
    description: form.description,
    evidence: form.evidence,
    high_result: Number(form.high_result),
    medium_result: Number(form.medium_result),
    low_result: Number(form.low_result),
  };
  if (submission.owner_type === "environmental" || submission.owner_type === "innovation_entrepreneurship") {
    payload.strategy = form.strategy;
  }
  if (submission.owner_type === "pedagogical") {
    payload.goal = form.goal;
  }
  if (submission.owner_type === "saber_pro") {
    payload.competences = form.competences;
  }
  if (submission.owner_type !== "innovation_entrepreneurship" && submission.owner_type !== "saber_pro") {
    payload.obtained_results = form.obtained_results;
  }
  if (submission.owner_type !== "innovation_entrepreneurship") {
    payload.support_resource = form.support_resource;
  }
  return payload;
}

function patchEditForm(setEditDraft: (next: EditDraft | ((current: EditDraft) => EditDraft)) => void, patch: Partial<EditForm>): void {
  setEditDraft((current) => current ? { ...current, form: { ...current.form, ...patch } } : current);
}

function statusLabel(status: TeacherSubmissionStatus): string {
  const labels: Record<TeacherSubmissionStatus, string> = {
    without_evidence: "Sin evidencia",
    pending_review: "Pendiente de visto bueno",
    changes_requested: "Para cambio",
    rejected: "Rechazada",
    approved: "Aprobada",
  };
  return labels[status];
}

function formatChange(submission: TeacherSubmission): string {
  if (!submission.latest_change) {
    return "Sin ediciones registradas";
  }
  const fields = submission.latest_change.changed_fields.map((field) => field.replace(/_/g, " ")).join(", ");
  return `${fields} · ${formatDateTime(submission.latest_change.changed_at)}`;
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("es-CO", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

function readError(error: unknown): string {
  return error instanceof Error ? error.message : "No fue posible completar la acción.";
}
