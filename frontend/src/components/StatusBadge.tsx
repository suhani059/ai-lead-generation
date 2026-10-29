import React from 'react';
import { CheckCircle, AlertTriangle, HelpCircle, XCircle } from 'lucide-react';
import type { FieldStatus } from '../types/lead';

interface Props {
  status: FieldStatus | string;
  label?: string;
  size?: 'sm' | 'md';
}

export const StatusBadge: React.FC<Props> = ({ status, label, size = 'md' }) => {
  const normStatus = (status || 'unavailable').toLowerCase() as FieldStatus;

  let icon = <HelpCircle className={size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} aria-hidden="true" />;
  let text = label || 'Unavailable';
  let badgeStyle = {
    backgroundColor: 'var(--status-unavailable-bg)',
    color: 'var(--status-unavailable-text)',
    borderColor: 'var(--status-unavailable-border)',
  };

  if (normStatus === 'verified') {
    icon = <CheckCircle className={size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} aria-hidden="true" />;
    text = label || 'Verified';
    badgeStyle = {
      backgroundColor: 'var(--status-verified-bg)',
      color: 'var(--status-verified-text)',
      borderColor: 'var(--status-verified-border)',
    };
  } else if (normStatus === 'inferred') {
    icon = <AlertTriangle className={size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} aria-hidden="true" />;
    text = label || 'Inferred';
    badgeStyle = {
      backgroundColor: 'var(--status-inferred-bg)',
      color: 'var(--status-inferred-text)',
      borderColor: 'var(--status-inferred-border)',
    };
  } else if (normStatus === 'conflict') {
    icon = <XCircle className={size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} aria-hidden="true" />;
    text = label || 'Conflict';
    badgeStyle = {
      backgroundColor: 'var(--status-conflict-bg)',
      color: 'var(--status-conflict-text)',
      borderColor: 'var(--status-conflict-border)',
    };
  }

  const paddingClass = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs font-medium';

  return (
    <span
      style={badgeStyle}
      className={`inline-flex items-center gap-1.5 rounded-full border ${paddingClass} tracking-wide select-none transition-colors`}
      role="status"
    >
      {icon}
      <span>{text}</span>
    </span>
  );
};

export default StatusBadge;
