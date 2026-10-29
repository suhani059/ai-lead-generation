import { useState, useEffect, useMemo } from 'react';
import Header from './components/Header';
import SearchBar from './components/SearchBar';
import FilterBar from './components/FilterBar';
import ResultsTable from './components/ResultsTable';
import LeadDetailDrawer from './components/LeadDetailDrawer';
import RemovalModal from './components/RemovalModal';
import EmptyState from './components/EmptyState';
import { submitSearch, pollSearchStatus, listLeads } from './services/api';
import type { Lead } from './types/lead';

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

      // Confidence score threshold
      if (lead.confidence_score < minConfidence) {
        return false;
      }

      return true;
    });
  }, [leads, textFilter, selectedCountry, minConfidence]);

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
    <div className="min-h-screen bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white transition-colors flex flex-col">
      {/* Top SaaS Header */}
      <Header
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
        onOpenRemovalModal={() => setIsRemovalOpen(true)}
      />

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Search Hero Section */}
        <section aria-labelledby="search-section-title">
          <h1 id="search-section-title" className="sr-only">
            Lead Discovery Search
          </h1>
          <SearchBar
            onSearch={handleSearch}
            loading={loading}
            activeQuery={activeQuery}
          />
        </section>

        {/* Results / Status Section */}
        <section aria-label="Lead search results">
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
