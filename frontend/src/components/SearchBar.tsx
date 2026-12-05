import React, { useState } from 'react';
import { Search, Loader2, ArrowLeft, ArrowRight, Mouse } from 'lucide-react';
import HeroIllustration from './HeroIllustration';

interface Props {
  onSearch: (query: string) => void;
  loading: boolean;
  activeQuery?: string;
  inputRef?: React.RefObject<HTMLInputElement | null>;
}

const EXAMPLE_QUERIES = [
  'Find HR Managers at technology companies in India',
  'Find VP of People Operations in United States',
  'Find Software Engineers in Bengaluru',
  'Find Chief Technology Officers in India',
];

const HERO_FEATURES = [
  {
    code: '01',
    title: 'Plain-English Query Parsing',
    detail: 'Extracts role, seniority, industry, and country automatically.',
  },
  {
    code: '02',
    title: 'Multi-API Quota Fallback',
    detail: 'Hunter.io primary with automatic Apollo failover and zero surprise charges.',
  },
  {
    code: '03',
    title: 'Anti-Merge & Evidence Scoring',
    detail: 'Every lead carries verbatim citations and a 5-factor trust score.',
  },
  {
    code: '04',
    title: 'On-Demand Email Check',
    detail: 'MX verification only on request with clear verified vs. inferred labels.',
  },
];

export const SearchBar: React.FC<Props> = ({
  onSearch,
  loading,
  activeQuery = '',
  inputRef,
}) => {
  const [query, setQuery] = useState(activeQuery);
  const [featureIndex, setFeatureIndex] = useState(0);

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

  const prevFeature = () => {
    setFeatureIndex((i) => (i - 1 + HERO_FEATURES.length) % HERO_FEATURES.length);
  };

  const nextFeature = () => {
    setFeatureIndex((i) => (i + 1) % HERO_FEATURES.length);
  };

  const activeFeature = HERO_FEATURES[featureIndex];

  return (
    <div className="px-5 sm:px-8 lg:px-12 pt-8 sm:pt-12 pb-6">
      {/* Two-Column Split Editorial Hero */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-6 items-center">
        {/* Left Column: Headline, Copy, Search Input & Chips */}
        <div className="lg:col-span-6 space-y-6 animate-fade-in-up">
          <div className="inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-[#5b4cf5] dark:text-[#818cf8]">
            <span className="w-2 h-2 bg-rose-500 inline-block rounded-[2px]" aria-hidden="true" />
            <span>Verifiable B2B Lead Intelligence</span>
          </div>

          <h1
            id="lead-search-hero"
            className="text-4xl sm:text-5xl font-extrabold text-slate-900 dark:text-white tracking-tight leading-[1.08]"
          >
            Discover Verified{' '}
            <span className="block">Decision-Makers.</span>
          </h1>

          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-300 max-w-lg leading-relaxed">
            Search in plain English to find professionals with real source citations, explainable confidence scores, and on-demand email verification.
          </p>

          {/* Elevated Search Form */}
          <form onSubmit={handleSubmit} className="max-w-xl">
            <label htmlFor="lead-search-input" className="sr-only">
              Natural Language Lead Query
            </label>

            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-[0_12px_30px_-10px_rgba(91,76,245,0.18)] focus-within:border-[#5b4cf5] focus-within:ring-4 focus-within:ring-[#5b4cf5]/15 transition-all p-1.5">
              <div className="flex items-center flex-1 min-w-0">
                <div className="pl-3 pr-2 text-slate-400 dark:text-slate-500 flex items-center pointer-events-none shrink-0">
                  <Search className="w-4 h-4" aria-hidden="true" />
                </div>
                <input
                  ref={inputRef}
                  id="lead-search-input"
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  disabled={loading}
                  placeholder="Find HR Managers at tech companies in India..."
                  className="w-full min-h-[44px] bg-transparent text-sm text-slate-900 dark:text-white placeholder-slate-400 dark:placeholder-slate-500 outline-none px-1"
                />
              </div>

              <button
                type="submit"
                disabled={loading || !query.trim()}
                className="touch-target px-6 py-2.5 rounded-xl bg-[#5b4cf5] hover:bg-[#4838e8] active:scale-[0.99] disabled:bg-slate-200 disabled:text-slate-500 dark:disabled:bg-slate-700 dark:disabled:text-slate-400 text-white font-semibold text-sm transition-all duration-150 flex items-center justify-center gap-2 shadow-[0_8px_18px_-6px_rgba(91,76,245,0.55)] shrink-0"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                    <span>Searching...</span>
                  </>
                ) : (
                  <span>Discover Leads</span>
                )}
              </button>
            </div>
          </form>

          {/* Suggestion Pills */}
          <div className="flex items-center gap-2 flex-wrap pt-1">
            <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
              Try:
            </span>
            {EXAMPLE_QUERIES.map((example) => (
              <button
                key={example}
                type="button"
                onClick={() => handleChipClick(example)}
                disabled={loading}
                className="min-h-[36px] text-xs px-3 py-1.5 rounded-full border border-slate-200/90 dark:border-slate-700 bg-white/90 dark:bg-slate-800 hover:border-[#5b4cf5]/50 hover:bg-[#f1effe] dark:hover:bg-slate-700 hover:-translate-y-0.5 text-slate-700 dark:text-slate-300 transition-all duration-150 shadow-2xs text-left"
              >
                {example}
              </button>
            ))}
          </div>
        </div>

        {/* Right Column: Clay-3D Inspired Animated Illustration */}
        <div className="lg:col-span-6 flex items-center justify-center">
          <HeroIllustration />
        </div>
      </div>

      {/* Bottom Micro-Stepper Bar (Matching Reference Layout) */}
      <div className="mt-8 pt-5 border-t border-slate-200/70 dark:border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs">
        <a
          href="#results-workspace"
          className="inline-flex items-center gap-2.5 font-bold uppercase tracking-[0.12em] text-slate-700 dark:text-slate-300 hover:text-[#5b4cf5] transition-colors"
        >
          <span className="w-7 h-7 rounded-full border border-slate-300 dark:border-slate-700 flex items-center justify-center">
            <Mouse className="w-3.5 h-3.5" aria-hidden="true" />
          </span>
          <span>Explore Now</span>
        </a>

        <div className="flex items-center gap-3 text-slate-600 dark:text-slate-300">
          <span className="font-bold text-slate-900 dark:text-white">
            {activeFeature.title}:
          </span>
          <span className="hidden md:inline text-slate-500 dark:text-slate-400">
            {activeFeature.detail}
          </span>
        </div>

        <div className="flex items-center gap-3 self-end sm:self-auto">
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={prevFeature}
              aria-label="Previous platform capability"
              className="touch-target rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <ArrowLeft className="w-4 h-4" aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={nextFeature}
              aria-label="Next platform capability"
              className="touch-target rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>
          <div className="font-bold text-slate-900 dark:text-white tabular-nums">
            {activeFeature.code}{' '}
            <span className="text-slate-400 font-medium">. 0{HERO_FEATURES.length}</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SearchBar;
