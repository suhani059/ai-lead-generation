import React from 'react';
import { Filter, RotateCcw } from 'lucide-react';

interface Props {
  textFilter: string;
  onTextFilterChange: (val: string) => void;
  selectedCountry: string;
  onCountryChange: (val: string) => void;
  selectedRoleFamily: string;
  onRoleFamilyChange: (val: string) => void;
  minConfidence: number;
  onMinConfidenceChange: (val: number) => void;
  onReset: () => void;
  totalCount: number;
  filteredCount: number;
}

export const FilterBar: React.FC<Props> = ({
  textFilter,
  onTextFilterChange,
  selectedCountry,
  onCountryChange,
  selectedRoleFamily,
  onRoleFamilyChange,
  minConfidence,
  onMinConfidenceChange,
  onReset,
  totalCount,
  filteredCount,
}) => {
  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-4 shadow-sm mb-6 transition-colors">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Left: Filter Controls */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400">
            <Filter className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Filters:</span>
          </div>

          {/* Quick Sub-filter Search */}
          <input
            type="text"
            value={textFilter}
            onChange={(e) => onTextFilterChange(e.target.value)}
            placeholder="Filter by name, company..."
            className="text-xs px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
          />

          {/* Country Filter */}
          <select
            value={selectedCountry}
            onChange={(e) => onCountryChange(e.target.value)}
            aria-label="Filter by country"
            className="text-xs px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
          >
            <option value="">All Countries</option>
            <option value="India">India</option>
            <option value="United States">United States</option>
            <option value="United Kingdom">United Kingdom</option>
            <option value="Global">Global</option>
          </select>

          {/* Role Family Filter */}
          <select
            value={selectedRoleFamily}
            onChange={(e) => onRoleFamilyChange(e.target.value)}
            aria-label="Filter by role family"
            className="text-xs px-3 py-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
          >
            <option value="">All Roles</option>
            <option value="Human Resources">Human Resources</option>
            <option value="Engineering">Engineering</option>
            <option value="Sales">Sales</option>
            <option value="Marketing">Marketing</option>
            <option value="Finance">Finance</option>
            <option value="Executive">Executive</option>
          </select>

          {/* Min Confidence Threshold */}
          <div className="flex items-center gap-2 px-2 py-1 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg">
            <label htmlFor="min-conf-select" className="text-xs text-slate-500 dark:text-slate-400">
              Min Score:
            </label>
            <select
              id="min-conf-select"
              value={minConfidence}
              onChange={(e) => onMinConfidenceChange(Number(e.target.value))}
              className="text-xs bg-transparent text-slate-900 dark:text-white font-medium outline-none"
            >
              <option value={0}>Any (0%+)</option>
              <option value={0.5}>50%+</option>
              <option value={0.7}>70%+</option>
              <option value={0.85}>85%+</option>
            </select>
          </div>

          {/* Reset Filters */}
          {(textFilter || selectedCountry || selectedRoleFamily || minConfidence > 0) && (
            <button
              type="button"
              onClick={onReset}
              className="touch-target px-2.5 py-1 text-xs text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white flex items-center gap-1 rounded hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
              title="Reset all applied filters"
            >
              <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Reset</span>
            </button>
          )}
        </div>

        {/* Right: Counter Badge */}
        <div className="text-xs font-medium text-slate-500 dark:text-slate-400 shrink-0">
          Showing <span className="font-bold text-slate-900 dark:text-white">{filteredCount}</span> of{' '}
          <span>{totalCount}</span> leads
        </div>
      </div>
    </div>
  );
};

export default FilterBar;
