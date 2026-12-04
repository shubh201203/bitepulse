import { useState } from 'react';
import { ArrowRight, CheckCircle2, Layers } from 'lucide-react';
import { ARCHITECTURE_STAGES } from '../data/bitepulseData';

export function ArchitectureSection() {
  const [selectedId, setSelectedId] = useState<string>(ARCHITECTURE_STAGES[0].id);
  const selected = ARCHITECTURE_STAGES.find((s) => s.id === selectedId) ?? ARCHITECTURE_STAGES[0];

  return (
    <section id="architecture" className="py-20 lg:py-24 bg-[#070B16] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="max-w-3xl space-y-2 mb-12">
          <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
            07 / End-to-End Pipeline Architecture
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
            From Deterministic Event Streams to 13-Relationship Star Schema.
          </h2>
          <p className="text-sm sm:text-base text-slate-400">
            Select any layer along the BitePulse pipeline to inspect its exact repository artifacts and technical guarantees.
          </p>
        </div>

        {/* Interactive 8-Node Pipeline Diagram */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-8">
          {ARCHITECTURE_STAGES.map((stage, idx) => {
            const active = stage.id === selected.id;
            return (
              <button
                key={stage.id}
                type="button"
                onClick={() => setSelectedId(stage.id)}
                className={`relative text-left rounded-xl border p-4 transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400 ${
                  active
                    ? 'border-teal-400 bg-teal-500/10 shadow-md shadow-teal-500/10'
                    : 'border-slate-800 bg-[#0B1120] hover:border-slate-700 hover:bg-slate-900/60'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span
                    className={`font-mono text-xs px-2 py-0.5 rounded ${
                      active ? 'bg-teal-500 text-slate-950 font-bold' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    Stage {stage.step}
                  </span>
                  {idx < ARCHITECTURE_STAGES.length - 1 && (
                    <ArrowRight className="h-3.5 w-3.5 text-slate-600 hidden lg:block" />
                  )}
                </div>
                <div className="font-semibold text-sm text-white">{stage.title}</div>
                <div className="text-xs text-slate-400 mt-0.5">{stage.subtitle}</div>
              </button>
            );
          })}
        </div>

        {/* Selected Stage Inspector Card */}
        <div className="rounded-2xl border border-slate-800 bg-[#090E1A] p-6 sm:p-8 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          <div className="lg:col-span-8 space-y-3">
            <div className="inline-flex items-center gap-2 text-xs font-mono text-teal-400">
              <Layers className="h-4 w-4" />
              Stage {selected.step} • {selected.artifactPath}
            </div>
            <h3 className="text-xl sm:text-2xl font-bold text-white">
              {selected.title} — {selected.subtitle}
            </h3>
            <p className="text-sm text-slate-300 leading-relaxed">{selected.details}</p>
          </div>
          <div className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2.5">
            <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400">Verified Guarantees</div>
            {selected.metrics.map((m) => (
              <div key={m} className="flex items-center gap-2 text-xs text-slate-200 font-mono">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-400 shrink-0" />
                <span>{m}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
