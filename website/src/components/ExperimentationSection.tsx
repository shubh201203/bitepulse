import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { FlaskConical, ShieldAlert, CheckCircle } from 'lucide-react';
import { EXPERIMENT_CHART_DATA, EXPERIMENT_RESULTS } from '../data/bitepulseData';

export function ExperimentationSection() {
  return (
    <section id="experiments" className="py-20 lg:py-24 bg-[#050811] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-12">
          <div className="space-y-2 max-w-2xl">
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              06 / Statistical A/B Experimentation
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Two-Proportion Hypothesis Testing Without Pre-Exposure Leakage.
            </h2>
            <p className="text-sm sm:text-base text-slate-400">
              Evaluated across <span className="text-white font-medium">10,000 assigned users</span> (7,764 converted)
              counting strictly post-exposure orders (<span className="font-mono text-slate-300">order_timestamp ≥ assigned_at</span>)
              with pooled two-proportion z-tests verified independently in SciPy.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2 text-xs font-mono text-amber-200">
            <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
            α = 0.05 • Neither test statistically significant
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
          {/* Left Side-by-Side Bar Chart */}
          <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-[#090E1A] p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-center gap-2 text-teal-400 text-xs font-mono mb-1">
                <FlaskConical className="h-4 w-4" />
                analytics.agg_experiment_results
              </div>
              <h3 className="text-lg font-bold text-white">Control vs. Treatment Conversion Rate</h3>
              <p className="text-xs text-slate-400 mt-1">
                Balanced 50/50 randomization (χ² SRM &lt; 0.01 vs 3.841 threshold)
              </p>
            </div>

            <div className="h-64 my-6">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={EXPERIMENT_CHART_DATA} margin={{ top: 10, right: 16, left: -12, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="shortLabel" stroke="#CBD5E1" fontSize={12} interval={0} tickMargin={8} />
                  <YAxis domain={[72, 81]} stroke="#94A3B8" fontSize={12} tickFormatter={(v) => `${v}%`} />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                    labelFormatter={(_, payload) => payload?.[0]?.payload?.experiment ?? ''}
                    formatter={(val: number) => [`${val.toFixed(2)}%`, 'Post-Exposure Conversion']}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Bar dataKey="control" name="Control" fill="#38BDF8" radius={[6, 6, 0, 0]} barSize={36} />
                  <Bar dataKey="treatment" name="Treatment" fill="#14B8A6" radius={[6, 6, 0, 0]} barSize={36} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-300 leading-relaxed">
              <strong className="text-white">Analytical Discipline:</strong> Both experiments show p-values well above
              the 0.05 significance threshold (<span className="font-mono text-teal-300">p = 0.4934</span> and{' '}
              <span className="font-mono text-teal-300">p = 0.7237</span>). Observed deltas represent normal sampling
              variation—not causal product improvements.
            </div>
          </div>

          {/* Right Detailed Statistical Result Cards */}
          <div className="lg:col-span-7 flex flex-col gap-6">
            {EXPERIMENT_RESULTS.map((exp) => (
              <div
                key={exp.experimentId}
                className="rounded-2xl border border-slate-800 bg-[#090E1A] p-6 space-y-4 hover:border-slate-700 transition-colors"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="font-mono text-xs text-teal-400">{exp.experimentId}</div>
                    <h3 className="text-lg font-bold text-white mt-0.5">{exp.experimentName}</h3>
                    <p className="text-xs text-slate-400 mt-1">{exp.hypothesis}</p>
                  </div>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-900 px-3 py-1 text-xs font-mono text-amber-300">
                    {exp.decision}
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Control Rate</div>
                    <div className="text-xl font-bold text-sky-300 font-mono">{exp.control.rate.toFixed(2)}%</div>
                    <div className="text-[11px] font-mono text-slate-400">
                      {exp.control.converted.toLocaleString()} / {exp.control.assigned.toLocaleString()}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Treatment Rate</div>
                    <div className="text-xl font-bold text-teal-300 font-mono">{exp.treatment.rate.toFixed(2)}%</div>
                    <div className="text-[11px] font-mono text-slate-400">
                      {exp.treatment.converted.toLocaleString()} / {exp.treatment.assigned.toLocaleString()}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Difference (T − C)</div>
                    <div className="text-xl font-bold text-white font-mono">{exp.diffPp}</div>
                    <div className="text-[11px] font-mono text-slate-400">z = {exp.zScore > 0 ? `+${exp.zScore}` : exp.zScore}</div>
                  </div>
                  <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Two-Tailed p-value</div>
                    <div className="text-xl font-bold text-amber-300 font-mono">{exp.pValue.toFixed(4)}</div>
                    <div className="text-[11px] font-mono text-emerald-400 inline-flex items-center gap-1">
                      <CheckCircle className="h-3 w-3" /> SRM χ²={exp.chiSquareSrm}
                    </div>
                  </div>
                </div>

                <p className="text-xs text-slate-300 leading-relaxed border-t border-slate-800/80 pt-3">
                  <strong className="text-slate-100">Product Recommendation:</strong> {exp.implication}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
