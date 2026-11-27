import { apiFetch } from './client';
import type { ExtractedLoadResult } from '../lib/types';

export interface ExtractionEvidence {
  field: string;
  char_start: number;
  char_end: number;
  text_snippet: string;
}

export interface ExtractionDrafts {
  interest: string;
  counter: string;
  decline: string;
  verified_numbers: number[];
}

export interface ExtractionDetail {
  id: string;
  organization_id: string;
  message_id: string | null;
  load_id: string | null;
  raw_text: string;
  message_type: 'load_offer' | 'rate_confirmation' | 'load_tender' | 'check_call_request' | 'payment_notice' | 'other';
  extracted_data: {
    origin?: { city?: string | null; state?: string | null; postal_code?: string | null; earliest_time?: string | null; latest_time?: string | null } | null;
    destination?: { city?: string | null; state?: string | null; postal_code?: string | null; earliest_time?: string | null; latest_time?: string | null } | null;
    equipment?: string | null;
    weight_lbs?: number | null;
    rate_total_usd?: number | null;
    rate_per_mile_usd?: number | null;
    miles?: number | null;
    commodity?: string | null;
    broker?: { name?: string | null; mc_number?: string | null; dot_number?: string | null; rep_name?: string | null; rep_email?: string | null; rep_phone?: string | null } | null;
    reference_numbers?: string[];
    special_requirements?: string[];
  };
  confidence_scores: {
    overall: number;
    origin?: number;
    destination?: number;
    rate?: number;
    equipment?: number;
    dates?: number;
    broker?: number;
  };
  evidence_spans: ExtractionEvidence[];
  status: 'pending' | 'extracted' | 'needs_review' | 'approved' | 'rejected';
  needs_review: boolean;
  reviewed_by_id: string | null;
  reviewed_at: string | null;
  draft_data: ExtractionDrafts | null;
  draft_approved: boolean;
  created_at: string;
  updated_at: string;
}

export async function extractPreview(rawText: string): Promise<ExtractedLoadResult> {
  const res = await apiFetch<ExtractedLoadResult>('/v1/extraction/preview', {
    method: 'POST',
    body: JSON.stringify({ raw_text: rawText }),
  });
  return res;
}

export async function extractMessage(messageId: string): Promise<ExtractionDetail> {
  return apiFetch<ExtractionDetail>(`/v1/messages/${messageId}/extract`, {
    method: 'POST',
  });
}

export async function getMessageExtractions(messageId: string): Promise<ExtractionDetail[]> {
  return apiFetch<ExtractionDetail[]>(`/v1/messages/${messageId}/extractions`);
}

export async function updateExtraction(id: string, payload: Partial<ExtractionDetail>): Promise<ExtractionDetail> {
  return apiFetch<ExtractionDetail>(`/v1/extractions/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function approveExtraction(id: string, createLoad: boolean = true): Promise<{ extraction: ExtractionDetail; load_id?: string }> {
  return apiFetch<{ extraction: ExtractionDetail; load_id?: string }>(`/v1/extractions/${id}/approve`, {
    method: 'POST',
    body: JSON.stringify({ create_load: createLoad }),
  });
}

export async function generateDrafts(id: string): Promise<{ drafts: ExtractionDrafts }> {
  return apiFetch<{ drafts: ExtractionDrafts }>(`/v1/extractions/${id}/draft`, {
    method: 'POST',
  });
}

export async function approveDraft(id: string, draftKey: 'interest' | 'counter' | 'decline'): Promise<{ success: boolean; outbox_id: string }> {
  return apiFetch<{ success: boolean; outbox_id: string }>(`/v1/extractions/${id}/draft/approve`, {
    method: 'POST',
    body: JSON.stringify({ draft_key: draftKey }),
  });
}
