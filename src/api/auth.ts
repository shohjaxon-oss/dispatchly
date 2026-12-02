import { apiFetch, clearTokens, setAccessToken, setRefreshToken } from './client';
import { TokenResponse, UserOut } from './types';

export async function login(email: string, password: string): Promise<TokenResponse> {
  const data = await apiFetch<TokenResponse>('/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  setAccessToken(data.access_token);
  setRefreshToken(data.refresh_token);
  return data;
}

export async function register(
  email: string,
  password: string,
  fullName: string,
  orgName: string
): Promise<TokenResponse> {
  const data = await apiFetch<TokenResponse>('/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
      full_name: fullName,
      org_name: orgName,
    }),
  });
  setAccessToken(data.access_token);
  setRefreshToken(data.refresh_token);
  return data;
}

export async function refresh(token: string): Promise<TokenResponse> {
  const data = await apiFetch<TokenResponse>('/v1/auth/refresh', {
    method: 'POST',
    body: JSON.stringify({ refresh_token: token }),
  });
  setAccessToken(data.access_token);
  setRefreshToken(data.refresh_token);
  return data;
}

export async function getMe(): Promise<UserOut> {
  return apiFetch<UserOut>('/v1/auth/me');
}

export async function inviteMember(email: string, role: 'owner' | 'supervisor' | 'dispatcher' | 'viewer'): Promise<{ message: string; invite_token?: string }> {
  return apiFetch<{ message: string; invite_token?: string }>('/v1/auth/invite', {
    method: 'POST',
    body: JSON.stringify({ email, role }),
  });
}

export function logout(): void {
  clearTokens();
}
