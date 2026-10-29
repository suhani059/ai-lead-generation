import React, { useState } from 'react';
import { Search, Loader2, Sparkles } from 'lucide-react';

interface Props {
  onSearch: (query: string) => void;
  loading: boolean;
  activeQuery?: string;
}

const EXAMPLE_QUERIES = [
  'Find HR Managers at technology companies in India',
  'Find VP of People Operations in United States',
  'Find Software Engineers in Bengaluru',
  'Find Chief Technology Officers in India',
];

export const SearchBar: React.FC<Props> = ({ onSearch, loading, activeQuery = '' }) => {
  const [query, setQuery] = useState(activeQuery);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = query.trim();
    if (clean && !loading) {
      onSearch(clean);
    }
  };

  const handleChipClick = (example: string) => {
    setQuery(example);
    onSearch(example);
  };

  return (
    <div className="w-full max-w-4xl mx-auto">
      <form onSubmit={handleSubmit} className="relative">
        <label htmlFor="lead-search-input" className="sr-only">
          Natural Language Lead Query
        </label>

        <div className="flex items-center rounded-2xl border-2 border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-md focus-within:border-blue-600 dark:focus-within:border-blue-500 focus-within:ring-4 focus-within:ring-blue-100 dark:focus-within:ring-blue-950/40 transition-all overflow-hidden p-1.5">
          <div className="pl-3.5 pr-2 text-slate-400 dark:text-slate-500 flex items-center pointer-events-none">
            <Search className="w-5 h-5" aria-hidden="true" />
          </div>

          <input
            id="lead-search-input"
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={loading}
            placeholder="Try: 'Find HR Managers at technology companies in India'..."
            className="w-full min-h-[44px] bg-transparent text-sm sm:text-base text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 outline-none px-2"
          />

          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="touch-target px-5 sm:px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 dark:disabled:bg-slate-700 text-white font-medium text-sm transition-all flex items-center gap-2 shadow-sm shrink-0"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                <span>Searching...</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" aria-hidden="true" />
                <span>Discover Leads</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Suggestion Prompt Chips */}
      <div className="mt-3.5 flex items-center gap-2 flex-wrap">
        <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 flex items-center gap-1">
          Suggestions:
        </span>
        {EXAMPLE_QUERIES.map((example) => (
          <button
            key={example}
            type="button"
            onClick={() => handleChipClick(example)}
            disabled={loading}
            className="text-xs px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-700 bg-white/80 dark:bg-slate-800/80 hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 transition-colors text-left"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  );
};

export default SearchBar;
