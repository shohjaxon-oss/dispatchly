import { useState, useEffect, useCallback } from 'react';
import {
  Truck,
  FileCheck,
  Check,
  Copy,
  UserCheck,
  Link as LinkIcon,
  Unlink,
  AlertCircle,
  ShieldCheck,
  Upload,
  Clock,
  MapPin,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { Driver, LoadWithRefs } from '../lib/types';
import { lane, money, statusBadgeClasses } from '../lib/format';
import {
  createDriverLinkToken,
  getDriverChannel,
  unlinkDriverChannel,
  type DriverChannelResponse,
} from '../api/telegram';
import {
  listLoadDocuments,
  uploadLoadDocument,
  confirmDocument,
  rejectDocument,
  type DocumentItem,
  type DocumentType,
} from '../api/documents';

interface Props {
  load: LoadWithRefs | null;
  drivers: Driver[];
  t: Dict;
  onDriverAssigned: (driverId: string) => void;
}

export function DriverPanel({ load, drivers, t, onDriverAssigned }: Props) {
  const [selectedDriverId, setSelectedDriverId] = useState<string>('');
  const [copiedCheckCall, setCopiedCheckCall] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);

  // Telegram Channel State
  const [channel, setChannel] = useState<DriverChannelResponse | null>(null);
  const [loadingChannel, setLoadingChannel] = useState(false);
  const [linkTokenUrl, setLinkTokenUrl] = useState<string | null>(null);
  const [generatingToken, setGeneratingToken] = useState(false);

  // Documents State
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [selectedDocType, setSelectedDocType] = useState<DocumentType>('bol');
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [rejectingDocId, setRejectingDocId] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState<string>('');

  const driver = load?.driver;
  const driverId = driver?.id;
  const loadId = load?.id;

  // Fetch Driver Telegram Channel
  const loadChannelData = useCallback(async () => {
    if (!driverId) {
      setChannel(null);
      return;
    }
    setLoadingChannel(true);
    try {
      const data = await getDriverChannel(driverId);
      setChannel(data);
    } catch {
      setChannel(null);
    } finally {
      setLoadingChannel(false);
    }
  }, [driverId]);

  // Fetch Load Documents
  const loadDocumentsData = useCallback(async () => {
    if (!loadId) {
      setDocuments([]);
      return;
    }
    setLoadingDocs(true);
    try {
      const docs = await listLoadDocuments(loadId);
      setDocuments(docs);
    } catch {
      setDocuments([]);
    } finally {
      setLoadingDocs(false);
    }
  }, [loadId]);

  useEffect(() => {
    loadChannelData();
  }, [loadChannelData]);

  useEffect(() => {
    loadDocumentsData();
  }, [loadDocumentsData]);

  const handleGenerateLink = async () => {
    if (!driverId) return;
    setGeneratingToken(true);
    setActionError(null);
    try {
      const res = await createDriverLinkToken(driverId);
      setLinkTokenUrl(res.deep_link_url);
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : 'Failed to generate link');
    } finally {
      setGeneratingToken(false);
    }
  };

  const handleUnlink = async () => {
    if (!driverId) return;
    setActionError(null);
    try {
      await unlinkDriverChannel(driverId);
      setLinkTokenUrl(null);
      await loadChannelData();
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : 'Failed to unlink channel');
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !loadId) return;
    setUploadError(null);
    try {
      await uploadLoadDocument(loadId, file, selectedDocType);
      await loadDocumentsData();
      e.target.value = '';
    } catch (err: unknown) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed');
    }
  };

  const handleConfirmDoc = async (docId: string) => {
    setActionError(null);
    try {
      await confirmDocument(docId, 'Confirmed by dispatcher');
      await loadDocumentsData();
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : 'Confirmation failed');
    }
  };

  const handleStartReject = (docId: string) => {
    setRejectingDocId(docId);
    setRejectReason('');
  };

  const handleCancelReject = () => {
    setRejectingDocId(null);
    setRejectReason('');
  };

  const handleSubmitReject = async (docId: string) => {
    setActionError(null);
    try {
      await rejectDocument(docId, rejectReason || 'Rejected by dispatcher');
      setRejectingDocId(null);
      setRejectReason('');
      await loadDocumentsData();
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : 'Rejection failed');
    }
  };

  const copyBrokerCheckCall = () => {
    if (!load?.broker_check_call_draft) return;
    navigator.clipboard?.writeText(load.broker_check_call_draft);
    setCopiedCheckCall(true);
  };

  const copyDeepLink = () => {
    if (!linkTokenUrl) return;
    navigator.clipboard?.writeText(linkTokenUrl);
    setCopiedLink(true);
  };

  if (!load) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-lg border border-line bg-surface-card p-6 text-muted">
        <Truck size={28} className="mb-2 text-line-dark" />
        <span className="text-xs font-medium">{t.noDriver}</span>
      </div>
    );
  }

  const hasConfirmedBol = documents.some((d) => d.document_type === 'bol' && d.status === 'confirmed');
  const hasConfirmedPod = documents.some((d) => d.document_type === 'pod' && d.status === 'confirmed');

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded-lg border border-line bg-surface-card p-4 text-ink">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-line pb-2.5">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-ink">
          <Truck size={14} />
          {t.driverPanel}
        </div>
        <span className="font-normal text-xs text-muted">{load.carrier?.mc_number ?? 'MC unknown'}</span>
      </div>

      {actionError && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2 text-[11px] text-rose-600">
          {actionError}
        </div>
      )}

      {/* Carrier & Lane */}
      <div className="rounded-lg border border-line bg-surface p-3 text-xs">
        <div className="font-medium text-ink">{load.carrier?.name ?? 'Carrier unassigned'}</div>
        <div className="mt-0.5 text-muted">{lane(load)}</div>
      </div>

      {/* Driver Card & Assignment */}
      {driver ? (
        <div className="space-y-3 rounded-lg border border-line bg-surface p-3.5 text-xs">
          <div className="flex items-start justify-between">
            <div>
              <div className="font-bold text-ink">{driver.name}</div>
              <div className="mt-0.5 text-muted">
                {driver.assigned_unit || 'Unit unassigned'} · {driver.phone || 'No phone'}
              </div>
            </div>

            {/* Telegram Channel Status */}
            <div>
              {loadingChannel ? (
                <span className="text-[11px] text-muted">Checking bot status...</span>
              ) : channel && channel.status === 'active' ? (
                <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-600">
                  <ShieldCheck size={12} /> Telegram Active
                </span>
              ) : channel && channel.status === 'pending_consent' ? (
                <span className="inline-flex items-center gap-1 rounded-lg bg-amber-500/10 px-2 py-0.5 text-[11px] font-semibold text-amber-600">
                  <Clock size={12} /> Pending Consent
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-lg bg-muted/10 px-2 py-0.5 text-[11px] font-semibold text-muted">
                  Unlinked
                </span>
              )}
            </div>
          </div>

          {/* Telegram Deep Link / Onboarding */}
          <div className="border-t border-line pt-2">
            {!channel || channel.status === 'unlinked' ? (
              <div className="space-y-2">
                <button
                  onClick={handleGenerateLink}
                  disabled={generatingToken}
                  className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-ink px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-50"
                >
                  <LinkIcon size={12} />
                  {generatingToken ? 'Generating...' : 'Link Driver Telegram Bot'}
                </button>
                {linkTokenUrl && (
                  <div className="rounded-lg border border-line bg-surface-card p-2 text-[11px]">
                    <div className="mb-1 text-muted">Send this one-time link to driver (valid 48h):</div>
                    <div className="flex items-center gap-1">
                      <input
                        type="text"
                        readOnly
                        value={linkTokenUrl}
                        className="flex-1 truncate rounded-lg border border-line bg-surface px-1.5 py-1 text-[10px] text-ink"
                      />
                      <button
                        onClick={copyDeepLink}
                        className="flex items-center gap-1 rounded-lg border border-line bg-surface px-2 py-1 text-[11px] font-medium text-ink hover:bg-surface-hover"
                      >
                        {copiedLink ? <Check size={11} /> : <Copy size={11} />}
                        {copiedLink ? 'Copied' : 'Copy'}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex items-center justify-between text-[11px]">
                <div className="text-muted">
                  Language: <strong className="uppercase text-ink">{channel.language}</strong> · Consent:{' '}
                  <strong className="text-ink">{channel.consent_given ? 'Granted' : 'Pending'}</strong>
                </div>
                <button
                  onClick={handleUnlink}
                  className="flex items-center gap-1 text-[11px] text-rose-500 hover:text-rose-600"
                >
                  <Unlink size={11} /> Unlink
                </button>
              </div>
            )}
          </div>

          {/* Location & Routing Truth */}
          <div className="border-t border-line pt-2 text-[11px]">
            <div className="flex items-center gap-1 font-semibold text-ink">
              <MapPin size={12} /> Live Location & ETA
            </div>
            {channel?.last_location_lat && channel?.last_location_lon ? (
              <div className="mt-1 space-y-0.5 text-muted">
                <div>
                  GPS: {channel.last_location_lat.toFixed(4)}, {channel.last_location_lon.toFixed(4)}
                </div>
                <div>Updated: {channel.last_location_at ? new Date(channel.last_location_at).toLocaleTimeString() : 'Recent'}</div>
              </div>
            ) : (
              <div className="mt-1 text-muted">
                Location not reported / unavailable. (Awaiting driver GPS ping)
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-2 rounded-lg border border-dashed border-line-dark p-3.5 text-xs">
          <div className="font-medium text-muted">{t.noDriver}</div>
          <div className="flex gap-2">
            <select
              value={selectedDriverId}
              onChange={(e) => setSelectedDriverId(e.target.value)}
              className="flex-1 rounded-lg border border-line bg-surface px-2.5 py-2 text-xs text-ink outline-none"
            >
              <option value="">Select driver...</option>
              {drivers.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.assigned_unit || 'Unit'})
                </option>
              ))}
            </select>
            <button
              onClick={() => {
                if (selectedDriverId) onDriverAssigned(selectedDriverId);
              }}
              disabled={!selectedDriverId}
              className="flex items-center gap-1 rounded-lg bg-ink px-3 py-2 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-40"
            >
              <UserCheck size={13} />
              {t.assignLoad}
            </button>
          </div>
        </div>
      )}

      {/* Broker Check-Call Draft (Truthful & Verified) */}
      {load.broker_check_call_draft && (
        <div className="rounded-lg border border-line bg-surface p-3.5 text-xs">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-bold uppercase tracking-wide text-ink">{t.brokerUpdateDraft}</span>
            <button
              onClick={copyBrokerCheckCall}
              className="flex items-center gap-1 rounded-lg border border-line bg-surface-card px-2 py-1 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              {copiedCheckCall ? <Check size={12} /> : <Copy size={12} />}
              {copiedCheckCall ? t.copied : t.copyUpdate}
            </button>
          </div>
          <div className="whitespace-pre-wrap rounded-lg border border-line bg-surface-card p-2.5 font-normal text-[11px] text-text-2">
            {load.broker_check_call_draft}
          </div>
        </div>
      )}

      {/* Load Documents & Invoicing Guard Section */}
      <div className="rounded-lg border border-line bg-surface p-3.5 text-xs">
        <div className="mb-2 flex items-center justify-between">
          <span className="flex items-center gap-1 font-bold uppercase tracking-wide text-ink">
            <FileCheck size={13} /> Verified Documents
          </span>
          <span className="text-[11px] text-muted">
            {documents.length} document{documents.length !== 1 ? 's' : ''}
          </span>
        </div>

        {/* State Machine Guard Banner */}
        <div
          className={`mb-3 rounded-lg border p-2 text-[11px] ${
            hasConfirmedBol && hasConfirmedPod
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
              : 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300'
          }`}
        >
          <div className="flex items-start gap-1.5">
            <AlertCircle size={13} className="mt-0.5 shrink-0" />
            <div>
              <strong>Invoicing Guard:</strong> Requires at least 1 confirmed BOL and 1 confirmed POD.
              <div className="mt-1 flex gap-3 font-semibold">
                <span>BOL: {hasConfirmedBol ? '✓ Confirmed' : '✗ Missing / Unconfirmed'}</span>
                <span>POD: {hasConfirmedPod ? '✓ Confirmed' : '✗ Missing / Unconfirmed'}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Documents List */}
        {loadingDocs ? (
          <div className="py-2 text-center text-muted">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="py-2 text-center text-muted">No documents uploaded yet.</div>
        ) : (
          <div className="space-y-2">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center justify-between rounded-lg border border-line bg-surface-card p-2 text-[11px]"
              >
                <div>
                  <div className="flex items-center gap-1.5 font-semibold text-ink">
                    <span className="uppercase text-muted">[{doc.document_type}]</span>
                    <span>{doc.file_name}</span>
                  </div>
                  <div className="text-muted">
                    SHA: {doc.sha256_hash.slice(0, 10)}... · Status:{' '}
                    <span
                      className={`font-semibold ${
                        doc.status === 'confirmed'
                          ? 'text-emerald-600'
                          : doc.status === 'rejected'
                          ? 'text-rose-600'
                          : 'text-amber-600'
                      }`}
                    >
                      {doc.status.toUpperCase()}
                    </span>
                  </div>
                  {doc.reviewer_notes && <div className="text-text-2">Note: {doc.reviewer_notes}</div>}
                </div>

                {doc.status === 'uploaded' && (
                  <div className="flex flex-col items-end gap-1">
                    {rejectingDocId === doc.id ? (
                      <div className="flex items-center gap-1">
                        <input
                          type="text"
                          value={rejectReason}
                          onChange={(e) => setRejectReason(e.target.value)}
                          placeholder="Rejection reason..."
                          className="rounded-lg border border-line bg-surface px-1.5 py-0.5 text-[10px] text-ink"
                        />
                        <button
                          onClick={() => handleSubmitReject(doc.id)}
                          className="rounded-lg bg-rose-600 px-1.5 py-0.5 text-[10px] text-white hover:bg-rose-700"
                        >
                          Reject
                        </button>
                        <button
                          onClick={handleCancelReject}
                          className="rounded-lg border border-line px-1.5 py-0.5 text-[10px] text-muted hover:bg-surface-hover"
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => handleConfirmDoc(doc.id)}
                          title="Confirm Document"
                          className="flex items-center gap-0.5 rounded-lg bg-emerald-600 px-2 py-1 text-white hover:bg-emerald-700"
                        >
                          <CheckCircle2 size={12} /> Confirm
                        </button>
                        <button
                          onClick={() => handleStartReject(doc.id)}
                          title="Reject Document"
                          className="flex items-center gap-0.5 rounded-lg bg-rose-600 px-2 py-1 text-white hover:bg-rose-700"
                        >
                          <XCircle size={12} /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Dispatcher Document Upload Form */}
        <div className="mt-3 border-t border-line pt-2.5">
          <div className="mb-1 text-[11px] font-semibold text-muted">Intake Document:</div>
          <div className="flex items-center gap-1.5">
            <select
              value={selectedDocType}
              onChange={(e) => setSelectedDocType(e.target.value as DocumentType)}
              className="rounded-lg border border-line bg-surface px-2 py-1 text-[11px] text-ink outline-none"
            >
              <option value="bol">BOL</option>
              <option value="pod">POD</option>
              <option value="rate_con">Rate Con</option>
              <option value="lumper_receipt">Lumper Receipt</option>
              <option value="scale_ticket">Scale Ticket</option>
              <option value="other">Other</option>
            </select>
            <label className="flex cursor-pointer items-center gap-1 rounded-lg bg-surface-card border border-line px-2.5 py-1 text-[11px] font-medium text-ink hover:bg-surface-hover">
              <Upload size={12} /> Choose File
              <input type="file" onChange={handleFileUpload} className="hidden" />
            </label>
          </div>
          {uploadError && <div className="mt-1 text-[11px] text-rose-500">{uploadError}</div>}
        </div>
      </div>

      {/* Footer / Load Status */}
      <div className="mt-auto space-y-2 border-t border-line pt-3 text-xs">
        <div className="flex items-center justify-between">
          <span className="text-muted">{t.lastStatus}</span>
          <span className="font-medium text-ink">{load.last_driver_event_time || '—'}</span>
        </div>
        <div className={`rounded-lg px-2.5 py-2 text-center text-xs ${statusBadgeClasses(load.status)}`}>
          {t.status[load.status]}
        </div>
        <div className="flex items-center justify-between">
          <span className="text-muted">{t.brokerOffer}</span>
          <span className="font-normal font-bold text-ink">{money(load.rate_usd)}</span>
        </div>
      </div>
    </div>
  );
}
