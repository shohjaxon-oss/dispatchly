import { apiFetch } from './client';

export type DocumentType = 'bol' | 'pod' | 'rate_con' | 'lumper_receipt' | 'scale_ticket' | 'other';
export type DocumentStatus = 'uploaded' | 'confirmed' | 'rejected';

export interface DocumentItem {
  id: string;
  organization_id: string;
  load_id: string;
  document_type: DocumentType;
  file_name: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  status: DocumentStatus;
  notes: string | null;
  reviewer_notes: string | null;
  reviewer_id: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export async function listLoadDocuments(loadId: string): Promise<DocumentItem[]> {
  return apiFetch<DocumentItem[]>(`/v1/loads/${loadId}/documents`);
}

export async function uploadLoadDocument(
  loadId: string,
  file: File,
  documentType: DocumentType,
  notes?: string
): Promise<DocumentItem> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('document_type', documentType);
  if (notes) {
    formData.append('notes', notes);
  }

  return apiFetch<DocumentItem>(`/v1/loads/${loadId}/documents`, {
    method: 'POST',
    body: formData,
  });
}

export async function confirmDocument(
  documentId: string,
  notes?: string
): Promise<DocumentItem> {
  return apiFetch<DocumentItem>(`/v1/documents/${documentId}/confirm`, {
    method: 'POST',
    body: JSON.stringify({ notes }),
  });
}

export async function rejectDocument(
  documentId: string,
  notes?: string
): Promise<DocumentItem> {
  return apiFetch<DocumentItem>(`/v1/documents/${documentId}/reject`, {
    method: 'POST',
    body: JSON.stringify({ notes }),
  });
}
