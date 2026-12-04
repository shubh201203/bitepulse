import { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronLeft, ChevronRight, Expand, X, Layers } from 'lucide-react';
import { DASHBOARD_PAGES, type DashboardPageItem } from '../data/bitepulseData';

export function DashboardGallery() {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);

  const activeDashboard: DashboardPageItem | null =
    activeIndex !== null ? DASHBOARD_PAGES[activeIndex] : null;

  useEffect(() => {
    if (activeIndex === null) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setActiveIndex(null);
      } else if (e.key === 'ArrowRight') {
        setActiveIndex((prev) => (prev === null ? null : (prev + 1) % DASHBOARD_PAGES.length));
      } else if (e.key === 'ArrowLeft') {
        setActiveIndex((prev) =>
          prev === null ? null : (prev - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length
        );
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeIndex]);

  return (
    <section id="dashboards" className="py-20 lg:py-24 bg-[#070B16] border-b border-slate-800/70">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-12">
          <div className="space-y-2 max-w-2xl">
            <div className="text-xs font-mono uppercase tracking-widest text-teal-400">
              03 / Power BI Dashboard Suite
            </div>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Six Production Dashboards Authored in Power BI Desktop.
            </h2>
            <p className="text-sm sm:text-base text-slate-400">
              Click any report page below to inspect the full-screen Power BI screenshot, visual breakdown, and keyboard
              navigation across all six views.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 text-xs font-mono text-slate-300 bg-slate-900 border border-slate-800 px-3 py-2 rounded-lg">
            <Layers className="h-3.5 w-3.5 text-teal-400" />
            Power BI Desktop 2.139.1678.0 (.pbip)
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {DASHBOARD_PAGES.map((page, index) => (
            <motion.article
              key={page.id}
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.15 }}
              transition={{ duration: 0.4, delay: index * 0.05 }}
              className="group flex flex-col rounded-2xl border border-slate-800 bg-[#0B1120] overflow-hidden hover:border-teal-500/45 transition-all shadow-lg shadow-black/25"
            >
              <button
                type="button"
                onClick={() => setActiveIndex(index)}
                className="relative aspect-[16/10] w-full overflow-hidden bg-slate-950 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-400"
                aria-label={`Open full-screen preview of Page ${page.pageNumber}: ${page.title}`}
              >
                <img
                  src={page.image}
                  alt={`BitePulse Page ${page.pageNumber} - ${page.title}`}
                  loading="lazy"
                  className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]"
                />
                <div className="absolute inset-0 bg-slate-950/0 group-hover:bg-slate-950/40 transition-colors flex items-center justify-center">
                  <span className="opacity-0 group-hover:opacity-100 transition-opacity inline-flex items-center gap-2 rounded-full bg-[#090E1A]/90 border border-teal-400/50 px-4 py-2 text-xs font-semibold text-teal-300 shadow-lg">
                    <Expand className="h-3.5 w-3.5" />
                    Inspect Full Screen
                  </span>
                </div>
              </button>

              <div className="flex-1 p-5 flex flex-col justify-between space-y-4">
                <div>
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <span className="rounded bg-teal-500/10 border border-teal-500/25 px-2 py-0.5 text-[11px] font-mono text-teal-300">
                      Page 0{page.pageNumber}
                    </span>
                    <span className="text-[11px] font-mono text-slate-400 truncate">Power BI Desktop</span>
                  </div>
                  <h3 className="text-lg font-bold text-white group-hover:text-teal-300 transition-colors">
                    {page.title}
                  </h3>
                  <p className="text-xs font-mono text-slate-400 mt-0.5 mb-3">{page.subtitle}</p>
                  <p className="text-sm text-slate-300/90 leading-relaxed">{page.summary}</p>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-2 border-t border-slate-800/80">
                  {page.highlights.map((tag) => (
                    <span
                      key={tag}
                      className="rounded-md bg-slate-900 border border-slate-800 px-2 py-1 text-[11px] font-mono text-slate-300"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
            </motion.article>
          ))}
        </div>
      </div>

      {/* Full-Screen Dashboard Lightbox */}
      <AnimatePresence>
        {activeDashboard && activeIndex !== null && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-3 sm:p-6"
            role="dialog"
            aria-modal="true"
            aria-label={`Dashboard Preview: ${activeDashboard.title}`}
            onClick={() => setActiveIndex(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.96 }}
              transition={{ duration: 0.2 }}
              onClick={(e) => e.stopPropagation()}
              className="relative w-full max-w-6xl rounded-2xl border border-slate-700/80 bg-[#090E1A] shadow-2xl overflow-hidden max-h-[94vh] flex flex-col"
            >
              {/* Lightbox Header */}
              <div className="flex items-center justify-between gap-4 px-5 py-3.5 border-b border-slate-800 bg-[#050811]">
                <div>
                  <div className="text-xs font-mono text-teal-400">
                    Page {activeDashboard.pageNumber} of {DASHBOARD_PAGES.length} • {activeDashboard.subtitle}
                  </div>
                  <h3 className="text-base sm:text-lg font-bold text-white">{activeDashboard.title}</h3>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      setActiveIndex((activeIndex - 1 + DASHBOARD_PAGES.length) % DASHBOARD_PAGES.length)
                    }
                    className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-200 hover:bg-slate-800 hover:text-teal-300"
                    aria-label="Previous dashboard"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveIndex((activeIndex + 1) % DASHBOARD_PAGES.length)}
                    className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-200 hover:bg-slate-800 hover:text-teal-300"
                    aria-label="Next dashboard"
                  >
                    <ChevronRight className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveIndex(null)}
                    className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-200 hover:bg-rose-500/20 hover:border-rose-500/40 hover:text-rose-300"
                    aria-label="Close lightbox"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {/* Screenshot Container */}
              <div className="overflow-y-auto p-4 sm:p-6 space-y-4">
                <div className="rounded-xl overflow-hidden border border-slate-800 bg-slate-950">
                  <img
                    src={activeDashboard.image}
                    alt={`Full screen preview of ${activeDashboard.title}`}
                    className="w-full h-auto max-h-[65vh] object-contain mx-auto"
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-start pt-1">
                  <div className="md:col-span-7">
                    <p className="text-sm text-slate-300 leading-relaxed">{activeDashboard.summary}</p>
                  </div>
                  <div className="md:col-span-5 rounded-xl border border-slate-800 bg-slate-900/60 p-3.5">
                    <div className="text-[11px] font-mono uppercase tracking-wider text-teal-400 mb-2">
                      Included Power BI Visuals
                    </div>
                    <ul className="space-y-1 text-xs text-slate-300">
                      {activeDashboard.visuals.map((v) => (
                        <li key={v} className="flex items-start gap-2">
                          <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-teal-400 shrink-0" />
                          <span>{v}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}
