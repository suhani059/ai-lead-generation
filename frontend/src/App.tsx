import { useState, useEffect, useMemo, useRef } from 'react';
import { Users, MailCheck, ShieldCheck, Building2 } from 'lucide-react';
import Header from './components/Header';
import SearchBar from './components/SearchBar';
import FilterBar from './components/FilterBar';
import ResultsTable from './components/ResultsTable';
import LeadDetailDrawer from './components/LeadDetailDrawer';
import RemovalModal from './components/RemovalModal';
import EmptyState from './components/EmptyState';
import { submitSearch, pollSearchStatus, listLeads } from './services/api';
import type { Lead } from './types/lead';

const ROLE_FAMILY_KEYWORDS: Record<string, string[]> = {
  'Human Resources': ['hr', 'human resources', 'people', 'talent', 'recruit'],
  Engineering: ['engineer', 'developer', 'software', 'cto', 'tech', 'architect', 'devops'],
  Sales: ['sales', 'account', 'business development', 'revenue', 'bd'],
  Marketing: ['marketing', 'growth', 'brand', 'content', 'demand'],
  Finance: ['finance', 'financial', 'cfo', 'accounting', 'controller'],
  Executive: ['ceo', 'founder', 'co-founder', 'chief', 'president', 'vp', 'head of'],
};

export function App() {
  // Theme state (Light / Dark)
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    return localStorage.getItem('leadgen_theme') === 'dark';
  });

  // Search & Results state
  const [activeQuery, setActiveQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  // Filter states
  const [textFilter, setTextFilter] = useState('');
  const [selectedCountry, setSelectedCountry] = useState('');
  const [selectedRoleFamily, setSelectedRoleFamily] = useState('');
  const [minConfidence, setMinConfidence] = useState(0);

  // Drawer & Modal state
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [isRemovalOpen, setIsRemovalOpen] = useState(false);
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  // Apply dark mode class to root HTML
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('leadgen_theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('leadgen_theme', 'light');
    }
  }, [darkMode]);

  // Load existing database leads on initial boot
  useEffect(() => {
    listLeads({ limit: 20 })
      .then((data) => {
        if (data && data.length > 0) {
          setLeads(data);
          setHasSearched(true);
        }
      })
      .catch(() => {
        // Backend not yet reachable or empty DB; fine to stay in initial state
      });
  }, []);

  // Handle Search Submission with background polling
  const handleSearch = async (query: string) => {
    setActiveQuery(query);
    setLoading(true);
    setError(null);
    setHasSearched(true);

    try {
      const job = await submitSearch(query);

      // If already cached, leads are already completed!
      if (job.is_cached && job.status === 'completed') {
        const detail = await pollSearchStatus(job.id);
        setLeads(detail.leads);
        setLoading(false);
        return;
      }

      // Poll background execution until completed or failed
      const pollInterval = setInterval(async () => {
        try {
          const detail = await pollSearchStatus(job.id);
          if (detail.job.status === 'completed') {
            clearInterval(pollInterval);
            setLeads(detail.leads);
            setLoading(false);
          } else if (detail.job.status === 'failed') {
            clearInterval(pollInterval);
            setError(detail.job.error_message || 'Search execution failed');
            setLoading(false);
          }
        } catch (err: any) {
          clearInterval(pollInterval);
          setError(err.message || 'Error checking search status');
          setLoading(false);
        }
      }, 800);
    } catch (err: any) {
      setError(err.message || 'Failed to submit search');
      setLoading(false);
    }
  };

  // Filter leads based on client criteria
  const filteredLeads = useMemo(() => {
    return leads.filter((lead) => {
      // Text match
      if (textFilter) {
        const term = textFilter.toLowerCase();
        const matchesName = lead.full_name.toLowerCase().includes(term);
        const matchesCompany = lead.company_name.toLowerCase().includes(term);
        const matchesTitle = lead.job_title.toLowerCase().includes(term);
        if (!matchesName && !matchesCompany && !matchesTitle) return false;
      }

      // Country match
      if (selectedCountry) {
        if (!lead.country || !lead.country.toLowerCase().includes(selectedCountry.toLowerCase())) {
          return false;
        }
      }

      // Role family match
      if (selectedRoleFamily) {
        const titleLower = lead.job_title.toLowerCase();
        const keywords = ROLE_FAMILY_KEYWORDS[selectedRoleFamily] || [selectedRoleFamily.toLowerCase()];
        if (!keywords.some((kw) => titleLower.includes(kw))) {
          return false;
        }
      }

      // Confidence score threshold
      if (lead.confidence_score < minConfidence) {
        return false;
      }

      return true;
    });
  }, [leads, textFilter, selectedCountry, selectedRoleFamily, minConfidence]);

  const kpiStats = useMemo(() => {
    const total = filteredLeads.length;
    const verifiedEmails = filteredLeads.filter((l) => l.email_status === 'verified').length;
    const avgConfidence =
      total > 0
        ? Math.round((filteredLeads.reduce((sum, l) => sum + l.confidence_score, 0) / total) * 100)
        : 0;
    const companies = new Set(filteredLeads.map((l) => l.company_domain || l.company_name)).size;
    return { total, verifiedEmails, avgConfidence, companies };
  }, [filteredLeads]);

  const handleResetFilters = () => {
    setTextFilter('');
    setSelectedCountry('');
    setSelectedRoleFamily('');
    setMinConfidence(0);
  };

  const handleLeadUpdated = (updated: Lead) => {
    setLeads((prev) => prev.map((l) => (l.id === updated.id ? updated : l)));
    setSelectedLead(updated);
  };

  return (
    <div
      id="top"
      className="min-h-screen bg-gradient-to-br from-[#dce6f5] via-[#e8eff9] to-[#dde4f4] dark:from-slate-950 dark:via-slate-900 dark:to-slate-950 text-slate-900 dark:text-white transition-colors py-3 px-3 sm:py-6 sm:px-6 lg:py-8 lg:px-8"
    >
      {/* Elevated SaaS Workspace Shell */}
      <div className="max-w-7xl mx-auto rounded-3xl border border-white/90 dark:border-slate-800 bg-gradient-to-br from-[#fcfbff] via-[#f6f4fd] to-[#f8faff] dark:from-slate-900 dark:via-slate-900 dark:to-slate-900 shadow-[var(--shadow-elevated)] overflow-hidden flex flex-col">
        {/* Top SaaS Header */}
        <Header
          darkMode={darkMode}
          onToggleDarkMode={() => setDarkMode(!darkMode)}
          onOpenRemovalModal={() => setIsRemovalOpen(true)}
          onFocusSearch={() => searchInputRef.current?.focus()}
        />

        {/* Main Content Area */}
        <main className="flex-1">
          {/* Split Hero Section */}
          <section aria-labelledby="lead-search-hero">
            <SearchBar
              onSearch={handleSearch}
              loading={loading}
              activeQuery={activeQuery}
              inputRef={searchInputRef}
            />
          </section>

          {/* Results / Status Workspace */}
          <section
            id="results-workspace"
            aria-label="Lead search results"
            className="px-5 sm:px-8 lg:px-12 pb-10 pt-4 space-y-6"
          >
            {loading ? (
              <EmptyState type="loading" />
            ) : error ? (
              <EmptyState
                type="error"
                message={error}
                onRetry={() => activeQuery && handleSearch(activeQuery)}
              />
            ) : !hasSearched ? (
              <EmptyState type="initial" />
            ) : leads.length === 0 ? (
              <EmptyState
                type="empty"
                message={`No matching professionals discovered for '${activeQuery}'.`}
              />
            ) : (
              <>
                {/* Animated KPI Summary Strip */}
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-700 bg-white/90 dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up">
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
                      <span>Matching Leads</span>
                      <Users className="w-4 h-4 text-[#5b4cf5] dark:text-[#818cf8]" aria-hidden="true" />
                    </div>
                    <div className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">
                      {kpiStats.total}
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-700 bg-white/90 dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
                    style={{ animationDelay: '60ms' }}
                  >
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
                      <span>Verified Emails</span>
                      <MailCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                    </div>
                    <div className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">
                      {kpiStats.verifiedEmails}
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-700 bg-white/90 dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
                    style={{ animationDelay: '120ms' }}
                  >
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
                      <span>Avg Confidence</span>
                      <ShieldCheck className="w-4 h-4 text-[#5b4cf5] dark:text-[#818cf8]" aria-hidden="true" />
                    </div>
                    <div className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">
                      {kpiStats.avgConfidence}%
                    </div>
                  </div>

                  <div
                    className="p-4 rounded-2xl border border-slate-200/80 dark:border-slate-700 bg-white/90 dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
                    style={{ animationDelay: '180ms' }}
                  >
                    <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
                      <span>Unique Companies</span>
                      <Building2 className="w-4 h-4 text-slate-600 dark:text-slate-400" aria-hidden="true" />
                    </div>
                    <div className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">
                      {kpiStats.companies}
                    </div>
                  </div>
                </div>

                {/* Filter Bar */}
                <FilterBar
                  textFilter={textFilter}
                  onTextFilterChange={setTextFilter}
                  selectedCountry={selectedCountry}
                  onCountryChange={setSelectedCountry}
                  selectedRoleFamily={selectedRoleFamily}
                  onRoleFamilyChange={setSelectedRoleFamily}
                  minConfidence={minConfidence}
                  onMinConfidenceChange={setMinConfidence}
                  onReset={handleResetFilters}
                  totalCount={leads.length}
                  filteredCount={filteredLeads.length}
                />

                {/* Leads Table */}
                {filteredLeads.length === 0 ? (
                  <EmptyState
                    type="empty"
                    message="No leads match your active filters. Try lowering the minimum confidence threshold."
                    onRetry={handleResetFilters}
                  />
                ) : (
                  <ResultsTable
                    leads={filteredLeads}
                    onSelectLead={(l) => setSelectedLead(l)}
                    selectedLeadId={selectedLead?.id}
                  />
                )}
              </>
            )}
          </section>
        </main>
      </div>

      {/* Slide-over Evidence & Audit Drawer */}
      <LeadDetailDrawer
        lead={selectedLead}
        onClose={() => setSelectedLead(null)}
        onLeadUpdated={handleLeadUpdated}
      />

      {/* Privacy / GDPR Removal Request Modal */}
      <RemovalModal
        isOpen={isRemovalOpen}
        onClose={() => setIsRemovalOpen(false)}
      />
    </div>
  );
}

export default App;
