import { CheckCircle2, ChevronDown, ChevronRight, Download, Loader2, RefreshCw, XCircle } from "lucide-react";
import { Fragment, useEffect, useMemo, useState } from "react";

import { downloadEvidenceForReview, listPendingEvidenceReviews, reviewEvidence } from "./evidence-review-api";
import type { EvidenceReviewItem, EvidenceReviewStatus } from "../../types/evidence-review";

type DecisionDraft = {
  item: EvidenceReviewItem;
  status: Exclude<EvidenceReviewStatus, "pending_review">;
  note: string;
} | null;

const MODULE_LABELS: Record<string, string> = {
  environmental: "Dimensión Ambiental",
  pedagogical: "Estrategias Pedagógicas",
  classroom_project: "Proyecto de aula",
  internationalization: "Internacionalización",
  saber_pro: "Saber Pro",
  innovation_entrepreneurship: "Innovación",
};

export function EvidenceReviewPage() {
  const [items, setItems] = useState<EvidenceReviewItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isWorking, setIsWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [decisionDraft, setDecisionDraft] = useState<DecisionDraft>(null);
  const [expandedEvidenceIds, setExpandedEvidenceIds] = useState<Set<number>>(() => new Set());

  async function loadItems(): Promise<void> {
    setIsLoading(true);
    setError(null);
    try {
      setItems(await listPendingEvidenceReviews());
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadItems();
  }, []);

  const pendingByTeacher = useMemo(() => {
    const counts = new Map<string, number>();
    for (const item of items) {
      counts.set(item.teacher_name, (counts.get(item.teacher_name) ?? 0) + 1);
    }
    return Array.from(counts.entries()).sort((left, right) => right[1] - left[1]);
  }, [items]);

  async function submitDecision(): Promise<void> {
    if (!decisionDraft) {
      return;
    }
    const note = decisionDraft.note.trim();
    if ((decisionDraft.status === "changes_requested" || decisionDraft.status === "rejected") && note.length < 5) {
      setError("La observación es obligatoria para solicitar cambios o rechazar una evidencia.");
      return;
    }
    setIsWorking(true);
    setError(null);
    setMessage(null);
    try {
      await reviewEvidence(decisionDraft.item.evidence_id, decisionDraft.status, note || null);
      setItems((current) => current.filter((item) => item.evidence_id !== decisionDraft.item.evidence_id));
      setDecisionDraft(null);
      setMessage("Revisión registrada. La evidencia aprobada ya puede alimentar dashboards y reportes.");
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  async function handleDownloadEvidence(item: EvidenceReviewItem): Promise<void> {
    setIsWorking(true);
    setError(null);
    setMessage(null);
    try {
      const file = await downloadEvidenceForReview(item.evidence_id);
      const url = window.URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename ?? item.original_filename;
      link.click();
      window.URL.revokeObjectURL(url);
      setMessage("Evidencia descargada correctamente.");
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsWorking(false);
    }
  }

  function toggleExpanded(evidenceId: number): void {
    setExpandedEvidenceIds((current) => {
      const next = new Set(current);
      if (next.has(evidenceId)) {
        next.delete(evidenceId);
      } else {
        next.add(evidenceId);
      }
      return next;
    });
  }

  return (
    <div className="space-y-5">
      <section className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">Pre revisión curricular</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-normal">Visto bueno de evidencias</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
            Valida las evidencias cargadas por docentes. Solo las aprobadas se integran en dashboards institucionales y
            reportes para roles superiores.
          </p>
        </div>
        <button className="secondary-button px-4" disabled={isLoading || isWorking} type="button" onClick={() => void loadItems()}>
          {isLoading ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <RefreshCw aria-hidden="true" className="h-4 w-4" />}
          Actualizar
        </button>
      </section>

      {error || message ? (
        <div className={`rounded-md border px-4 py-3 text-sm ${error ? "border-red-300 bg-red-50 text-red-900" : "border-emerald-300 bg-emerald-50 text-emerald-900"}`}>
          {error ?? message}
        </div>
      ) : null}

      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Pendientes por validar" value={items.length} />
        <MetricCard label="Docentes con pendientes" value={pendingByTeacher.length} />
        <MetricCard label="Cambios solicitados" value={items.filter((item) => item.review_status === "changes_requested").length} />
      </section>

      {pendingByTeacher.length ? (
        <section className="panel">
          <h2 className="panel-title">Carga pendiente por docente</h2>
          <div className="mt-4 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
            {pendingByTeacher.map(([teacher, count]) => (
              <div className="rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] px-3 py-2 text-sm" key={teacher}>
                <span className="font-semibold">{teacher}</span>
                <span className="float-right text-[var(--text-muted)]">{count}</span>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      <section className="panel">
        <h2 className="panel-title">Evidencias en pre revisión</h2>
        {isLoading ? (
          <div className="grid min-h-40 place-items-center text-sm text-[var(--text-muted)]">
            <Loader2 aria-hidden="true" className="h-7 w-7 animate-spin text-[var(--brand-accent)]" />
          </div>
        ) : items.length ? (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full border-separate border-spacing-0 text-left text-sm">
              <thead>
                <tr>
                  {["Módulo", "Docente", "Programa", "Entrega", "Archivo", "Estado", "Acción"].map((header) => (
                    <th className="border-b border-[var(--border-soft)] px-3 py-3 font-bold text-[var(--text-muted)]" key={header}>{header}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const isExpanded = expandedEvidenceIds.has(item.evidence_id);
                  return (
                    <Fragment key={item.evidence_id}>
                      <tr>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">{MODULE_LABELS[item.owner_type] ?? item.owner_type}</td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">{item.teacher_name}</td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">{item.program_name}</td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">
                          <p className="font-semibold">{item.subject_name ?? "Sin espacio"}</p>
                          <p className="mt-1 text-xs text-[var(--text-muted)]">{item.group_name ?? "Sin grupo"} · {item.year}-{item.period}</p>
                          <button className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[var(--brand-info)]" type="button" onClick={() => toggleExpanded(item.evidence_id)}>
                            {isExpanded ? <ChevronDown aria-hidden="true" className="h-3.5 w-3.5" /> : <ChevronRight aria-hidden="true" className="h-3.5 w-3.5" />}
                            {isExpanded ? "Ocultar detalle" : "Ver detalle"}
                          </button>
                        </td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">
                          <p className="font-semibold">{item.original_filename}</p>
                          <button className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-[var(--brand-info)]" disabled={isWorking} type="button" onClick={() => void handleDownloadEvidence(item)}>
                            <Download aria-hidden="true" className="h-3.5 w-3.5" />
                            Descargar evidencia
                          </button>
                        </td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">{reviewStatusLabel(item.review_status)}</td>
                        <td className="border-b border-[var(--border-soft)] px-3 py-3">
                          <div className="flex flex-wrap gap-2">
                            <button className="primary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setDecisionDraft({ item, status: "approved", note: "" })}>
                              <CheckCircle2 aria-hidden="true" className="h-4 w-4" />
                              Aprobar
                            </button>
                            <button className="secondary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setDecisionDraft({ item, status: "changes_requested", note: item.review_note ?? "" })}>
                              Pedir cambios
                            </button>
                            <button className="secondary-button min-h-10 px-3" disabled={isWorking} type="button" onClick={() => setDecisionDraft({ item, status: "rejected", note: item.review_note ?? "" })}>
                              <XCircle aria-hidden="true" className="h-4 w-4" />
                              Rechazar
                            </button>
                          </div>
                        </td>
                      </tr>
                      {isExpanded ? (
                        <tr key={`${item.evidence_id}-detail`}>
                          <td className="border-b border-[var(--border-soft)] bg-[var(--surface-muted)] px-3 py-4" colSpan={7}>
                            <div className="grid gap-4 lg:grid-cols-[minmax(14rem,0.6fr)_1fr]">
                              <div>
                                <p className="text-xs font-semibold uppercase text-[var(--text-muted)]">Resumen de entrega</p>
                                <p className="mt-2 text-sm leading-6">{item.record_description ?? "Sin descripción registrada"}</p>
                                {item.review_note ? <p className="mt-2 text-xs text-[var(--text-muted)]">Observación previa: {item.review_note}</p> : null}
                              </div>
                              <RecordPayload payload={item.record_payload} />
                            </div>
                          </td>
                        </tr>
                      ) : null}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-4 rounded-md border border-dashed border-[var(--border-strong)] bg-[var(--surface-muted)] px-4 py-8 text-center text-sm text-[var(--text-muted)]">
            No tienes evidencias pendientes por validar en tu alcance curricular.
          </p>
        )}
      </section>

      {decisionDraft ? (
        <div className="fixed inset-0 z-50 grid place-items-center bg-black/45 px-4">
          <section className="w-full max-w-xl rounded-lg border border-[var(--border-soft)] bg-[var(--surface)] p-5 shadow-2xl">
            <h2 className="panel-title">{reviewStatusLabel(decisionDraft.status)}</h2>
            <p className="mt-2 text-sm text-[var(--text-muted)]">{decisionDraft.item.original_filename}</p>
            <label className="mt-4 block">
              <span className="form-label">Observación{decisionDraft.status === "approved" ? "" : " *"}</span>
              <textarea
                className="form-input min-h-32 resize-y"
                placeholder="Escribe una observación clara para el docente."
                value={decisionDraft.note}
                onChange={(event) => setDecisionDraft({ ...decisionDraft, note: event.target.value })}
              />
            </label>
            <div className="mt-5 flex flex-wrap justify-end gap-2">
              <button className="secondary-button px-4" disabled={isWorking} type="button" onClick={() => setDecisionDraft(null)}>
                Cancelar
              </button>
              <button className="primary-button px-5" disabled={isWorking} type="button" onClick={() => void submitDecision()}>
                {isWorking ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <CheckCircle2 aria-hidden="true" className="h-4 w-4" />}
                Confirmar
              </button>
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: number }) {
  return (
    <article className="panel">
      <p className="text-sm font-medium text-[var(--text-muted)]">{label}</p>
      <p className="mt-3 text-2xl font-semibold">{value}</p>
    </article>
  );
}

function RecordPayload({ payload }: { payload?: Record<string, string | number | boolean | null> | null }) {
  const entries = Object.entries(payload ?? {}).filter(([, value]) => value !== null && value !== "");
  if (!entries.length) {
    return null;
  }
  return (
    <dl className="mt-3 grid gap-2 rounded-md border border-[var(--border-soft)] bg-[var(--surface-muted)] p-3 text-xs">
      {entries.map(([key, value]) => (
        <div className="grid gap-1" key={key}>
          <dt className="font-semibold capitalize text-[var(--text-muted)]">{key.replace(/_/g, " ")}</dt>
          <dd className="whitespace-pre-wrap leading-5 text-[var(--text-primary)]">{formatPayloadValue(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function formatPayloadValue(value: string | number | boolean | null): string {
  if (typeof value === "boolean") {
    return value ? "Sí" : "No";
  }
  return value === null ? "" : String(value);
}

function reviewStatusLabel(status: EvidenceReviewStatus): string {
  const labels: Record<EvidenceReviewStatus, string> = {
    pending_review: "Pendiente de visto bueno",
    changes_requested: "Cambios solicitados",
    rejected: "Rechazada",
    approved: "Aprobada",
  };
  return labels[status];
}

function readError(error: unknown): string {
  return error instanceof Error ? error.message : "No fue posible completar la acción.";
}
