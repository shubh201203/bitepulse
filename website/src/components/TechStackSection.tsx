import { Cpu } from 'lucide-react';
import { TECH_STACK } from '../data/bitepulseData';

export function TechStackSection() {
  return (
    <section id="stack" className="py-20 lg:py-24 bg-[#050811] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-12">
          <div className="space-y-2 max-w-2xl">
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              08 / Engineering & Analytics Stack
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Production Tooling Across Data Engineering & BI.
            </h2>
          </div>
          <span className="inline-flex items-center gap-2 text-xs font-mono text-slate-300 bg-slate-900 border border-slate-800 px-3 py-2 rounded-lg">
            <Cpu className="h-3.5 w-3.5 text-teal-400" />
            End-to-End Local & Cloud-Ready Stack
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {TECH_STACK.map((item) => (
            <div
              key={item.name}
              className="rounded-2xl border border-slate-800/90 bg-[#090E1A] p-5 hover:border-teal-500/40 transition-colors"
            >
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-base font-bold text-white">{item.name}</h3>
                <span className="text-[11px] font-mono text-teal-300 bg-teal-500/10 border border-teal-500/20 px-2 py-0.5 rounded">
                  {item.role}
                </span>
              </div>
              <p className="text-sm text-slate-400 leading-relaxed">{item.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
