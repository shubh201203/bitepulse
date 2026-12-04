import { Navbar } from './components/Navbar';
import { Hero } from './components/Hero';
import { ProjectOverview } from './components/ProjectOverview';
import { KeyMetrics } from './components/KeyMetrics';
import { DashboardGallery } from './components/DashboardGallery';
import { InsightsSection } from './components/InsightsSection';
import { CustomerIntelligence } from './components/CustomerIntelligence';
import { ExperimentationSection } from './components/ExperimentationSection';
import { ArchitectureSection } from './components/ArchitectureSection';
import { TechStackSection } from './components/TechStackSection';
import { ClosingFooter } from './components/ClosingFooter';

export function App() {
  return (
    <div className="min-h-screen bg-[#050811] text-slate-100 overflow-x-clip">
      <Navbar />
      <main>
        <Hero />
        <ProjectOverview />
        <KeyMetrics />
        <DashboardGallery />
        <InsightsSection />
        <CustomerIntelligence />
        <ExperimentationSection />
        <ArchitectureSection />
        <TechStackSection />
      </main>
      <ClosingFooter />
    </div>
  );
}

export default App;
