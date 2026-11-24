import { createClient } from '@supabase/supabase-js';

const url = (import.meta.env.VITE_SUPABASE_URL as string) || '';
const anonKey = (import.meta.env.VITE_SUPABASE_ANON_KEY as string) || '';

export const isSupabaseConfigured = Boolean(url && anonKey && url.startsWith('http') && !url.includes('placeholder'));

export const supabase = createClient(
  url && url.startsWith('http') ? url : 'https://placeholder-project.supabase.co',
  anonKey || 'placeholder-anon-key'
);
