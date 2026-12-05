import React from 'react';
import { Search, AlertCircle, Sparkles, ShieldCheck, CheckCircle2, MailCheck } from 'lucide-react';

interface Props {
  type: 'initial' | 'loading' | 'empty' | 'error';
  message?: string;
  onRetry?: () => void;
}

const PIPELINE_STEPS = [
  'Parsing query intent',
  'Querying compliant providers',
  'Resolving entities & scoring evidence',
];

export const EmptyState: React.FC<Props> = ({ type, message, onRetry }) => {
  if (type === 'loading') {
    return (
      <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-2xl p-6 sm:p-8 shadow-sm space-y-6 animate-fade-in-up">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-700 pb-5">
          <div className="space-y-1">
            <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <span className="inline-block w-2.5 h-2.5 rounded-full bg-blue-600 animate-ping" aria-hidden="true" />
              <span>Discovering &amp; Scoring B2B Leads...</span>
            </h2>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Checking cache, provider quotas, entity deduplication, and source citations.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {PIPELINE_STEPS.map((step, i) => (
              <span
                key={step}
                className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800"
              >
                <CheckCircle2 className={`w-3.5 h-3.5 ${i === 2 ? 'animate-pulse' : ''}`} aria-hidden="true" />
                <span>{step}</span>
              </span>
            ))}
          </div>
        </div>

        {/* Animated Shimmer Skeleton Rows */}
        <div className="space-y-4" aria-hidden="true">
          {[0, 1, 2, 3].map((row) => (
            <div key={row} className="flex items-center justify-between gap-4 py-2">
              <div className="flex items-center gap-3 flex-1">
                <div className="w-10 h-10 rounded-full skeleton-shimmer shrink-0" />
                <div className="space-y-2 flex-1 max-w-xs">
                  <div className="h-3.5 rounded skeleton-shimmer w-3/4" />
                  <div className="h-2.5 rounded skeleton-shimmer w-1/2" />
                </div>
              </div>
              <div className="hidden md:block h-3.5 rounded skeleton-shimmer w-32" />
              <div className="hidden sm:block h-6 rounded-full skeleton-shimmer w-24" />
              <div className="h-8 rounded-lg skeleton-shimmer w-20" />
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (type === 'empty') {
    return (
      <div className="py-16 text-center space-y-4 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-8 shadow-sm animate-fade-in-up">
        <div className="w-12 h-12 rounded-xl bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300 mx-auto flex items-center justify-center">
          <Search className="w-6 h-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h2 className="text-base font-bold text-slate-900 dark:text-white">
            No matching leads discovered
          </h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 max-w-md mx-auto">
            {message || 'Try widening your query or searching for broader role titles like "HR", "Software Engineer", or "VP of Engineering".'}
          </p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="touch-target px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-xs transition-colors"
          >
            Clear Filters
          </button>
        )}
      </div>
    );
  }

  if (type === 'error') {
    return (
      <div className="py-14 text-center space-y-4 bg-rose-50 dark:bg-rose-950/30 rounded-2xl border border-rose-200 dark:border-rose-800 p-8 animate-fade-in-up">
        <div className="w-12 h-12 rounded-xl bg-rose-100 dark:bg-rose-900 text-rose-700 dark:text-rose-300 mx-auto flex items-center justify-center">
          <AlertCircle className="w-6 h-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h2 className="text-base font-bold text-slate-900 dark:text-white">
            Search Request Failed
          </h2>
          <p className="text-xs text-slate-700 dark:text-slate-300 max-w-md mx-auto">
            {message || 'An error occurred during discovery. Please check backend connection and retry.'}
          </p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="touch-target px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold shadow-xs transition-colors"
          >
            Try Again
          </button>
        )}
      </div>
    );
  }

  // Initial State: Clean Light-First Feature Cards
  return (
    <div className="py-6 max-w-4xl mx-auto">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-left">
        <div
          className="p-5 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
          style={{ animationDelay: '60ms' }}
        >
          <div className="p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-400 w-fit mb-3 border border-emerald-200/70 dark:border-emerald-800">
            <ShieldCheck className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
            Zero Fabrications
          </h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Every title, company, and location is backed by a source URL and quote excerpt, clearly labeled verified or inferred.
          </p>
        </div>

        <div
          className="p-5 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
          style={{ animationDelay: '140ms' }}
        >
          <div className="p-2.5 rounded-xl bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-400 w-fit mb-3 border border-blue-200/70 dark:border-blue-800">
            <Sparkles className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
            Explainable Confidence
          </h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Transparent 5-factor scoring breakdown covering source reliability, title match, corroboration, and recency.
          </p>
        </div>

        <div
          className="p-5 rounded-2xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-[var(--shadow-card)] hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 animate-fade-in-up"
          style={{ animationDelay: '220ms' }}
        >
          <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950 text-amber-700 dark:text-amber-400 w-fit mb-3 border border-amber-200/70 dark:border-amber-800">
            <MailCheck className="w-5 h-5" aria-hidden="true" />
          </div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white mb-1">
            On-Demand Email Check
          </h2>
          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            MX domain verification executed strictly on your click and cached cleanly to avoid wasted quota.
          </p>
        </div>
      </div>
    </div>
  );
};

export default EmptyState;
