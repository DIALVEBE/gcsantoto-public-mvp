import { ClipboardList, FileText, Lock, Settings } from "lucide-react";

import type { AuthSession } from "../../types/auth";

type SeaPageProps = {
  session: AuthSession;
};

const plannedItems = [
  "Captura de momentos de ingreso, permanencia y egreso",
  "Banco de preguntas para pruebas SEA",
  "Carga y validacion de evidencias",
  "Reportes institucionales consolidados",
];

export function SeaPage({ session }: SeaPageProps) {
  const primaryRole = session.user.roles[0]?.name ?? "Sin rol";

  return (
    <div className="space-y-5">
      <section className="panel">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-sm font-semibold text-[var(--text-muted)]">Modulo en desarrollo</p>
            <h2 className="mt-1 text-xl font-semibold">Ruta SEA</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-[var(--text-muted)]">
              La version publica muestra el alcance previsto del modulo SEA sin habilitar captura, pruebas ni reportes
              operativos. Rol activo: {primaryRole}.
            </p>
          </div>
          <span className="inline-flex items-center gap-2 rounded-md border border-[var(--border-soft)] px-3 py-2 text-sm font-medium text-[var(--text-muted)]">
            <Lock aria-hidden="true" className="h-4 w-4" />
            No funcional en MVP publico
          </span>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {plannedItems.map((item, index) => {
          const Icon = [ClipboardList, FileText, Settings, Lock][index] ?? ClipboardList;
          return (
            <div className="panel" key={item}>
              <Icon aria-hidden="true" className="h-5 w-5 text-[var(--brand-info)]" />
              <p className="mt-3 text-sm leading-6 text-[var(--text-muted)]">{item}</p>
            </div>
          );
        })}
      </section>
    </div>
  );
}
