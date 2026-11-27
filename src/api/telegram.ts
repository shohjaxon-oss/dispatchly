import { apiFetch } from './client';

export interface DriverLinkTokenResponse {
  deep_link_url: string;
  expires_at: string;
}

export interface DriverChannelResponse {
  id: string;
  driver_id: string;
  telegram_user_id: number | null;
  language: string;
  consent_given: boolean;
  consent_recorded_at: string | null;
  status: 'unlinked' | 'pending_consent' | 'active' | 'blocked';
  last_location_lat: number | null;
  last_location_lon: number | null;
  last_location_at: string | null;
}

export interface UnlinkResponse {
  status: string;
}

export async function createDriverLinkToken(driverId: string): Promise<DriverLinkTokenResponse> {
  return apiFetch<DriverLinkTokenResponse>(`/v1/drivers/${driverId}/link-token`, {
    method: 'POST',
  });
}

export async function getDriverChannel(driverId: string): Promise<DriverChannelResponse | null> {
  try {
    return await apiFetch<DriverChannelResponse>(`/v1/drivers/${driverId}/channel`);
  } catch (err: unknown) {
    if (err && typeof err === 'object' && 'status' in err && (err as { status: number }).status === 404) {
      return null;
    }
    throw err;
  }
}

export async function unlinkDriverChannel(driverId: string): Promise<UnlinkResponse> {
  return apiFetch<UnlinkResponse>(`/v1/drivers/${driverId}/channel/unlink`, {
    method: 'POST',
  });
}
