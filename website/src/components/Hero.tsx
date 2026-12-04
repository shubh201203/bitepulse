import { motion } from 'framer-motion';
import { ArrowRight, Layers, ShieldCheck, Sparkles, Database } from 'lucide-react';
import { MONTHLY_PERFORMANCE } from '../data/bitepulseData';

export function Hero() {
  const miniBars = MONTHLY_PERFORMANCE.slice(-8);
  const maxGmv = Math.max(...miniBars.map((d) => d.deliveredGmvM));

  return (
    <section
      id="top"
      className="relative pt-28 pb-20 lg:pt-36 lg:pb-28 overflow-hidden analytics-grid border-b border-slate-800/70"
    >
      {/* Subtle radial glow — restrained SaaS palette */}
      <div
        className="pointer-events-none absolute -top-24 left-1/2 -translate-x-1/2 h-[420px] w-[760px] rounded-full bg-teal-500/10 blur-[130px]"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute bottom-0 right-0 h-[280px] w-[420px] rounded-full bg-sky-500/5 blur-[120px]"
        aria-hidden="true"
      />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-10 items-center">
          {/* Left editorial headline */}
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55 }}
            className="lg:col-span-6 space-y-6"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3.5 py-1.5 text-xs font-medium text-teal-300">
              <Sparkles className="h-3.5 w-3.5" />
              <span>2025 Full-Year Food Delivery Intelligence • 119/119 Tests Passing</span>
            </div>

            <div className="space-y-3">
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-teal-400">
                Understand Every Order. Discover Every Insight.
              </p>
              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.08]">
                Product Analytics Built for{' '}
                <span className="text-transparent bg-clip-text bg-gradient-to-r from-teal-300 via-teal-400 to-emerald-300">
                  Order-to-Delivery
                </span>{' '}
                Precision.
              </h1>
            </div>

            <p className="text-base sm:text-lg text-slate-300/90 leading-relaxed max-w-2xl">
              BitePulse unifies <span className="text-white font-medium">1.61M clickstream and transaction records</span>{' '}
              across a PostgreSQL star-schema warehouse, validated SQL serving views, 70+ DAX measures, and six Power BI
              dashboards—from sequential conversion funnels to statistically rigorous A/B testing.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <a
                href="#dashboards"
                className="inline-flex items-center gap-2 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold px-6 py-3.5 text-sm shadow-lg shadow-teal-500/20 transition-all"
              >
                Explore Dashboards
                <ArrowRight className="h-4 w-4" />
              </a>
              <a
                href="#architecture"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/70 hover:bg-slate-800 hover:border-slate-600 text-slate-100 font-semibold px-6 py-3.5 text-sm transition-all"
              >
                <Layers className="h-4 w-4 text-teal-400" />
                Explore Architecture
              </a>
            </div>

            <div className="pt-4 flex flex-wrap items-center gap-6 text-xs text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <Database className="h-3.5 w-3.5 text-teal-400" />
                PostgreSQL 18.6 Warehouse
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
                100% SQL-to-DAX Reconciled
              </span>
              <span className="font-mono text-slate-400">Deterministic Seed = 42</span>
            </div>
          </motion.div>

          {/* Right live analytics workspace preview */}
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, delay: 0.1 }}
            className="lg:col-span-6"
          >
            <div className="relative rounded-2xl border border-slate-800 bg-[#090E1A]/90 p-4 sm:p-5 shadow-2xl shadow-black/60 backdrop-blur-md">
              {/* Window chrome */}
              <div className="flex items-center justify-between gap-2 pb-3 mb-4 border-b border-slate-800/90">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="h-2.5 w-2.5 rounded-full bg-slate-700 shrink-0" />
                  <span className="h-2.5 w-2.5 rounded-full bg-slate-700 shrink-0" />
                  <span className="h-2.5 w-2.5 rounded-full bg-teal-500/70 shrink-0" />
                  <span className="ml-1.5 text-xs font-mono text-slate-400 truncate">
                    BitePulse_Analytics.pbip • PostgreSQL Live
                  </span>
                </div>
                <span className="text-[11px] font-mono text-teal-400 bg-teal-500/10 border border-teal-500/20 px-2 py-0.5 rounded whitespace-nowrap shrink-0">
                  2025 FY
                </span>
              </div>

              {/* Actual Executive Dashboard Snapshot (solid high-contrast footer bar below image) */}
              <a
                href="#dashboards"
                className="group block overflow-hidden rounded-xl border border-slate-800 bg-slate-950"
              >
                <div className="overflow-hidden">
                  <img
                    src="/screenshots/page-1-executive-overview.jpg"
                    alt="BitePulse Executive Overview Power BI Dashboard"
                    className="w-full h-auto object-cover transition-transform duration-500 group-hover:scale-[1.015]"
                  />
                </div>
                <div className="bg-[#070B16] border-t border-slate-800 px-4 py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-xs font-mono text-teal-400">Page 1 of 6 • Executive Overview</p>
                    <p className="text-sm font-semibold text-white truncate">50,000 Orders • ₹30.52M Delivered GMV</p>
                  </div>
                  <span className="text-xs font-semibold text-teal-300 whitespace-nowrap shrink-0 group-hover:translate-x-0.5 transition-transform">
                    View all 6 pages →
                  </span>
                </div>
              </a>

              {/* Live telemetry micro-bar widget */}
              <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="rounded-xl border border-slate-800/80 bg-slate-900/50 p-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
                    <span>Delivered GMV Acceleration (May–Dec)</span>
                    <span className="font-mono text-teal-400 font-semibold">₹6.66M Dec</span>
                  </div>
                  <div className="flex items-end gap-1.5 h-12">
                    {miniBars.map((bar) => (
                      <div key={bar.ym} className="flex-1 flex flex-col items-center gap-1 h-full justify-end">
                        <motion.div
                          initial={{ height: 0 }}
                          animate={{ height: `${Math.max(12, (bar.deliveredGmvM / maxGmv) * 100)}%` }}
                          transition={{ duration: 0.7, delay: 0.25 }}
                          className="w-full rounded-t bg-gradient-to-t from-teal-600 to-teal-400"
                          title={`${bar.ym}: ₹${bar.deliveredGmvM}M`}
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800/80 bg-slate-900/50 p-3.5 flex flex-col justify-between">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Platform Health Summary</span>
                    <span className="text-emerald-400 font-mono">Verified</span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 pt-2">
                    <div>
                      <div className="text-lg font-bold text-white tabular-nums">91.03%</div>
                      <div className="text-[11px] text-slate-400">Fulfillment Rate</div>
                    </div>
                    <div>
                      <div className="text-lg font-bold text-teal-300 tabular-nums">58.34%</div>
                      <div className="text-[11px] text-slate-400">45-Min SLA</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
