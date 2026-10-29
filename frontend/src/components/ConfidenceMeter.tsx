import React from 'react';
import { ShieldCheck, Info } from 'lucide-react';
import type { ConfidenceBreakdown } from '../types/lead';

interface Props {
  score: number; // 0.0 to 1.0
  breakdown?: ConfidenceBreakdown;
  compact?: boolean;
}

export const ConfidenceMeter: React.FC<Props> = ({ score, breakdown, compact = false }) => {
  const percentage = Math.round(score * 100);

  let barColor = 'bg-blue-600';
  let badgeColor = 'text-blue-700 bg-blue-50 border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800';

  if (percentage >= 80) {
    barColor = 'bg-emerald-600';
    badgeColor = 'text-emerald-700 bg-emerald-50 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-800';
  } else if (percentage >= 60) {
    barColor = 'bg-blue-600';
    badgeColor = 'text-blue-700 bg-blue-50 border-blue-200 dark:bg-blue-950/40 dark:text-blue-300 dark:border-blue-800';
  } else if (percentage >= 40) {
    barColor = 'bg-amber-600';
    badgeColor = 'text-amber-700 bg-amber-50 border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800';
  } else {
    barColor = 'bg-slate-500';
    badgeColor = 'text-slate-700 bg-slate-100 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700';
  }

  if (compact) {
    return (
      <div className="flex items-center gap-2">
        <span
          className={`inline-flex items-center gap-1 font-semibold text-xs px-2 py-0.5 rounded-full border ${badgeColor}`}
          title={breakdown?.explanation || `Confidence score: ${percentage}%`}
        >
          <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" />
          {percentage}%
        </span>
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="flex items-center justify-between mb-1.5">
        <div className="flex items-center gap-1.5 text-xs font-medium text-slate-700 dark:text-slate-300">
          <ShieldCheck className="w-4 h-4 text-slate-500 dark:text-slate-400" aria-hidden="true" />
          <span>Confidence Score</span>
        </div>
        <span className={`text-xs font-bold px-2 py-0.5 rounded-full border ${badgeColor}`}>
          {percentage}%
        </span>
      </div>

      <div
        role="progressbar"
        aria-valuenow={percentage}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Confidence score: ${percentage}%`}
        className="w-full bg-slate-200 dark:bg-slate-700 rounded-full h-2 overflow-hidden"
      >
        <div
          className={`h-2 rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${percentage}%` }}
        />
      </div>

      {breakdown && (
        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 leading-relaxed flex items-start gap-1">
          <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-slate-400" aria-hidden="true" />
          <span>{breakdown.explanation}</span>
        </p>
      )}
    </div>
  );
};

export default ConfidenceMeter;
