import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle2, Compass, Target } from 'lucide-react';

const OBJECTIVES = [
  {
    icon: Target,
    title: 'Unit Economics Separation',
    description:
      'Enforce strict financial boundaries between Placed Demand (₹33.53M across 50,000 orders) and Realized Delivered GMV (₹30.52M across 45,516 delivered orders) using exact integer-paise arithmetic.',
  },
  {
    icon: Compass,
    title: 'Lifecycle & Cohort Durability',
    description:
      'Quantify user retention across 78 monthly cohort cells (M0–M11), score 12,126 active delivered buyers into 10 RFM segments, and isolate prior-history repeat purchasing.',
  },
  {
    icon: AlertTriangle,
    title: 'Sequential Funnel & SLA Diagnostics',
    description:
      'Audit clickstream drop-offs across 180,000 sessions using chronological event sequencing and measure 45-minute delivery SLA strictly on eligible delivered orders.',
  },
  {
    icon: CheckCircle2,
    title: 'Causal Experiment Verification',
    description:
      'Evaluate two 50/50 A/B experiments (10,000 users) using SRM chi-square validation, post-exposure timestamps, and pooled two-proportion z-tests before rollout.',
  },
];

export function ProjectOverview() {
  return (
    <section id="overview" className="py-20 lg:py-24 bg-[#070B16] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.45 }}
            className="lg:col-span-5 space-y-5"
          >
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              01 / Project Overview
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Solving Marketplace Blind Spots Across Demand, Delivery & Retention.
            </h2>
            <p className="text-slate-300 leading-relaxed">
              Food-delivery marketplaces often struggle with inflated funnel metrics from raw event counts, revenue
              distortion from cancelled orders, pre-exposure bias in A/B tests, and slow client-side BI iterations.
            </p>
            <p className="text-slate-400 leading-relaxed text-sm">
              BitePulse eliminates these pitfalls across an analytical window spanning{' '}
              <span className="text-slate-200 font-medium">January–December 2025</span> across 7 Indian metropolitan
              markets (Bengaluru, Mumbai, Delhi NCR, Hyderabad, Chennai, Kolkata, and Pune). Every warehouse view, DAX
              measure, and dashboard visual is continuously verified by{' '}
              <span className="text-teal-300 font-mono">119 automated pytest checks</span>.
            </p>

            <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Analytical Governance Notice
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">
                All 1,612,787 rows in <span className="font-mono text-slate-300">bitepulse_db</span> are synthetically
                generated via Python (<span className="font-mono text-slate-300">random.seed(42)</span>) to replicate
                realistic meal-time demand and retention patterns without exposing real customer PII.
              </p>
            </div>
          </motion.div>

          <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {OBJECTIVES.map((obj, idx) => {
              const Icon = obj.icon;
              return (
                <motion.div
                  key={obj.title}
                  initial={{ opacity: 0, y: 16 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.4, delay: idx * 0.06 }}
                  className="rounded-2xl border border-slate-800/90 bg-[#0B1120] p-6 hover:border-teal-500/40 transition-colors"
                >
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/10 border border-teal-500/25 text-teal-400 mb-4">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-white mb-2">{obj.title}</h3>
                  <p className="text-sm text-slate-400 leading-relaxed">{obj.description}</p>
                </motion.div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
