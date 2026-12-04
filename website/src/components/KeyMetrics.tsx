import { useEffect, useRef, useState } from 'react';
import { motion, useInView } from 'framer-motion';
import { KEY_METRICS, type KpiMetric } from '../data/bitepulseData';

function AnimatedCounter({ metric, inView }: { metric: KpiMetric; inView: boolean }) {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    if (!inView) return;
    let rafId = 0;
    const duration = 1100;
    const start = performance.now();

    const step = (now: number) => {
      const progress = Math.min((now - start) / duration, 1);
      // Smooth easeOutCubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplayValue(metric.targetValue * eased);
      if (progress < 1) {
        rafId = requestAnimationFrame(step);
      } else {
        setDisplayValue(metric.targetValue);
      }
    };

    rafId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafId);
  }, [inView, metric.targetValue]);

  const formatted =
    metric.decimals > 0
      ? displayValue.toFixed(metric.decimals)
      : Math.round(displayValue).toLocaleString('en-US');

  return (
    <span className="tabular-nums">
      {metric.prefix ?? ''}
      {formatted}
      {metric.suffix ?? ''}
    </span>
  );
}

export function KeyMetrics() {
  const ref = useRef<HTMLDivElement | null>(null);
  const inView = useInView(ref, { once: true, amount: 0.2 });

  return (
    <section id="metrics" className="py-20 lg:py-24 bg-[#050811] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8" ref={ref}>
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-12">
          <div className="space-y-2 max-w-2xl">
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              02 / Validated 2025 Platform Scale
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Eight Verified Metrics Reconciled Across SQL & DAX.
            </h2>
          </div>
          <p className="text-xs font-mono text-slate-400 bg-slate-900/70 border border-slate-800 px-3 py-2 rounded-lg">
            Source: analytics schema (1,612,787 total rows)
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {KEY_METRICS.map((metric, idx) => {
            const accentColor =
              metric.accent === 'teal'
                ? 'text-teal-300'
                : metric.accent === 'emerald'
                  ? 'text-emerald-300'
                  : metric.accent === 'amber'
                    ? 'text-amber-300'
                    : 'text-white';

            return (
              <motion.div
                key={metric.id}
                initial={{ opacity: 0, y: 14 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.15 }}
                transition={{ duration: 0.35, delay: idx * 0.04 }}
                className="group rounded-2xl border border-slate-800/90 bg-[#090E1A] p-6 hover:border-teal-500/40 transition-all"
              >
                <div className="text-xs font-medium uppercase tracking-wider text-slate-400 mb-3">
                  {metric.label}
                </div>
                <div className={`text-3xl sm:text-4xl font-extrabold tracking-tight mb-2 ${accentColor}`}>
                  <AnimatedCounter metric={metric} inView={inView} />
                </div>
                <div className="text-xs text-slate-400">{metric.sublabel}</div>
              </motion.div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
