import React from 'react';
import { ExternalLink, ChevronRight, Mail, Building, MapPin } from 'lucide-react';
import type { Lead } from '../types/lead';
import StatusBadge from './StatusBadge';
import ConfidenceMeter from './ConfidenceMeter';

interface Props {
  leads: Lead[];
  onSelectLead: (lead: Lead) => void;
  selectedLeadId?: number;
}

export const ResultsTable: React.FC<Props> = ({
  leads,
  onSelectLead,
  selectedLeadId,
}) => {
  if (leads.length === 0) {
    return null;
  }

  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-2xl shadow-[var(--shadow-card)] overflow-hidden transition-colors animate-fade-in-up">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[720px] text-left border-collapse" role="table">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/50 text-[11px] font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400 select-none">
              <th scope="col" className="py-3.5 pl-6 pr-3">
                Professional
              </th>
              <th scope="col" className="py-3.5 px-3">
                Company & Domain
              </th>
              <th scope="col" className="py-3.5 px-3">
                Location
              </th>
              <th scope="col" className="py-3.5 px-3">
                Email Status
              </th>
              <th scope="col" className="py-3.5 px-3">
                Confidence
              </th>
              <th scope="col" className="py-3.5 pl-3 pr-6 text-right">
                Evidence
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-sm">
            {leads.map((lead, index) => {
              const isSelected = selectedLeadId === lead.id;

              return (
                <tr
                  key={lead.id}
                  onClick={() => onSelectLead(lead)}
                  tabIndex={0}
                  style={{ animationDelay: `${Math.min(index * 45, 360)}ms` }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      onSelectLead(lead);
                    }
                  }}
                  className={`group cursor-pointer transition-all duration-150 animate-fade-in-up focus-visible:outline-none focus-visible:bg-blue-50/70 dark:focus-visible:bg-blue-950/20 ${
                    isSelected
                      ? 'bg-blue-50/80 dark:bg-blue-950/40 border-l-4 border-l-blue-600'
                      : 'hover:bg-blue-50/35 dark:hover:bg-slate-700/40'
                  }`}
                >
                  {/* Professional Name & Title */}
                  <td className="py-4 pl-6 pr-3">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-full bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-200 font-bold text-xs flex items-center justify-center shrink-0 border border-slate-200 dark:border-slate-600">
                        {lead.full_name
                          .split(' ')
                          .map((n) => n[0])
                          .slice(0, 2)
                          .join('')
                          .toUpperCase()}
                      </div>
                      <div>
                        <div className="font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                          <span>{lead.full_name}</span>
                          {lead.public_profile_url && (
                            <a
                              href={lead.public_profile_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              onClick={(e) => e.stopPropagation()}
                              className="text-slate-400 hover:text-blue-600 dark:hover:text-blue-400 p-0.5 rounded touch-target"
                              title="Open public reference profile"
                              aria-label={`Open public reference profile for ${lead.full_name}`}
                            >
                              <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                            </a>
                          )}
                        </div>
                        <div className="text-xs text-slate-500 dark:text-slate-400 line-clamp-1">
                          {lead.job_title}
                        </div>
                      </div>
                    </div>
                  </td>

                  {/* Company & Domain */}
                  <td className="py-4 px-3">
                    <div className="flex items-center gap-1.5 text-slate-900 dark:text-slate-200 font-medium text-xs">
                      <Building className="w-3.5 h-3.5 text-slate-400 shrink-0" aria-hidden="true" />
                      <span className="truncate max-w-[180px]">{lead.company_name}</span>
                    </div>
                    <div className="text-xs text-blue-600 dark:text-blue-400 mt-0.5 font-mono">
                      {lead.company_domain}
                    </div>
                  </td>

                  {/* Location */}
                  <td className="py-4 px-3 text-xs text-slate-600 dark:text-slate-300">
                    <div className="flex items-center gap-1.5">
                      <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" aria-hidden="true" />
                      <span>
                        {lead.location || lead.country || 'Not specified'}
                      </span>
                    </div>
                  </td>

                  {/* Email & Field Status Badge */}
                  <td className="py-4 px-3">
                    <div className="flex items-center gap-2">
                      <StatusBadge status={lead.email_status} size="sm" />
                    </div>
                    {lead.email ? (
                      <div className="text-xs text-slate-600 dark:text-slate-400 font-mono mt-1 flex items-center gap-1">
                        <Mail className="w-3 h-3 text-slate-400" aria-hidden="true" />
                        <span>{lead.email}</span>
                      </div>
                    ) : (
                      <div className="text-[11px] text-slate-400 dark:text-slate-500 italic mt-0.5">
                        On-demand check available
                      </div>
                    )}
                  </td>

                  {/* Confidence Score Pill */}
                  <td className="py-4 px-3">
                    <ConfidenceMeter
                      score={lead.confidence_score}
                      breakdown={lead.confidence_breakdown}
                      compact={true}
                    />
                  </td>

                  {/* Evidence Drawer Button */}
                  <td className="py-4 pl-3 pr-6 text-right">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelectLead(lead);
                      }}
                      className="touch-target px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-semibold text-slate-700 dark:text-slate-200 group-hover:border-blue-300 group-hover:text-blue-700 dark:group-hover:border-blue-600 dark:group-hover:text-blue-300 transition-all inline-flex items-center gap-1 shadow-2xs"
                      title="Inspect evidence snippets and scoring audit"
                      aria-label={`View evidence for ${lead.full_name}`}
                    >
                      <span>Evidence</span>
                      <ChevronRight className="w-3.5 h-3.5 transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default ResultsTable;
