import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Download,
  FileText,
  ShieldCheck,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useState } from "react";

import { authenticatedDownload } from "../../lib/api-client";
import type { AuthSession } from "../../types/auth";

export type DashboardModuleView =
  | "syllabus"
  | "environmental"
  | "pedagogical"
  | "internationalization"
  | "saber-pro"
  | "innovation"
  | "sea";

export type DashboardModuleLink = {
  label: string;
  view: DashboardModuleView;
  icon: LucideIcon;
};

type DashboardHomeProps = {
  session: AuthSession;
  modules: DashboardModuleLink[];
  onNavigate: (view: DashboardModuleView) => void;
};

const visibleMilestones = [
  "Autenticacion local con roles academicos",
  "Registro y consulta de evidencias curriculares",
  "Exportacion de informes por modulo",
  "Seed publico con datos ficticios",
];

export function DashboardHome({ session, modules, onNavigate }: DashboardHomeProps) {
  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const primaryRole = session.user.roles[0]?.name ?? "Sin rol";
  const publicModules = modules.filter((module) => module.view !== "sea");

  async function handlePdfDownload(): Promise<void> {
    setIsDownloading(true);
    setDownloadError(null);
    try {
      const file = await authenticatedDownload("/reports/demo-pdf");
      const url = URL.createObjectURL(file.blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename ?? "gcsantoto-avance-mvp.pdf";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setDownloadError(error instanceof Error ? error.message : "No fue posible generar el PDF.");
    } finally {
      setIsDownloading(false);
    }
  }

  return (
    <div className="space-y-5">
      <section className="panel">
        <div className="grid gap-5 lg:grid-cols-[1fr_auto] lg:items-center">
          <div>
            <p className="text-sm font-semibold text-[var(--text-muted)]">Version publica MVP</p>
            <h2 className="mt-1 text-xl font-semibold">Seguimiento curricular con alcance demostrable</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
              Esta edicion conserva los flujos academicos principales, datos de demostracion y generacion de PDF.
              Los modulos sensibles o incompletos se dejan fuera del alcance publico.
            </p>
          </div>
          <button className="primary-button px-4" disabled={isDownloading} type="button" onClick={handlePdfDownload}>
            <Download aria-hidden="true" className="h-4 w-4" />
            {isDownloading ? "Generando PDF" : "Descargar avance PDF"}
          </button>
        </div>
        {downloadError ? (
          <p className="mt-4 rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-700">{downloadError}</p>
        ) : null}
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard icon={BarChart3} label="Modulos activos" value={String(publicModules.length)} />
        <MetricCard icon={ShieldCheck} label="Datos publicos" value="Demo" />
        <MetricCard icon={FileText} label="Salida PDF" value="Activa" />
      </section>

      <section className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="panel">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="panel-title">Modulos disponibles</h2>
              <p className="mt-1 text-sm text-[var(--text-muted)]">Accesos visibles para el rol activo: {primaryRole}</p>
            </div>
            <span className="status-pill">MVP</span>
          </div>
          <div className="mt-5 grid gap-3 md:grid-cols-2">
            {publicModules.map((module) => {
              const Icon = module.icon;
              return (
                <button
                  className="rounded-md border border-[var(--border-soft)] bg-[var(--surface)] p-4 text-left transition hover:border-[var(--brand-info)] hover:shadow-sm"
                  key={module.view}
                  type="button"
                  onClick={() => onNavigate(module.view)}
                >
                  <div className="flex items-center justify-between gap-3">
                    <span className="inline-flex h-9 w-9 items-center justify-center rounded-md bg-[var(--surface-muted)]">
                      <Icon aria-hidden="true" className="h-4 w-4 text-[var(--brand-info)]" />
                    </span>
                    <ArrowRight aria-hidden="true" className="h-4 w-4 text-[var(--text-muted)]" />
                  </div>
                  <h3 className="mt-3 font-semibold">{module.label}</h3>
                  <p className="mt-1 text-sm leading-6 text-[var(--text-muted)]">
                    Consulta registros, evidencias y reportes del modulo.
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        <div className="panel">
          <h2 className="panel-title">Avance incluido</h2>
          <div className="mt-4 space-y-3">
            {visibleMilestones.map((milestone) => (
              <div className="flex items-start gap-3" key={milestone}>
                <CheckCircle2 aria-hidden="true" className="mt-0.5 h-4 w-4 text-[var(--brand-accent)]" />
                <p className="text-sm leading-6 text-[var(--text-muted)]">{milestone}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

function MetricCard({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  return (
    <div className="panel">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-[var(--text-muted)]">{label}</p>
          <p className="mt-1 text-2xl font-semibold">{value}</p>
        </div>
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-md bg-[var(--surface-muted)]">
          <Icon aria-hidden="true" className="h-5 w-5 text-[var(--brand-info)]" />
        </span>
      </div>
    </div>
  );
}
