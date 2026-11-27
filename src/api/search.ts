/**
 * Global Search API Client (Step 08.2)
 */

import { apiFetch } from './client';

export interface SearchResultItem {
  id: string;
  entity_type: 'load' | 'broker' | 'carrier' | 'driver' | 'message' | 'document';
  title: string;
  subtitle: string;
  highlights: string[];
  metadata: Record<string, unknown>;
  target_tab: string;
}

export interface SearchGroupedResponse {
  query: string;
  total_matches: number;
  groups: {
    loads: SearchResultItem[];
    brokers: SearchResultItem[];
    carriers: SearchResultItem[];
    drivers: SearchResultItem[];
    messages: SearchResultItem[];
    documents: SearchResultItem[];
  };
}

export async function searchGlobal(
  query: string,
  types?: string[],
  limit = 10
): Promise<SearchGroupedResponse> {
  const params = new URLSearchParams();
  params.set('q', query);
  if (limit) params.set('limit', limit.toString());
  if (types && types.length > 0) {
    types.forEach((t) => params.append('types', t));
  }

  return apiFetch<SearchGroupedResponse>(`/v1/search?${params.toString()}`);
}
