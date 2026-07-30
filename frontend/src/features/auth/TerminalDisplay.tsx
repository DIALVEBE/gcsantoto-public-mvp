const ASCII_MARK = String.raw`        .----------------.
     .-'                  '-.
   .'      +--------+        '.
  /        |   GC   |          \
 ;         +--------+           ;
 |       [::::::::::::]         |
 ;       [::::::::::::]         ;
  \        +--------+          /
   '.        SANTOTO         .'
     '-.                .-'
        '--------------'`;

/**
 * Renders a lightweight terminal-style identity panel without JavaScript
 * animation loops or continuously redrawn graphics.
 */
export function TerminalDisplay() {
  return (
    <div className="absolute inset-0 grid place-items-center overflow-hidden bg-[#071425] px-12">
      <div aria-hidden="true" className="terminal-grid absolute inset-0" />
      <div aria-hidden="true" className="terminal-scanline absolute inset-x-0 h-px" />

      <div className="relative flex w-full max-w-4xl items-start justify-center gap-12 xl:gap-16">
        <pre aria-hidden="true" className="hidden shrink-0 font-mono text-[13px] leading-[1.18] text-[#5da9df]/80 xl:block">
          {ASCII_MARK}
        </pre>

        <div className="min-w-0 font-mono">
          <div className="mb-5 flex items-center gap-2 text-[11px] uppercase text-[#5da9df]/70">
            <span className="text-[#efb82d]">$</span>
            <span>gcSantoto</span>
            <span className="terminal-caret h-4 w-2 bg-[#efb82d]" aria-hidden="true" />
          </div>
          <p className="text-[clamp(2.25rem,4.4vw,4.75rem)] font-black leading-[0.96] text-[#eef7ff]">
            GESTIÓN
            <span className="mt-3 block text-[#9bc8e8]">CURRICULAR</span>
          </p>
          <div aria-hidden="true" className="mt-7 h-px w-full bg-[linear-gradient(90deg,#efb82d_0_12%,#327fb8_12_72%,transparent_72%)]" />
        </div>
      </div>
    </div>
  );
}
