import React from 'react';
import { Search, Loader2, AlertCircle, Sparkles, ShieldCheck } from 'lucide-react';

interface Props {
  type: 'initial' | 'loading' | 'empty' | 'error';
  message?: string;
  onRetry?: () => void;
}

export const EmptyState: React.FC<Props> = ({ type, message, onRetry }) => {
  if (type === 'loading') {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-14 h-14 rounded-2xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 mx-auto flex items-center justify-center shadow-xs">
          <Loader2 className="w-7 h-7 animate-spin" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Discovering Public Leads
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 max-w-sm mx-auto">
            Parsing intent, routing to public company portals, extracting verbatim snippets, and computing confidence scores...
          </p>
        </div>
      </div>
    );
  }

  if (type === 'empty') {
    return (
      <div className="py-20 text-center space-y-4 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-8 shadow-xs">
        <div className="w-12 h-12 rounded-xl bg-slate-100 dark:bg-slate-700 text-slate-500 dark:text-slate-400 mx-auto flex items-center justify-center">
          <Search className="w-6 h-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            No matching leads discovered
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            {message || 'Try widening your query or searching for broader role titles like "HR", "Software Engineer", or "VP of Engineering".'}
          </p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="touch-target px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-xs"
          >
            Clear Filters
          </button>
        )}
      </div>
    );
  }

  if (type === 'error') {
    return (
      <div className="py-16 text-center space-y-4 bg-rose-50 dark:bg-rose-950/30 rounded-2xl border border-rose-200 dark:border-rose-800 p-8">
        <div className="w-12 h-12 rounded-xl bg-rose-100 dark:bg-rose-900 text-rose-600 dark:text-rose-300 mx-auto flex items-center justify-center">
          <AlertCircle className="w-6 h-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Search Request Failed
          </h3>
          <p className="text-xs text-slate-600 dark:text-slate-400 max-w-md mx-auto">
            {message || 'An error occurred during discovery. Please check backend connection and retry.'}
          </p>
        </div>
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="touch-target px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold shadow-xs"
          >
            Try Again
          </button>
        )}
      </div>
    );
  }

  // Initial State: SaaS Feature Highlights
  return (
    <div className="py-12 max-w-3xl mx-auto text-center space-y-8">
      <div className="space-y-2">
        <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white tracking-tight">
          AI-Powered B2B Discovery with Verifiable Evidence
        </h2>
        <p className="text-sm text-slate-600 dark:text-slate-400 max-w-xl mx-auto leading-relaxed">
          Search for roles across public corporate registries, team directories, and newsrooms. Every lead is grounded in verbatim page citations.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-left">
        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-xs">
          <div className="p-2 rounded-lg bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 w-fit mb-2">
            <ShieldCheck className="w-5 h-5" aria-hidden="true" />
          </div>
          <h3 className="text-xs font-bold text-slate-900 dark:text-white mb-1">
            Zero Fabrications
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Every title, company, and location must be corroborated by a public URL and quote excerpt.
          </p>
        </div>

        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-xs">
          <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 w-fit mb-2">
            <Sparkles className="w-5 h-5" aria-hidden="true" />
          </div>
          <h3 className="text-xs font-bold text-slate-900 dark:text-white mb-1">
            Explainable Confidence
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Transparent scoring breakdown based on source reliability, title alignment, and domain corroboration.
          </p>
        </div>

        <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-xs">
          <div className="p-2 rounded-lg bg-amber-50 dark:bg-amber-950 text-amber-600 dark:text-amber-400 w-fit mb-2">
            <Search className="w-5 h-5" aria-hidden="true" />
          </div>
          <h3 className="text-xs font-bold text-slate-900 dark:text-white mb-1">
            On-Demand Email
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
            Real-time MX check and provider validation executed strictly on your request.
          </p>
        </div>
      </div>
    </div>
  );
};

export default EmptyState;
