import React from 'react';
import { Sun, Moon, Shield, ExternalLink, Sparkles } from 'lucide-react';

interface Props {
  darkMode: boolean;
  onToggleDarkMode: () => void;
  onOpenRemovalModal: () => void;
}

export const Header: React.FC<Props> = ({
  darkMode,
  onToggleDarkMode,
  onOpenRemovalModal,
}) => {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 backdrop-blur-sm transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand Logo & Name */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-blue-600 dark:bg-blue-500 text-white flex items-center justify-center shadow-sm">
            <Sparkles className="w-5 h-5" aria-hidden="true" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg text-slate-900 dark:text-white tracking-tight">
                LeadPulse
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded bg-blue-100 text-blue-700 dark:bg-blue-900/60 dark:text-blue-300">
                MVP
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">
              Verifiable B2B Intelligence & Provenance
            </p>
          </div>
        </div>

        {/* Right Actions: API Docs, Privacy Removal, Theme Toggle */}
        <div className="flex items-center gap-2">
          {/* OpenAPI Docs Link */}
          <a
            href="http://localhost:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="touch-target px-3 py-2 text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors gap-1.5"
            title="Open backend Swagger OpenAPI interactive documentation"
          >
            <span>API Docs</span>
            <ExternalLink className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
          </a>

          {/* Privacy & Removal Request Button */}
          <button
            type="button"
            onClick={onOpenRemovalModal}
            className="touch-target px-3 py-2 text-xs font-medium text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors gap-1.5"
            title="Submit a data subject removal request (GDPR/privacy compliance)"
          >
            <Shield className="w-4 h-4 text-slate-500" aria-hidden="true" />
            <span className="hidden md:inline">Data Removal</span>
          </button>

          {/* Dark Mode Toggle */}
          <button
            type="button"
            onClick={onToggleDarkMode}
            aria-label={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
            className="touch-target p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            {darkMode ? (
              <Sun className="w-5 h-5 text-amber-400" aria-hidden="true" />
            ) : (
              <Moon className="w-5 h-5 text-slate-600" aria-hidden="true" />
            )}
          </button>
        </div>
      </div>
    </header>
  );
};

export default Header;
