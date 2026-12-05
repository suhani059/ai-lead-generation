import React from 'react';
import { Sun, Moon, Shield, ExternalLink, Sparkles } from 'lucide-react';

interface Props {
  darkMode: boolean;
  onToggleDarkMode: () => void;
  onOpenRemovalModal: () => void;
  onFocusSearch?: () => void;
}

export const Header: React.FC<Props> = ({
  darkMode,
  onToggleDarkMode,
  onOpenRemovalModal,
  onFocusSearch,
}) => {
  return (
    <header className="border-b border-slate-200/70 dark:border-slate-800 bg-white/80 dark:bg-slate-900/85 backdrop-blur-md transition-colors">
      <div className="px-5 sm:px-8 lg:px-12 h-18 flex items-center justify-between gap-4">
        {/* Left: Brand Logo */}
        <a
          href="#top"
          onClick={(e) => {
            e.preventDefault();
            onFocusSearch?.();
          }}
          className="flex items-center gap-2.5 group focus-visible:outline-none rounded-lg py-1"
        >
          <div className="w-9 h-9 rounded-xl bg-[#5b4cf5] text-white flex items-center justify-center shadow-sm transition-transform duration-200 group-hover:scale-105 shrink-0">
            <Sparkles className="w-4 h-4" aria-hidden="true" />
          </div>
          <span className="font-extrabold text-xl text-slate-900 dark:text-white tracking-tight">
            leadpulse<span className="text-[#5b4cf5]">.</span>
          </span>
        </a>

        {/* Center: Clean Editorial Navigation */}
        <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-7 text-sm font-medium">
          <button
            type="button"
            onClick={onFocusSearch}
            className="relative py-2 text-[#5b4cf5] dark:text-[#818cf8] font-semibold transition-colors"
          >
            <span>Discovery</span>
            <span className="absolute left-0 right-0 bottom-0 h-0.5 rounded-full bg-[#5b4cf5] dark:bg-[#818cf8]" aria-hidden="true" />
          </button>

          <a
            href="#results-workspace"
            className="py-2 text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors"
          >
            Leads
          </a>

          <a
            href="http://127.0.0.1:8000/api/providers/status"
            target="_blank"
            rel="noopener noreferrer"
            className="py-2 text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors inline-flex items-center gap-1"
          >
            <span>Quotas</span>
            <ExternalLink className="w-3 h-3 opacity-60" aria-hidden="true" />
          </a>

          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="py-2 text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white transition-colors inline-flex items-center gap-1"
          >
            <span>API Docs</span>
            <ExternalLink className="w-3 h-3 opacity-60" aria-hidden="true" />
          </a>
        </nav>

        {/* Right: Privacy & Theme Controls */}
        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={onOpenRemovalModal}
            aria-label="Open privacy and data removal request modal"
            className="touch-target px-3 py-2 text-xs font-medium text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors gap-1.5"
            title="Submit a data subject removal request (GDPR/privacy compliance)"
          >
            <Shield className="w-4 h-4 text-slate-500 dark:text-slate-400" aria-hidden="true" />
            <span className="hidden sm:inline">Data Removal</span>
          </button>

          <button
            type="button"
            onClick={onToggleDarkMode}
            aria-label={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
            aria-pressed={darkMode}
            className="touch-target px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-700 transition-all gap-1.5 text-xs font-semibold shadow-2xs"
            title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {darkMode ? (
              <>
                <Sun className="w-4 h-4 text-amber-400" aria-hidden="true" />
                <span className="hidden sm:inline">Light</span>
              </>
            ) : (
              <>
                <Moon className="w-4 h-4 text-[#5b4cf5]" aria-hidden="true" />
                <span className="hidden sm:inline">Dark</span>
              </>
            )}
          </button>
        </div>
      </div>
    </header>
  );
};

export default Header;
