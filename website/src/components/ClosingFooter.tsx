import { useEffect, useState } from 'react';
import { ArrowUp, BookOpen, ExternalLink, GitBranch, Terminal, X } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { BitePulseLogo } from './Navbar';

const GITHUB_REPO_URL = 'https://github.com/shubh201203/bitepulse';

export function ClosingFooter() {
  const [showDocsModal, setShowDocsModal] = useState(false);
  const [showBackToTop, setShowBackToTop] = useState(false);

  useEffect(() => {
    const onScroll = () => setShowBackToTop(window.scrollY > 600);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (!showDocsModal) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setShowDocsModal(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [showDocsModal]);

  return (
    <>
      <section id="closing" className="py-20 lg:py-24 bg-[#070B16] border-b border-slate-800/70">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8 text-center space-y-8">
          <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-4 py-1.5 text-xs font-mono text-teal-300">
            Ready for Technical Review & Portfolio Showcase
          </div>

          <div className="space-y-4">
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white">
              Understand Every Order. Discover Every Insight.
            </h2>
            <p className="text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
              Explore the full repository architecture, PostgreSQL DDL, SQL analytical modules, Power BI semantic model,
              and automated test suite (119/119 passing).
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-4">
            <a
              href={GITHUB_REPO_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold px-6 py-3.5 text-sm shadow-lg shadow-teal-500/20 transition-all"
            >
              <GitBranch className="h-4 w-4" />
              View GitHub Repository
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
            <button
              type="button"
              onClick={() => setShowDocsModal(true)}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 text-slate-100 font-semibold px-6 py-3.5 text-sm transition-all"
            >
              <BookOpen className="h-4 w-4 text-teal-400" />
              Project Documentation & CLI Guide
            </button>
          </div>

          <div className="pt-4 flex flex-wrap items-center justify-center gap-3 text-xs font-mono text-slate-400">
            <span>Python 3.11</span>
            <span>•</span>
            <span>Pandas & PyArrow</span>
            <span>•</span>
            <span>PostgreSQL 18.6</span>
            <span>•</span>
            <span>Power BI (.pbip)</span>
            <span>•</span>
            <span>DAX & Power Query M</span>
            <span>•</span>
            <span>SciPy & Pytest</span>
          </div>
        </div>
      </section>

      <footer className="bg-[#050811] pt-10 pb-20 sm:pb-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 sm:pr-20 flex flex-col sm:flex-row items-center justify-between gap-4">
          <BitePulseLogo compact />
          <p className="text-xs text-slate-400 text-center sm:text-right">
            BitePulse Analytics Platform • Synthetic 2025 Dataset (seed=42) • Zero real PII or credentials exposed
          </p>
        </div>
      </footer>

      {/* Back to Top Button */}
      <AnimatePresence>
        {showBackToTop && (
          <motion.a
            href="#top"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 12 }}
            aria-label="Back to top"
            className="fixed bottom-6 right-6 z-40 inline-flex h-11 w-11 items-center justify-center rounded-full border border-teal-500/40 bg-[#090E1A]/90 text-teal-300 shadow-lg shadow-black/50 backdrop-blur-md hover:bg-teal-500 hover:text-slate-950 transition-colors"
          >
            <ArrowUp className="h-5 w-5" />
          </motion.a>
        )}
      </AnimatePresence>

      {/* Documentation & Repository Modal */}
      <AnimatePresence>
        {showDocsModal && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4"
            role="dialog"
            aria-modal="true"
            aria-label="Project Documentation and Repository Reference"
            onClick={() => setShowDocsModal(false)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.96 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-2xl rounded-2xl border border-slate-700 bg-[#090E1A] p-6 shadow-2xl space-y-5"
            >
              <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-4">
                <div>
                  <div className="text-xs font-mono text-teal-400">Repository Documentation & Quickstart</div>
                  <h3 className="text-xl font-bold text-white mt-0.5">BitePulse Engineering Deliverables</h3>
                </div>
                <button
                  type="button"
                  onClick={() => setShowDocsModal(false)}
                  className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-slate-300 hover:text-white"
                  aria-label="Close documentation modal"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="space-y-3 text-xs sm:text-sm text-slate-300">
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/50 px-3.5 py-2.5">
                  <span className="text-slate-300 text-xs">Source repository & full documentation tree:</span>
                  <a
                    href={GITHUB_REPO_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 text-xs font-mono text-teal-300 hover:text-teal-200 underline underline-offset-4"
                  >
                    github.com/shubh201203/bitepulse
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 font-mono text-xs">
                  {[
                    ['README.md', 'GitHub Landing & Portfolio Guide'],
                    ['docs/PROJECT_ARCHITECTURE.md', 'Mermaid Architecture & 13 Rels'],
                    ['docs/KPI_DEFINITIONS.md', 'SQL & DAX Calculation Contracts'],
                    ['docs/ANALYTICS_FINDINGS.md', 'Reconciled 2025 Findings & A/B'],
                    ['docs/REPRODUCIBILITY.md', 'Windows Setup & Troubleshooting'],
                    ['docs/DASHBOARDS.md', '6-Page Power BI Showcase'],
                    ['sql/schema/01_create_warehouse_schema.sql', 'DDL & 4 Serving Views'],
                    ['powerbi/BitePulse_Analytics.pbip', 'Power BI Project Entry'],
                  ].map(([file, desc]) => (
                    <a
                      key={file}
                      href={`${GITHUB_REPO_URL}/blob/main/${file}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="rounded-lg border border-slate-800 bg-slate-900/60 p-2.5 hover:border-teal-500/40 transition-colors"
                    >
                      <div className="text-teal-300 truncate">{file}</div>
                      <div className="text-slate-400 text-[11px] font-sans mt-0.5">{desc}</div>
                    </a>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs text-slate-300 space-y-1.5">
                <div className="flex items-center gap-2 text-teal-400 mb-1">
                  <Terminal className="h-3.5 w-3.5" />
                  <span>Full Verification Commands (Python + PostgreSQL)</span>
                </div>
                <div>python -m src.data_generation.generator --scale full</div>
                <div>python -m src.etl.pipeline</div>
                <div>python -m src.database.cli --action all</div>
                <div>python -m src.database.run_analytics --domain all</div>
                <div>python -m pytest -v  # 119 passed</div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
