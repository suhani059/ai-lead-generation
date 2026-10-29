export type FieldStatus = 'verified' | 'inferred' | 'unavailable' | 'conflict';

export interface ConfidenceBreakdown {
  overall_score: number;
  source_reliability: number;
  title_match_score: number;
  independent_sources_count: number;
  corroboration_score: number;
  recency_score: number;
  conflict_penalty: number;
  explanation: string;
}

export interface SourceEvidenceItem {
  source_name: string;
  source_url: string;
  snippet: string;
  confidence_label: string;
  observed_at: string;
}

export interface Lead {
  id: number;
  full_name: string;
  job_title: string;
  company_name: string;
  company_domain: string;
  company_website?: string;
  industry?: string;
  location?: string;
  country?: string;
  public_profile_url?: string;
  email?: string;
  email_status: FieldStatus;
  confidence_score: number;
  confidence_breakdown?: ConfidenceBreakdown;
  sources: SourceEvidenceItem[];
  last_observed: string;
  field_labels: Record<string, string>;
}

export interface SearchJobStatus {
  id: number;
  query_text: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  country: string;
  leads_count: number;
  is_cached: boolean;
  completed_at?: string;
  error_message?: string;
  created_at: string;
}

export interface SearchDetailResponse {
  job: SearchJobStatus;
  leads: Lead[];
}

export interface RemovalRequestPayload {
  subject_name: string;
  subject_email?: string;
  subject_profile_url?: string;
  reason: string;
}
