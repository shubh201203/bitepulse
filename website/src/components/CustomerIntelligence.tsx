import { motion } from 'framer-motion';
import { Users, Repeat, Award, CalendarClock } from 'lucide-react';
import { RFM_SEGMENTS } from '../data/bitepulseData';

export function CustomerIntelligence() {
  return (
    <section id="customers" className="py-20 lg:py-24 bg-[#070B16] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="max-w-3xl space-y-2 mb-12">
          <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
            05 / Customer Intelligence & Lifecycle
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
            Quintile RFM Segmentation & 12-Month Cohort Retention.
          </h2>
          <p className="text-sm sm:text-base text-slate-400">
            Built directly in PostgreSQL (<span className="font-mono text-slate-300">agg_customer_rfm</span> &{' '}
            <span className="font-mono text-slate-300">v_customer_cohort_retention</span>) so customer lifecycle tiers
            reconcile 100% with realized delivered GMV.
          </p>
        </div>

        {/* Methodology Overview Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mb-10">
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            className="rounded-2xl border border-slate-800 bg-[#0B1120] p-6"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/10 border border-teal-500/25 text-teal-400 mb-4">
              <Award className="h-5 w-5" />
            </div>
            <h3 className="text-base font-semibold text-white mb-2">Recency, Frequency & Monetary Scoring</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Evaluated at snapshot <span className="font-mono text-slate-200">2025-12-31</span> on delivered orders
              only: <strong className="text-slate-200">12,126</strong> active buyers receive{' '}
              <span className="font-mono text-teal-300">NTILE(5)</span> scores (1–5) for Recency days, Frequency count,
              and Monetary subtotal; 2,874 accounts with zero deliveries stay isolated as Unclassified.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ delay: 0.05 }}
            className="rounded-2xl border border-slate-800 bg-[#0B1120] p-6"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/10 border border-teal-500/25 text-teal-400 mb-4">
              <CalendarClock className="h-5 w-5" />
            </div>
            <h3 className="text-base font-semibold text-white mb-2">Monthly Cohort Retention Methodology</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Users are grouped by <span className="font-mono text-slate-200">signup_cohort_month</span> across 12
              monthly cohorts (<span className="font-mono">M0</span>–<span className="font-mono">M11</span>, 78 cells).
              Early 2025 cohorts stabilize around <strong className="text-white">30%–37%</strong> monthly retention,
              while late-year cohorts hit <strong className="text-teal-300">53.57%–57.95%</strong> M0/M1 activation.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ delay: 0.1 }}
            className="rounded-2xl border border-slate-800 bg-[#0B1120] p-6"
          >
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/10 border border-teal-500/25 text-teal-400 mb-4">
              <Repeat className="h-5 w-5" />
            </div>
            <h3 className="text-base font-semibold text-white mb-2">Lifecycle Value Concentration</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Together, <strong className="text-white">Champions</strong> (2,343 users; ₹12.76M GMV) and{' '}
              <strong className="text-white">Loyal Customers</strong> (2,702 users; ₹8.02M GMV) represent{' '}
              <strong className="text-teal-300">41.60%</strong> of scored buyers yet drive{' '}
              <strong className="text-teal-300">68.10%</strong> of all realized GMV.
            </p>
          </motion.div>
        </div>

        {/* All 10 Scored Customer Segments Table */}
        <div className="rounded-2xl border border-slate-800 bg-[#090E1A] overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Users className="h-4 w-4 text-teal-400" />
              <h3 className="text-sm font-semibold text-white">
                All 10 Scored RFM Customer Segments (Snapshot 2025-12-31)
              </h3>
            </div>
            <span className="text-xs font-mono text-slate-400">
              12,126 Scored Buyers • ₹30,522,897.00 Delivered GMV
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs sm:text-sm min-w-[680px]">
              <thead className="bg-slate-900/80 text-slate-400 font-mono text-[11px] uppercase tracking-wider whitespace-nowrap">
                <tr>
                  <th className="px-5 py-3">Segment</th>
                  <th className="px-4 py-3">Score Rule</th>
                  <th className="px-4 py-3 text-right">Customers</th>
                  <th className="px-4 py-3 text-right">Share %</th>
                  <th className="px-4 py-3 text-right">Avg Recency</th>
                  <th className="px-4 py-3 text-right">Avg Frequency</th>
                  <th className="px-5 py-3 text-right">Delivered GMV</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 whitespace-nowrap">
                {RFM_SEGMENTS.map((seg) => (
                  <tr key={seg.segment} className="hover:bg-slate-900/40 transition-colors">
                    <td className="px-5 py-3 font-medium text-white">{seg.segment}</td>
                    <td className="px-4 py-3 font-mono text-xs text-teal-300">{seg.rule}</td>
                    <td className="px-4 py-3 text-right font-mono text-slate-200 tabular-nums">
                      {seg.customers.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-slate-300 tabular-nums">
                      {seg.sharePct.toFixed(2)}%
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-slate-400 tabular-nums">
                      {seg.avgRecency.toFixed(1)}d
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-slate-400 tabular-nums">
                      {seg.avgFrequency.toFixed(2)}x
                    </td>
                    <td className="px-5 py-3 text-right font-mono font-semibold text-white tabular-nums">
                      ₹{seg.totalGmvM.toFixed(2)}M
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
