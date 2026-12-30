import React, { useState } from 'react';
import { X, Shield, CheckCircle, Loader2 } from 'lucide-react';
import { submitRemovalRequest } from '../services/api';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export const RemovalModal: React.FC<Props> = ({ isOpen, onClose }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [profileUrl, setProfileUrl] = useState('');
  const [reason, setReason] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submittedStatus, setSubmittedStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !reason.trim()) {
      setError('Name and reason are required fields.');
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      const res = await submitRemovalRequest({
        subject_name: name.trim(),
        subject_email: email.trim() || undefined,
        subject_profile_url: profileUrl.trim() || undefined,
        reason: reason.trim(),
      });
      setSubmittedStatus(res.status);
    } catch (err: any) {
      setError(err.message || 'Failed to submit removal request');
    } finally {
      setSubmitting(false);
    }
  };

  const handleResetAndClose = () => {
    setName('');
    setEmail('');
    setProfileUrl('');
    setReason('');
    setSubmittedStatus(null);
    setError(null);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="removal-modal-title"
    >
      <div className="bg-white dark:bg-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-slate-200 dark:border-slate-700 transition-colors">
        <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-700">
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400">
              <Shield className="w-5 h-5" aria-hidden="true" />
            </div>
            <div>
              <h2
                id="removal-modal-title"
                className="text-lg font-bold text-slate-900 dark:text-white"
              >
                Data Subject Removal
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Right-to-Erasure (GDPR / CCPA / Privacy Compliance)
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleResetAndClose}
            aria-label="Close dialog"
            className="touch-target p-2 text-slate-400 hover:text-slate-700 dark:hover:text-white rounded-lg"
          >
            <X className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>

        {submittedStatus ? (
          <div className="py-8 text-center space-y-3">
            <div className="w-12 h-12 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 mx-auto flex items-center justify-center">
              <CheckCircle className="w-6 h-6" aria-hidden="true" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              {submittedStatus === 'processed'
                ? 'Removal Request Processed'
                : submittedStatus === 'no_match_manual_review'
                  ? 'Logged for Manual Review'
                  : 'Routed to Admin Review'}
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 max-w-sm mx-auto leading-relaxed">
              {submittedStatus === 'processed'
                ? 'Matching personal records and contact details have been deactivated.'
                : submittedStatus === 'no_match_manual_review'
                  ? 'No exact database match was found, so your request has been queued for manual compliance review.'
                  : 'Your request has been queued for admin review. Records remain unchanged until a compliance administrator verifies identity and approves erasure.'}
            </p>
            <button
              type="button"
              onClick={handleResetAndClose}
              className="mt-4 touch-target px-5 py-2 rounded-xl bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 text-xs font-semibold"
            >
              Close
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-4 space-y-4">
            {error && (
              <div className="p-3 text-xs rounded-lg bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-800">
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="subject_name"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1"
              >
                Full Legal Name <span className="text-rose-500">*</span>
              </label>
              <input
                id="subject_name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Priya Sharma"
                className="w-full text-xs px-3 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label
                htmlFor="subject_email"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1"
              >
                Associated Professional Email (Optional)
              </label>
              <input
                id="subject_email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="e.g. name@company.com"
                className="w-full text-xs px-3 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label
                htmlFor="subject_url"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1"
              >
                Public Profile URL (Optional)
              </label>
              <input
                id="subject_url"
                type="url"
                value={profileUrl}
                onChange={(e) => setProfileUrl(e.target.value)}
                placeholder="e.g. https://company.com/team/profile"
                className="w-full text-xs px-3 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label
                htmlFor="removal_reason"
                className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1"
              >
                Reason for Removal <span className="text-rose-500">*</span>
              </label>
              <textarea
                id="removal_reason"
                required
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Please state your right-to-erasure or data correction reason..."
                className="w-full text-xs px-3 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900 text-slate-900 dark:text-white outline-none focus:border-blue-500 resize-none"
              />
            </div>

            <div className="pt-2 flex items-center justify-end gap-3">
              <button
                type="button"
                onClick={handleResetAndClose}
                className="touch-target px-4 py-2 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700 rounded-lg transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="touch-target px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold transition-colors flex items-center gap-1.5 shadow-sm"
              >
                {submitting ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin" aria-hidden="true" />
                    <span>Submitting...</span>
                  </>
                ) : (
                  <span>Submit Removal Request</span>
                )}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};

export default RemovalModal;
