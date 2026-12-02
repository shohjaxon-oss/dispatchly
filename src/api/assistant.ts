/**
 * Grounded Dispatch Assistant API Client (Step 08.7)
 */

import { apiFetch } from './client';

export interface AssistantCitation {
  entity_type: string;
  entity_id: string;
  label: string;
  target_tab: string;
}

export interface AssistantToolTrace {
  tool_name: string;
  summary: string;
  record_count: number;
}

export interface AssistantChatReply {
  session_id: string;
  answer: string;
  refused_no_evidence: boolean;
  citations: AssistantCitation[];
  looked_at: AssistantToolTrace[];
  injection_blocked: boolean;
  untrusted_data_sanitized: boolean;
  disclaimer: string;
  remaining_session_budget: number;
}

export async function sendAssistantMessage(
  message: string,
  sessionId?: string,
): Promise<AssistantChatReply> {
  return apiFetch<AssistantChatReply>('/v1/assistant/chat', {
    method: 'POST',
    body: JSON.stringify({
      session_id: sessionId || null,
      message,
    }),
  });
}

export async function sendAssistantFeedback(
  sessionId: string,
  messageIndex: number,
  rating: 'up' | 'down',
): Promise<void> {
  await apiFetch('/v1/assistant/feedback', {
    method: 'POST',
    body: JSON.stringify({
      session_id: sessionId,
      message_index: messageIndex,
      rating,
    }),
  });
}
