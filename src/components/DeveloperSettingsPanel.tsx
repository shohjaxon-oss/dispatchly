import { useState } from 'react';
import { Key, Webhook, Download, Trash2 } from 'lucide-react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  createApiKey,
  exportTenantData,
  listApiKeys,
  listWebhooks,
  registerWebhook,
  revokeApiKey,
} from '../api/publicApi';

export function DeveloperSettingsPanel() {
  const queryClient = useQueryClient();
  const [keyName, setKeyName] = useState('');
  const [createdRawKey, setCreatedRawKey] = useState<string | null>(null);
  const [webhookUrl, setWebhookUrl] = useState('');
  const [createdWebhookSecret, setCreatedWebhookSecret] = useState<string | null>(null);

  const { data: keys = [] } = useQuery({
    queryKey: ['dev-api-keys'],
    queryFn: listApiKeys,
  });

  const { data: webhooks = [] } = useQuery({
    queryKey: ['dev-webhooks'],
    queryFn: listWebhooks,
  });

  const createKeyMutation = useMutation({
    mutationFn: () =>
      createApiKey(keyName.trim() || 'API Integration', [
        'loads:read',
        'brokers:read',
        'invoices:read',
      ]),
    onSuccess: (res) => {
      setCreatedRawKey(res.raw_key || null);
      setKeyName('');
      toast.success('API key minted (copy secret now — shown once)');
      queryClient.invalidateQueries({ queryKey: ['dev-api-keys'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const revokeMutation = useMutation({
    mutationFn: revokeApiKey,
    onSuccess: () => {
      toast.success('API key revoked');
      queryClient.invalidateQueries({ queryKey: ['dev-api-keys'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const webhookMutation = useMutation({
    mutationFn: () => registerWebhook(webhookUrl.trim(), ['load.created', 'invoice.paid']),
    onSuccess: (res) => {
      setCreatedWebhookSecret(res.signing_secret || null);
      setWebhookUrl('');
      toast.success('HTTPS webhook registered');
      queryClient.invalidateQueries({ queryKey: ['dev-webhooks'] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const exportMutation = useMutation({
    mutationFn: (entity: 'loads' | 'brokers' | 'invoices') => exportTenantData(entity, 'csv'),
    onSuccess: (res, entity) => {
      if (res.async_job_queued) {
        toast.success(`Large export (${res.row_count} rows) queued asynchronously`);
        return;
      }
      const blob = new Blob([res.content || ''], { type: 'text/csv' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `dispatchly-${entity}.csv`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(`Exported ${res.row_count} ${entity} rows`);
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <div className="space-y-6 text-xs text-[var(--color-ink)]">
      {/* API Keys */}
      <div className="border border-[var(--color-border)] rounded-lg p-4 bg-[var(--color-bg)] space-y-3">
        <div className="font-semibold text-sm flex items-center gap-2">
          <Key size={15} />
          <span>Tenant API Keys</span>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={keyName}
            onChange={(e) => setKeyName(e.target.value)}
            placeholder="Key label (e.g. Accounting Sync)"
            className="flex-1 px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
          />
          <button
            type="button"
            onClick={() => createKeyMutation.mutate()}
            disabled={createKeyMutation.isPending}
            className="px-3 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold"
          >
            Create Key
          </button>
        </div>

        {createdRawKey && (
          <div className="p-2.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg-sub)]">
            <div className="font-semibold">Copy API Key Secret (shown once):</div>
            <div className="break-all select-all mt-1">{createdRawKey}</div>
          </div>
        )}

        <div className="divide-y divide-[var(--color-border)] border border-[var(--color-border)] rounded-lg">
          {keys.length === 0 ? (
            <div className="p-3 text-[var(--color-grey)]">No tenant API keys issued yet.</div>
          ) : (
            keys.map((k) => (
              <div key={k.id} className="p-2.5 flex items-center justify-between gap-2">
                <div>
                  <div className="font-semibold">
                    {k.name} ({k.key_prefix}...)
                  </div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    Scopes: {k.scopes.join(', ')} • Limit: {k.rate_limit_per_min}/min •{' '}
                    {k.revoked_at ? 'Revoked' : 'Active'}
                  </div>
                </div>
                {!k.revoked_at && (
                  <button
                    type="button"
                    onClick={() => revokeMutation.mutate(k.id)}
                    className="p-1 text-[var(--color-grey)] hover:text-[var(--color-ink)]"
                    title="Revoke key"
                  >
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Outgoing Webhooks */}
      <div className="border border-[var(--color-border)] rounded-lg p-4 bg-[var(--color-bg)] space-y-3">
        <div className="font-semibold text-sm flex items-center gap-2">
          <Webhook size={15} />
          <span>Outgoing HMAC Webhooks (HTTPS + SSRF Protected)</span>
        </div>
        <div className="flex gap-2">
          <input
            type="url"
            value={webhookUrl}
            onChange={(e) => setWebhookUrl(e.target.value)}
            placeholder="https://hooks.yourcompany.com/dispatchly"
            className="flex-1 px-2.5 py-1.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg)]"
          />
          <button
            type="button"
            onClick={() => webhookMutation.mutate()}
            disabled={webhookMutation.isPending || !webhookUrl.trim()}
            className="px-3 py-1.5 rounded-lg bg-[var(--color-ink)] text-[var(--color-bg)] font-semibold disabled:opacity-40"
          >
            Register
          </button>
        </div>
        {createdWebhookSecret && (
          <div className="p-2.5 border border-[var(--color-border)] rounded-lg bg-[var(--color-bg-sub)]">
            <div className="font-semibold">Webhook Signing Secret (shown once):</div>
            <div className="break-all select-all mt-1">{createdWebhookSecret}</div>
          </div>
        )}
        <div className="divide-y divide-[var(--color-border)] border border-[var(--color-border)] rounded-lg">
          {webhooks.length === 0 ? (
            <div className="p-3 text-[var(--color-grey)]">No outgoing webhooks registered.</div>
          ) : (
            webhooks.map((ep) => (
              <div key={ep.id} className="p-2.5 flex items-center justify-between gap-2">
                <div>
                  <div className="font-semibold">{ep.url}</div>
                  <div className="text-[11px] text-[var(--color-grey)]">
                    Events: {ep.events.join(', ')} • Failures: {ep.consecutive_failures} •{' '}
                    {ep.is_active ? 'Active' : `Disabled (${ep.disabled_reason || 'manual'})`}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Data Export */}
      <div className="border border-[var(--color-border)] rounded-lg p-4 bg-[var(--color-bg)] space-y-2">
        <div className="font-semibold text-sm flex items-center gap-2">
          <Download size={15} />
          <span>Audited CSV Export</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {(['loads', 'brokers', 'invoices'] as const).map((ent) => (
            <button
              key={ent}
              type="button"
              onClick={() => exportMutation.mutate(ent)}
              disabled={exportMutation.isPending}
              className="px-3 py-1.5 border border-[var(--color-border)] rounded-lg hover:border-[var(--color-ink)]"
            >
              Export {ent}.csv
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
