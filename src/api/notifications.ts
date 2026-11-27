/**
 * Notification Center API Client (Step 08.1)
 */

import { apiFetch } from './client';

export interface NotificationItem {
  id: string;
  organization_id: string;
  recipient_user_id: string;
  event_type: string;
  severity: 'info' | 'warning' | 'critical' | 'error';
  title: string;
  body: string;
  payload: Record<string, unknown>;
  channels: string[];
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  items: NotificationItem[];
  total: number;
  unread_count: number;
}

export interface UnreadCountResponse {
  unread_count: number;
}

export interface NotificationPreferences {
  user_id: string;
  organization_id: string;
  quiet_hours_enabled: boolean;
  quiet_hours_start: string;
  quiet_hours_end: string;
  timezone: string;
  digest_mode: boolean;
  telegram_chat_id: string | null;
  channel_preferences: Record<string, Record<string, boolean>>;
  snoozed_until: string | null;
}

export async function listNotifications(params?: {
  unreadOnly?: boolean;
  limit?: number;
  offset?: number;
}): Promise<NotificationListResponse> {
  const query = new URLSearchParams();
  if (params?.unreadOnly) query.set('unread_only', 'true');
  if (params?.limit) query.set('limit', params.limit.toString());
  if (params?.offset) query.set('offset', params.offset.toString());

  return apiFetch<NotificationListResponse>(
    `/v1/notifications${query.toString() ? `?${query.toString()}` : ''}`
  );
}

export async function getUnreadNotificationCount(): Promise<number> {
  const res = await apiFetch<UnreadCountResponse>('/v1/notifications/unread-count');
  return res.unread_count;
}

export async function markNotificationAsRead(id: string): Promise<void> {
  await apiFetch(`/v1/notifications/${id}/read`, {
    method: 'PATCH',
  });
}

export async function markAllNotificationsAsRead(): Promise<void> {
  await apiFetch('/v1/notifications/mark-all-read', {
    method: 'POST',
  });
}

export async function getNotificationPreferences(): Promise<NotificationPreferences> {
  return apiFetch<NotificationPreferences>('/v1/notifications/preferences');
}

export async function updateNotificationPreferences(
  data: Partial<NotificationPreferences> & { snooze_minutes?: number }
): Promise<NotificationPreferences> {
  return apiFetch<NotificationPreferences>('/v1/notifications/preferences', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}
