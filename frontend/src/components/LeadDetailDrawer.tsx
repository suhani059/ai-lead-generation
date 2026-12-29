import React, { useState, useEffect } from 'react';
import {
  X,
  ExternalLink,
  ShieldCheck,
  Building,
  Mail,
  MapPin,
  Calendar,
  CheckCircle,
  FileText,
  Loader2,
} from 'lucide-react';
import type { Lead } from '../types/lead';
import StatusBadge from './StatusBadge';
import ConfidenceMeter from './ConfidenceMeter';
import { verifyEmail } from '../services/api';

interface Props {
  lead: Lead | null;
  onClose: () => void;
  onLeadUpdated?: (updatedLead: Lead) => void;
}

export const LeadDetailDrawer: React.FC<Props> = ({
  lead,
  onClose,
  onLeadUpdated,
}) => {
  const [verifying, setVerifying] = useState(false);
  const [verificationFeedback, setVerificationFeedback] = useState<string | null>(null);

  // Reset verification message when selecting a new lead
  useEffect(() => {
    setVerificationFeedback(null);
  }, [lead?.id]);

  // Close on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!lead) return null;

  const handleVerifyEmail = async () => {
    setVerifying(true);
    setVerificationFeedback(null);
    try {
      const result = await verifyEmail(lead.id);
      const updated: Lead = {
        ...lead,
        email: result.email || lead.email,
        email_status: result.email_status,
      };
      const note =
        result.details?.status_note ||
        (result.mx_valid
          ? 'domain accepts mail, mailbox unconfirmed'
          : 'no MX records found for domain');
      setVerificationFeedback(`${note} (${result.provider}).`);
      if (onLeadUpdated) {
        onLeadUpdated(updated);
      }
    } catch (err: any) {
      setVerificationFeedback(err.message || 'Email check failed.');
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 overflow-hidden bg-slate-900/40 backdrop-blur-xs flex justify-end transition-opacity"
      role="dialog"
      aria-modal="true"
      aria-labelledby="drawer-lead-title"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl bg-white dark:bg-slate-900 h-full shadow-2xl flex flex-col border-l border-slate-200 dark:border-slate-800 transition-colors overflow-y-auto animate-slide-in-right"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Drawer Header */}
        <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-start justify-between bg-slate-50/50 dark:bg-slate-800/40">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                Lead Evidence & Provenance
              </span>
            </div>
            <h2
              id="drawer-lead-title"
              className="text-xl font-bold text-slate-900 dark:text-white"
            >
              {lead.full_name}
            </h2>
            <p className="text-sm text-slate-600 dark:text-slate-300 font-medium">
              {lead.job_title}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close panel"
            className="touch-target p-2 text-slate-400 hover:text-slate-700 dark:hover:text-white rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        {/* Drawer Content */}
        <div className="p-6 space-y-6 flex-1">
          {/* Company & Domain Card */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800/60 shadow-xs">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                <Building className="w-4 h-4 text-slate-400" aria-hidden="true" />
                <span>Company Affiliation</span>
              </span>
              {lead.company_website && (
                <a
                  href={lead.company_website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1 touch-target"
                >
                  <span>Visit website</span>
                  <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
                </a>
              )}
            </div>
            <div className="text-base font-bold text-slate-900 dark:text-white">
              {lead.company_name}
            </div>
            <div className="text-xs font-mono text-slate-500 dark:text-slate-400 mt-0.5">
              Domain: {lead.company_domain}
            </div>
            <div className="flex items-center gap-2 mt-3 text-xs text-slate-600 dark:text-slate-300">
              <MapPin className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
              <span>{lead.location || lead.country || 'Location unverified'}</span>
            </div>
          </div>

          {/* Explainable Confidence Score Section */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/75 dark:bg-slate-800/40">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-3 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" aria-hidden="true" />
              <span>Heuristic Confidence Audit</span>
            </h3>

            <ConfidenceMeter
              score={lead.confidence_score}
              breakdown={lead.confidence_breakdown}
              compact={false}
            />

            {lead.confidence_breakdown && (
              <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs border-t border-slate-200 dark:border-slate-700 pt-3">
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                  <span className="text-slate-500 block">Source Reliability</span>
                  <span className="font-bold text-slate-900 dark:text-white">
                    {Math.round(lead.confidence_breakdown.source_reliability * 100)}%
                  </span>
                </div>
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                  <span className="text-slate-500 block">Title Intent Match</span>
                  <span className="font-bold text-slate-900 dark:text-white">
                    {Math.round(lead.confidence_breakdown.title_match_score * 100)}%
                  </span>
                </div>
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                  <span className="text-slate-500 block">Corroborating Domains</span>
                  <span className="font-bold text-slate-900 dark:text-white">
                    {lead.confidence_breakdown.independent_sources_count} distinct source(s)
                  </span>
                </div>
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                  <span className="text-slate-500 block">Recency Rating</span>
                  <span className="font-bold text-slate-900 dark:text-white">
                    {Math.round(lead.confidence_breakdown.recency_score * 100)}%
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Field Verification Label Status */}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-2.5">
              Field Verification Labels
            </h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 flex items-center justify-between">
                <span className="text-slate-600 dark:text-slate-400">Full Name</span>
                <StatusBadge status={lead.field_labels?.full_name || 'verified'} size="sm" />
              </div>
              <div className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 flex items-center justify-between">
                <span className="text-slate-600 dark:text-slate-400">Job Title</span>
                <StatusBadge status={lead.field_labels?.job_title || 'verified'} size="sm" />
              </div>
              <div className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 flex items-center justify-between">
                <span className="text-slate-600 dark:text-slate-400">Company Name</span>
                <StatusBadge status={lead.field_labels?.company_name || 'verified'} size="sm" />
              </div>
              <div className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 flex items-center justify-between">
                <span className="text-slate-600 dark:text-slate-400">Company Domain</span>
                <StatusBadge status={lead.field_labels?.company_domain || 'verified'} size="sm" />
              </div>
              <div className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 flex items-center justify-between col-span-2">
                <span className="text-slate-600 dark:text-slate-400">Professional Email</span>
                <StatusBadge status={lead.email_status} size="sm" />
              </div>
            </div>
          </div>

          {/* On-Demand Email Verification Action */}
          <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800 shadow-xs">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-300 block">
                  On-Demand Email Verification
                </span>
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  Performs real-time MX check & provider query.
                </span>
              </div>

              <button
                type="button"
                onClick={handleVerifyEmail}
                disabled={verifying || lead.email_status === 'verified'}
                className="touch-target px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:bg-slate-200 dark:disabled:bg-slate-700 text-white disabled:text-slate-400 text-xs font-semibold transition-colors flex items-center gap-1.5"
              >
                {verifying ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin" aria-hidden="true" />
                    <span>Checking...</span>
                  </>
                ) : lead.email_status === 'verified' ? (
                  <>
                    <CheckCircle className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Verified</span>
                  </>
                ) : (
                  <>
                    <Mail className="w-3.5 h-3.5" aria-hidden="true" />
                    <span>Verify Now</span>
                  </>
                )}
              </button>
            </div>

            {verificationFeedback && (
              <p className="mt-2 text-xs text-emerald-700 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 p-2 rounded border border-emerald-200 dark:border-emerald-800">
                {verificationFeedback}
              </p>
            )}
          </div>

          {/* Verbatim Source Evidence Cards */}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 mb-3 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-slate-400" aria-hidden="true" />
              <span>Verbatim Public Source Citations ({lead.sources?.length || 0})</span>
            </h3>

            <div className="space-y-3">
              {lead.sources && lead.sources.length > 0 ? (
                lead.sources.map((src, idx) => (
                  <div
                    key={idx}
                    className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800/80 shadow-2xs"
                  >
                    <div className="flex items-center justify-between text-xs mb-1.5">
                      <span className="font-semibold text-slate-900 dark:text-white truncate max-w-[280px]">
                        {src.source_name}
                      </span>
                      <StatusBadge status={src.confidence_label} size="sm" />
                    </div>

                    {/* Excerpt Quote */}
                    <blockquote className="border-l-2 border-blue-500 pl-3 py-1 my-2 text-xs italic text-slate-700 dark:text-slate-300 bg-slate-50 dark:bg-slate-900/50 rounded-r">
                      "{src.snippet}"
                    </blockquote>

                    <div className="flex items-center justify-between mt-2 pt-2 border-t border-slate-100 dark:border-slate-700/50 text-[11px] text-slate-500">
                      <div className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" aria-hidden="true" />
                        <span>Observed: {new Date(src.observed_at).toLocaleDateString()}</span>
                      </div>

                      <a
                        href={src.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1 touch-target"
                      >
                        <span>View Source</span>
                        <ExternalLink className="w-3 h-3" aria-hidden="true" />
                      </a>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-slate-500 italic">No external snippets recorded.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LeadDetailDrawer;
