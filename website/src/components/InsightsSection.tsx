import { useState } from 'react';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts';
import {
  MONTHLY_PERFORMANCE,
  ORDER_STATUS_DISTRIBUTION,
  CUISINE_PERFORMANCE,
  RFM_SEGMENTS,
  COHORT_MATRIX,
  CONVERSION_FUNNEL,
  DELIVERY_SLA_BUCKETS,
  CITY_PERFORMANCE,
  EXPERIMENT_CHART_DATA,
} from '../data/bitepulseData';

type TabKey = 'revenue' | 'funnel' | 'retention';

const TABS: { key: TabKey; label: string; subtitle: string }[] = [
  { key: 'revenue', label: 'Revenue & Cuisines', subtitle: 'GMV, Order Status & Cuisine Mix' },
  { key: 'funnel', label: 'Funnel & Delivery SLA', subtitle: 'Sequential Funnel, SLA & Cities' },
  { key: 'retention', label: 'Retention, RFM & A/B', subtitle: 'Heatmap, RFM & Experiments' },
];

function heatmapStyle(rate: number): string {
  if (rate >= 48) return 'bg-teal-500/80 text-slate-950 font-semibold';
  if (rate >= 40) return 'bg-teal-500/55 text-white';
  if (rate >= 34) return 'bg-teal-600/40 text-teal-100';
  if (rate >= 28) return 'bg-teal-700/30 text-teal-200';
  if (rate >= 20) return 'bg-slate-800/80 text-slate-200';
  return 'bg-slate-900/90 text-slate-400';
}

export function InsightsSection() {
  const [activeTab, setActiveTab] = useState<TabKey>('revenue');
  const [hoveredCohortCell, setHoveredCohortCell] = useState<{
    cohort: string;
    age: number;
    rate: number;
    size: number;
  } | null>(null);

  return (
    <section id="insights" className="py-20 lg:py-24 bg-[#050811] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6 mb-10">
          <div className="space-y-2 max-w-2xl">
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              04 / Interactive Business Intelligence
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Verified Analytical Datasets Built Straight From PostgreSQL.
            </h2>
            <p className="text-sm sm:text-base text-slate-400">
              Switch across all eight core analytical perspectives—every chart renders audited 2025 SQL outputs.
            </p>
          </div>

          <div
            className="inline-flex flex-wrap gap-1.5 rounded-xl border border-slate-800 bg-[#090E1A] p-1.5"
            role="tablist"
            aria-label="Business intelligence chart views"
          >
            {TABS.map((tab) => {
              const selected = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => setActiveTab(tab.key)}
                  className={`rounded-lg px-3.5 py-2 text-left transition-all ${
                    selected
                      ? 'bg-teal-500 text-slate-950 font-semibold shadow-sm'
                      : 'text-slate-300 hover:bg-slate-800/60 hover:text-white'
                  }`}
                >
                  <div className="text-xs sm:text-sm leading-tight">{tab.label}</div>
                </button>
              );
            })}
          </div>
        </div>

        {/* TAB 1: REVENUE, ORDER STATUS & CUISINE */}
        {activeTab === 'revenue' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Monthly Delivered GMV */}
            <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="flex items-center justify-between gap-2 mb-5">
                <div>
                  <h3 className="text-base font-semibold text-white">Monthly Delivered GMV (2025)</h3>
                  <p className="text-xs text-slate-400">Realized merchandise value across 45,516 delivered orders</p>
                </div>
                <span className="text-xs font-mono text-teal-300 bg-teal-500/10 border border-teal-500/20 px-2.5 py-1 rounded">
                  ₹30.52M Total
                </span>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={MONTHLY_PERFORMANCE} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                    <defs>
                      <linearGradient id="gmvGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#14B8A6" stopOpacity={0.38} />
                        <stop offset="95%" stopColor="#14B8A6" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="month" stroke="#94A3B8" fontSize={12} />
                    <YAxis stroke="#94A3B8" fontSize={12} tickFormatter={(v) => `₹${v}M`} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      formatter={(val: number, name: string) =>
                        name === 'deliveredGmvM' ? [`₹${val.toFixed(2)}M`, 'Delivered GMV'] : [val.toLocaleString(), 'Delivered Orders']
                      }
                    />
                    <Area
                      type="monotone"
                      dataKey="deliveredGmvM"
                      stroke="#2DD4BF"
                      strokeWidth={2.5}
                      fillOpacity={1}
                      fill="url(#gmvGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Order Status Distribution */}
            <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-[#090E1A] p-6 flex flex-col justify-between">
              <div>
                <h3 className="text-base font-semibold text-white">Order Status Distribution</h3>
                <p className="text-xs text-slate-400">50,000 placed orders segmented by terminal state</p>
              </div>
              <div className="h-56 my-2">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={ORDER_STATUS_DISTRIBUTION}
                      dataKey="orders"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={56}
                      outerRadius={86}
                      paddingAngle={2}
                    >
                      {ORDER_STATUS_DISTRIBUTION.map((entry) => (
                        <Cell key={entry.status} fill={entry.color} stroke="#090E1A" strokeWidth={2} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      formatter={(val: number) => [`${val.toLocaleString()} orders`, 'Volume']}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {ORDER_STATUS_DISTRIBUTION.map((item) => (
                  <div key={item.status} className="flex items-center justify-between rounded-lg bg-slate-900/70 px-3 py-2 border border-slate-800/80">
                    <span className="flex items-center gap-2 text-slate-300 truncate">
                      <span className="h-2.5 w-2.5 rounded-full shrink-0" style={{ backgroundColor: item.color }} />
                      <span className="truncate">{item.name}</span>
                    </span>
                    <span className="font-mono text-white font-semibold ml-1">{item.pct}%</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Cuisine Performance */}
            <div className="lg:col-span-12 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-5">
                <div>
                  <h3 className="text-base font-semibold text-white">Restaurant Cuisine Performance (Delivered GMV)</h3>
                  <p className="text-xs text-slate-400">Pizza & Italian (₹4.20M) and Biryani (₹4.17M) lead 9 culinary verticals across 350 restaurants</p>
                </div>
                <span className="text-xs font-mono text-slate-400">Top Cuisine: ₹4.20M • Mid-Tier ($$): 52.55% share</span>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={CUISINE_PERFORMANCE} layout="vertical" margin={{ top: 4, right: 16, left: 4, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" horizontal={false} />
                    <XAxis type="number" stroke="#94A3B8" fontSize={11} tickFormatter={(v) => `₹${v}M`} />
                    <YAxis type="category" dataKey="cuisine" stroke="#CBD5E1" fontSize={11} width={118} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      formatter={(val: number) => [`₹${val.toFixed(2)}M`, 'Delivered GMV']}
                    />
                    <Bar dataKey="deliveredGmvM" fill="#14B8A6" radius={[0, 6, 6, 0]} barSize={20} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: SEQUENTIAL CONVERSION FUNNEL, DELIVERY SLA & CITIES */}
        {activeTab === 'funnel' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* 7-Stage Sequential Funnel */}
            <div className="lg:col-span-7 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="flex items-center justify-between gap-2 mb-5">
                <div>
                  <h3 className="text-base font-semibold text-white">7-Stage Sequential Clickstream Funnel</h3>
                  <p className="text-xs text-slate-400">
                    Distinct sessions ordered chronologically via <span className="font-mono">analytics.agg_conversion_funnel</span>
                  </p>
                </div>
                <span className="text-xs font-mono text-teal-300 bg-teal-500/10 border border-teal-500/20 px-2.5 py-1 rounded">
                  27.78% E2E
                </span>
              </div>
              <div className="space-y-3">
                {CONVERSION_FUNNEL.map((stage) => (
                  <div key={stage.order} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-200">{stage.stage}</span>
                      <span className="font-mono text-slate-300 tabular-nums">
                        {stage.sessions.toLocaleString()} sessions ({stage.pctOfTotal.toFixed(2)}%)
                      </span>
                    </div>
                    <div className="h-6 w-full rounded-md bg-slate-900 overflow-hidden border border-slate-800/80 flex items-center">
                      <div
                        className="h-full bg-gradient-to-r from-teal-600 to-teal-400 transition-all duration-500 flex items-center justify-end pr-2"
                        style={{ width: `${Math.max(stage.pctOfTotal, 6)}%` }}
                      >
                        {stage.order > 1 && (
                          <span className="text-[10px] font-mono font-bold text-slate-950">
                            {stage.stepConvPct.toFixed(1)}% step
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Delivery SLA Breakdown */}
            <div className="lg:col-span-5 rounded-2xl border border-slate-800 bg-[#090E1A] p-6 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-1">
                  <h3 className="text-base font-semibold text-white">Delivery SLA Distribution</h3>
                  <span className="text-xs font-mono text-emerald-300 bg-emerald-500/10 border border-emerald-500/25 px-2.5 py-1 rounded">
                    58.34% ≤ 45 min
                  </span>
                </div>
                <p className="text-xs text-slate-400">
                  Evaluated on 45,516 delivered orders • Avg 41.46m • Median 41.0m
                </p>
              </div>

              <div className="h-56 my-3">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={DELIVERY_SLA_BUCKETS} margin={{ top: 10, right: 12, left: -10, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="bucket" stroke="#94A3B8" fontSize={12} />
                    <YAxis stroke="#94A3B8" fontSize={12} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      formatter={(val: number) => [`${val.toLocaleString()} orders`, 'Delivered']}
                    />
                    <Bar dataKey="orders" radius={[6, 6, 0, 0]} barSize={38}>
                      {DELIVERY_SLA_BUCKETS.map((b) => (
                        <Cell key={b.bucket} fill={b.withinSla ? '#14B8A6' : '#F59E0B'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs pt-2 border-t border-slate-800">
                <div className="rounded-lg bg-slate-900/70 p-3 border border-slate-800">
                  <div className="text-slate-400">Within 45-Min SLA</div>
                  <div className="text-base font-bold text-teal-300 font-mono">26,552 (58.34%)</div>
                </div>
                <div className="rounded-lg bg-slate-900/70 p-3 border border-slate-800">
                  <div className="text-slate-400">Severe Delay (&gt;60m)</div>
                  <div className="text-base font-bold text-amber-300 font-mono">4,780 (10.50%)</div>
                </div>
              </div>
            </div>

            {/* City Performance Comparison */}
            <div className="lg:col-span-12 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <div>
                  <h3 className="text-base font-semibold text-white">Metro Footprint: Delivered Orders & Transit Time</h3>
                  <p className="text-xs text-slate-400">Bengaluru, Mumbai, and Delhi NCR contribute 72.59% of Delivered GMV; mean courier transit stays uniform (~41.5 mins)</p>
                </div>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
                {CITY_PERFORMANCE.map((c) => (
                  <div key={c.city} className="rounded-xl border border-slate-800 bg-slate-900/50 p-3.5">
                    <div className="text-xs font-semibold text-white truncate">{c.city}</div>
                    <div className="text-lg font-bold text-teal-300 font-mono mt-1">₹{c.deliveredGmvM}M</div>
                    <div className="text-[11px] text-slate-400 mt-1">{c.deliveredOrders.toLocaleString()} orders</div>
                    <div className="text-[11px] font-mono text-slate-300 mt-0.5">{c.avgDeliveryMins}m avg</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: COHORT RETENTION HEATMAP, RFM & A/B TEST CHART */}
        {activeTab === 'retention' && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Cohort Retention Heatmap */}
            <div className="lg:col-span-12 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
                <div>
                  <h3 className="text-base font-semibold text-white">
                    Monthly Customer Cohort Retention Heatmap (M0–M11)
                  </h3>
                  <p className="text-xs text-slate-400">
                    78 valid cohort-month cells from <span className="font-mono">v_customer_cohort_retention</span> • Hover any cell for exact user retention counts
                  </p>
                </div>
                {hoveredCohortCell ? (
                  <div className="text-xs font-mono bg-teal-500/10 border border-teal-500/30 text-teal-200 px-3 py-1.5 rounded-lg">
                    Cohort {hoveredCohortCell.cohort} (n={hoveredCohortCell.size}) • Month {hoveredCohortCell.age}:{' '}
                    <span className="font-bold">{hoveredCohortCell.rate.toFixed(2)}%</span>
                  </div>
                ) : (
                  <div className="text-xs font-mono text-slate-400">Range: 13.97% – 57.95%</div>
                )}
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-[11px] font-mono border-separate border-spacing-1 min-w-[760px]">
                  <thead>
                    <tr className="text-slate-400">
                      <th className="text-left px-2 py-1">Cohort</th>
                      <th className="text-right px-2 py-1">Size</th>
                      {Array.from({ length: 12 }, (_, m) => (
                        <th key={m} className="text-center px-1.5 py-1">
                          M{m}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {COHORT_MATRIX.map((row) => (
                      <tr key={row.cohort}>
                        <td className="px-2 py-1 text-slate-200 font-semibold whitespace-nowrap">{row.cohort}</td>
                        <td className="px-2 py-1 text-right text-slate-400">{row.size}</td>
                        {row.rates.map((rate, age) => (
                          <td key={age} className="p-0">
                            {rate !== null ? (
                              <div
                                onMouseEnter={() =>
                                  setHoveredCohortCell({ cohort: row.cohort, age, rate, size: row.size })
                                }
                                className={`rounded px-1.5 py-1.5 text-center transition-transform hover:scale-105 cursor-default ${heatmapStyle(rate)}`}
                              >
                                {rate.toFixed(1)}%
                              </div>
                            ) : (
                              <div className="rounded px-1.5 py-1.5 text-center text-slate-700">—</div>
                            )}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Customer RFM Distribution */}
            <div className="lg:col-span-6 rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
              <div className="mb-4">
                <h3 className="text-base font-semibold text-white">Customer RFM Segment Distribution</h3>
                <p className="text-xs text-slate-400">12,126 scored delivered customers (excl. 2,874 unclassified accounts)</p>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={RFM_SEGMENTS} layout="vertical" margin={{ top: 0, right: 16, left: 30, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" horizontal={false} />
                    <XAxis type="number" stroke="#94A3B8" fontSize={11} />
                    <YAxis type="category" dataKey="segment" stroke="#CBD5E1" fontSize={11} width={155} />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      formatter={(val: number) => [`${val.toLocaleString()} customers`, 'Count']}
                    />
                    <Bar dataKey="customers" fill="#14B8A6" radius={[0, 5, 5, 0]} barSize={16} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Monthly Repeat Trend & A/B Experiment Mini Chart */}
            <div className="lg:col-span-6 flex flex-col gap-6">
              <div className="rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h3 className="text-base font-semibold text-white">Monthly Repeat Customers (Delivered)</h3>
                    <p className="text-xs text-slate-400">Prior-history delivered repeat buyers: 25 (Jan) to 4,750 (Dec)</p>
                  </div>
                </div>
                <div className="h-36">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={MONTHLY_PERFORMANCE} margin={{ top: 5, right: 10, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                      <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                      <YAxis stroke="#94A3B8" fontSize={11} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                      />
                      <Line type="monotone" dataKey="repeatUsers" name="Repeat Buyers" stroke="#2DD4BF" strokeWidth={2.5} dot={{ r: 3 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-[#090E1A] p-6">
                <div className="mb-3">
                  <h3 className="text-base font-semibold text-white">A/B Conversion Rate Comparison</h3>
                  <p className="text-xs text-slate-400">Post-exposure conversion rates (neither significant at α=0.05)</p>
                </div>
                <div className="h-36">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={EXPERIMENT_CHART_DATA} margin={{ top: 5, right: 12, left: -12, bottom: 2 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                      <XAxis dataKey="shortLabel" stroke="#94A3B8" fontSize={11} interval={0} tickMargin={6} />
                      <YAxis domain={[70, 82]} stroke="#94A3B8" fontSize={11} tickFormatter={(v) => `${v}%`} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0F172A', borderColor: '#334155', borderRadius: '10px', fontSize: '12px' }}
                        labelFormatter={(_, payload) => payload?.[0]?.payload?.experiment ?? ''}
                        formatter={(val: number) => [`${val.toFixed(2)}%`, 'Conversion Rate']}
                      />
                      <Bar dataKey="control" name="Control" fill="#38BDF8" radius={[4, 4, 0, 0]} barSize={28} />
                      <Bar dataKey="treatment" name="Treatment" fill="#14B8A6" radius={[4, 4, 0, 0]} barSize={28} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
