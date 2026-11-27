import { useState, useMemo } from 'react';
import {
  Inbox as InboxIcon,
  FileText,
  UploadCloud,
  ExternalLink,
  ShieldCheck,
  Search,
  RotateCw,
  Copy,
  Plus,
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  listInboundMessages,
  listInboundAddresses,
  createInboundAddress,
  rotateInboundAddress,
  revokeInboundAddress,
  pasteInboundMessage,
  uploadInboundFile,
  type InboundMessage,
} from '../api/inbound';
import type { Dict } from '../lib/i18n';
import type { CarrierClient } from '../lib/types';

interface Props {
  carriers: CarrierClient[];
  selectedCarrierId: string | null;
  t: Dict;
  onSelectMessage?: (message: InboundMessage) => void;
}

export function IngestionInboxView({ carriers, selectedCarrierId, t, onSelectMessage }: Props) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<'messages' | 'addresses' | 'paste' | 'upload'>('messages');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedMessageId, setSelectedMessageId] = useState<string | null>(null);

  // Quick Paste form state
  const [pasteSubject, setPasteSubject] = useState('');
  const [pasteContent, setPasteContent] = useState('');
  const pasteCarrierId = selectedCarrierId || carriers[0]?.id || '';

  // File Upload state
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const uploadCarrierId = selectedCarrierId || carriers[0]?.id || '';

  // Fetch Inbound Messages
  const { data: messagesData, isLoading: messagesLoading } = useQuery({
    queryKey: ['inbound-messages', statusFilter, searchQuery],
    queryFn: () =>
      listInboundMessages({
        status: statusFilter === 'all' ? undefined : statusFilter,
        search: searchQuery || undefined,
      }),
    refetchInterval: 10000,
  });

  // Fetch Forwarding Addresses
  const { data: addressesData } = useQuery({
    queryKey: ['inbound-addresses'],
    queryFn: () => listInboundAddresses(),
  });

  // Mutations
  const createAddrMutation = useMutation({
    mutationFn: () =>
      createInboundAddress({
        carrier_id: selectedCarrierId || undefined,
        description: 'Primary Dispatch Inbound',
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['inbound-addresses'] });
    },
  });

  const rotateAddrMutation = useMutation({
    mutationFn: (id: string) => rotateInboundAddress(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['inbound-addresses'] });
    },
  });

  const revokeAddrMutation = useMutation({
    mutationFn: (id: string) => revokeInboundAddress(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['inbound-addresses'] });
    },
  });

  const pasteMutation = useMutation({
    mutationFn: () =>
      pasteInboundMessage({
        subject: pasteSubject || 'Pasted Load Notice',
        content: pasteContent,
        carrier_id: pasteCarrierId || undefined,
      }),
    onSuccess: (newMsg) => {
      queryClient.invalidateQueries({ queryKey: ['inbound-messages'] });
      setPasteContent('');
      setPasteSubject('');
      setSelectedMessageId(newMsg.id);
      setActiveTab('messages');
    },
  });

  const uploadMutation = useMutation({
    mutationFn: () => {
      if (!uploadFile) throw new Error('No file selected');
      return uploadInboundFile(uploadFile, uploadCarrierId || undefined);
    },
    onSuccess: (newMsg) => {
      queryClient.invalidateQueries({ queryKey: ['inbound-messages'] });
      setUploadFile(null);
      setSelectedMessageId(newMsg.id);
      setActiveTab('messages');
    },
  });

  const messages = useMemo(() => messagesData?.items || [], [messagesData]);
  const addresses = addressesData || [];

  const selectedMessage = useMemo(
    () => messages.find((m) => m.id === selectedMessageId) || messages[0] || null,
    [messages, selectedMessageId]
  );

  return (
    <div className="flex h-full flex-col overflow-hidden bg-surface-card text-ink">
      {/* Top Bar with Navigation Tabs */}
      <div className="flex items-center justify-between border-b border-line px-5 py-3 bg-surface">
        <div className="flex items-center gap-3">
          <InboxIcon size={18} className="text-ink" />
          <h2 className="text-base font-bold uppercase tracking-wide">
            {t.inbox || 'Qabul Markazi (Inbound Hub)'}
          </h2>
          <span className="rounded-full bg-surface-card border border-line px-2 py-0.5 text-xs font-semibold text-text-2">
            {messages.length} xabarlar
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            onClick={() => setActiveTab('messages')}
            className={`rounded px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === 'messages'
                ? 'bg-ink text-white'
                : 'bg-surface-card text-muted hover:text-ink border border-line'
            }`}
          >
            Kiruvchi Xabarlar
          </button>
          <button
            onClick={() => setActiveTab('addresses')}
            className={`rounded px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === 'addresses'
                ? 'bg-ink text-white'
                : 'bg-surface-card text-muted hover:text-ink border border-line'
            }`}
          >
            Pochta Manzillari (Forwarding)
          </button>
          <button
            onClick={() => setActiveTab('paste')}
            className={`rounded px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === 'paste'
                ? 'bg-ink text-white'
                : 'bg-surface-card text-muted hover:text-ink border border-line'
            }`}
          >
            Matn Joylash (Paste)
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            className={`rounded px-3 py-1.5 text-xs font-semibold transition-colors ${
              activeTab === 'upload'
                ? 'bg-ink text-white'
                : 'bg-surface-card text-muted hover:text-ink border border-line'
            }`}
          >
            Hujjat Yuklash
          </button>
        </div>
      </div>

      {/* Main Content Area based on tab */}
      {activeTab === 'messages' && (
        <div className="flex flex-1 overflow-hidden">
          {/* Messages List (Left column) */}
          <div className="flex w-96 flex-col border-r border-line bg-surface">
            {/* Search and Filter */}
            <div className="border-b border-line p-3 space-y-2">
              <div className="relative">
                <Search size={14} className="absolute left-2.5 top-2.5 text-muted" />
                <input
                  type="text"
                  placeholder="Xabarlarni qidirish..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full rounded border border-line bg-surface-card pl-8 pr-3 py-1.5 text-xs text-ink placeholder:text-muted focus:border-ink focus:outline-none"
                />
              </div>

              {/* Status Tabs */}
              <div className="flex gap-1 text-[11px] font-medium">
                {(['all', 'new', 'processing', 'needs_review'] as const).map((st) => (
                  <button
                    key={st}
                    onClick={() => setStatusFilter(st)}
                    className={`flex-1 rounded py-1 transition-colors ${
                      statusFilter === st
                        ? 'bg-surface-card font-bold text-ink border border-line'
                        : 'text-muted hover:text-ink'
                    }`}
                  >
                    {st === 'all'
                      ? 'Barchasi'
                      : st === 'new'
                      ? 'Yangi'
                      : st === 'processing'
                      ? 'Jarayonda'
                      : 'Ko‘rib chiqish'}
                  </button>
                ))}
              </div>
            </div>

            {/* List */}
            <div className="flex-1 overflow-y-auto divide-y divide-line">
              {messagesLoading && (
                <div className="p-8 text-center text-xs text-muted">Yuklanmoqda...</div>
              )}

              {!messagesLoading && messages.length === 0 && (
                <div className="p-8 text-center text-xs text-muted">
                  Hali kiruvchi xabarlar yo'q. Forwarding manziliga email yo'naltiring yoki matn joylang.
                </div>
              )}

              {messages.map((m) => {
                const isSelected = selectedMessage?.id === m.id;
                return (
                  <button
                    key={m.id}
                    onClick={() => {
                      setSelectedMessageId(m.id);
                      if (onSelectMessage) onSelectMessage(m);
                    }}
                    className={`block w-full text-left p-3.5 transition-colors ${
                      isSelected ? 'bg-surface-card border-l-4 border-ink' : 'hover:bg-surface-card'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-xs font-bold text-ink">{m.sender}</span>
                      <span className="text-[10px] text-muted whitespace-nowrap">
                        {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                    <div className="truncate text-xs font-medium text-ink mt-0.5">{m.subject}</div>
                    <p className="line-clamp-2 text-[11px] text-text-2 mt-1">{m.snippet}</p>

                    <div className="flex items-center gap-2 mt-2">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                          m.status === 'new'
                            ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300'
                            : m.status === 'needs_review'
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300'
                            : 'bg-surface border border-line text-muted'
                        }`}
                      >
                        {m.status}
                      </span>
                      {m.attachments.length > 0 && (
                        <span className="flex items-center gap-0.5 text-[10px] text-muted">
                          <FileText size={10} /> {m.attachments.length} fayl
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Message Detail View (Right column) */}
          <div className="flex flex-1 flex-col overflow-y-auto p-6 bg-surface-card">
            {selectedMessage ? (
              <div className="space-y-6 max-w-4xl">
                {/* Header info */}
                <div className="border-b border-line pb-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="text-base font-bold text-ink">{selectedMessage.subject}</h3>
                      <div className="mt-1 flex items-center gap-3 text-xs text-muted">
                        <span>
                          <strong>Kimdan:</strong> {selectedMessage.sender}
                        </span>
                        <span>
                          <strong>Qabul qiluvchi:</strong> {selectedMessage.recipient}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {selectedMessage.spf_result === 'pass' && (
                        <span className="flex items-center gap-1 rounded bg-green-100 dark:bg-green-950 px-2 py-0.5 text-[10px] font-semibold text-green-700 dark:text-green-300">
                          <ShieldCheck size={12} /> SPF/DKIM Tasdiqlangan
                        </span>
                      )}
                      <span className="rounded bg-surface px-2.5 py-1 text-xs font-semibold text-ink border border-line">
                        Kanal: {selectedMessage.channel}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Sanitized Clean Content Display (Rule: Never inject raw HTML) */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-muted mb-2">
                    Tozalangan Xabar Matni
                  </h4>
                  <div className="rounded-md border border-line bg-surface p-4 text-xs font-mono whitespace-pre-wrap text-ink leading-relaxed">
                    {selectedMessage.clean_text || '(Matn mavjud emas)'}
                  </div>
                </div>

                {/* Attachments & Extracted text */}
                {selectedMessage.attachments.length > 0 && (
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-muted mb-2">
                      Biriktirilgan Hujjatlar ({selectedMessage.attachments.length})
                    </h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                      {selectedMessage.attachments.map((att) => (
                        <div
                          key={att.id}
                          className="rounded-lg border border-line bg-surface p-3 space-y-2"
                        >
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2 truncate">
                              <FileText size={16} className="text-ink shrink-0" />
                              <span className="text-xs font-semibold truncate text-ink">
                                {att.filename}
                              </span>
                            </div>
                            <span className="text-[10px] text-muted">
                              {(att.size_bytes / 1024).toFixed(1)} KB
                            </span>
                          </div>

                          <div className="flex items-center gap-2 text-[10px]">
                            <span className="rounded bg-surface-card px-1.5 py-0.5 border border-line font-medium text-text-2">
                              Holat: {att.extraction_status}
                            </span>
                            {att.ocr_confidence && (
                              <span className="text-text-2">
                                Ishonch: {(att.ocr_confidence * 100).toFixed(0)}%
                              </span>
                            )}
                          </div>

                          {att.extracted_text && (
                            <div className="mt-2 max-h-32 overflow-y-auto rounded bg-surface-card p-2 text-[11px] font-mono text-ink border border-line">
                              {att.extracted_text.slice(0, 300)}...
                            </div>
                          )}

                          {att.download_url && (
                            <a
                              href={att.download_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-[11px] font-semibold text-ink underline hover:opacity-80"
                            >
                              Xavfsiz yuklab olish <ExternalLink size={11} />
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-muted">
                Ko'rish uchun chapdagi ro'yxatdan xabarni tanlang
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Forwarding Addresses Management */}
      {activeTab === 'addresses' && (
        <div className="flex-1 overflow-y-auto p-6 max-w-4xl space-y-6">
          <div className="flex items-center justify-between border-b border-line pb-4">
            <div>
              <h3 className="text-base font-bold text-ink">Pochta Yo'naltirish Manzillari (Forwarding)</h3>
              <p className="text-xs text-muted mt-1">
                Broker emaillarini quyidagi manzilga avtomatik forward qiling. Har bir manzil alohida token bilan himoyalangan.
              </p>
            </div>
            <button
              onClick={() => createAddrMutation.mutate()}
              disabled={createAddrMutation.isPending}
              className="flex items-center gap-1.5 rounded bg-ink px-3 py-2 text-xs font-semibold text-white hover:bg-ink-800 transition-colors"
            >
              <Plus size={14} /> Yangi Inbound Manzil
            </button>
          </div>

          <div className="space-y-4">
            {addresses.map((addr) => (
              <div
                key={addr.id}
                className="rounded-lg border border-line bg-surface p-4 flex items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-ink select-all">
                      {addr.email_address}
                    </span>
                    <button
                      onClick={() => navigator.clipboard.writeText(addr.email_address)}
                      title="Nusxa olish"
                      className="p-1 text-muted hover:text-ink transition-colors"
                    >
                      <Copy size={13} />
                    </button>
                  </div>
                  <div className="mt-1 flex items-center gap-3 text-xs text-muted">
                    <span>Token: {addr.token}</span>
                    <span>Qabul qilingan: {addr.messages_count} xabar</span>
                    <span>Kunlik limit: {addr.daily_quota}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() => rotateAddrMutation.mutate(addr.id)}
                    className="flex items-center gap-1 rounded border border-line bg-surface-card px-2.5 py-1.5 text-xs font-semibold text-ink hover:bg-surface"
                  >
                    <RotateCw size={12} /> Yangilash (Rotate)
                  </button>
                  <button
                    onClick={() => revokeAddrMutation.mutate(addr.id)}
                    className="rounded border border-red-200 dark:border-red-900 bg-red-50 dark:bg-red-950/40 px-2.5 py-1.5 text-xs font-semibold text-red-600 dark:text-red-400 hover:bg-red-100"
                  >
                    Bekor qilish (Revoke)
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Onboarding hint for Gmail and Outlook */}
          <div className="rounded-lg border border-line bg-surface-card p-5 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-ink">
              Gmail va Outlook uchun sozlash yo'riqnomasi:
            </h4>
            <ol className="list-decimal list-inside space-y-1.5 text-xs text-text-2 leading-relaxed">
              <li>Pochtangiz sozlamalariga kiring (Gmail: <em>Settings → Forwarding and POP/IMAP</em>).</li>
              <li>Yuqoridagi noyob manzilni yangi Forwarding manzil sifatida qo'shing.</li>
              <li>Broker emaillari (masalan TQL, CH Robinson) uchun filtrlash qoidasi yarating va avtomatik forward qiling.</li>
              <li>Xabarlar bir necha soniya ichida Dispatchly Qabul Markazida paydo bo'ladi.</li>
            </ol>
          </div>
        </div>
      )}

      {/* Tab: Manual Paste */}
      {activeTab === 'paste' && (
        <div className="flex-1 overflow-y-auto p-6 max-w-2xl space-y-4">
          <div>
            <h3 className="text-base font-bold text-ink">Matnni To'g'ridan-To'g'ri Joylash</h3>
            <p className="text-xs text-muted mt-1">
              Broker chatidan yoki boshqa manbadan yuk ma'lumotlarini nusxalab joylashtiring.
            </p>
          </div>

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-semibold text-ink mb-1">Mavzu / Nomi</label>
              <input
                type="text"
                placeholder="Masalan: Spot Load Dallas -> Atlanta"
                value={pasteSubject}
                onChange={(e) => setPasteSubject(e.target.value)}
                className="w-full rounded border border-line bg-surface px-3 py-2 text-xs text-ink focus:border-ink focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-ink mb-1">Yuk Matni</label>
              <textarea
                rows={8}
                placeholder="Broker xabari matnini shu yerga qo'ying..."
                value={pasteContent}
                onChange={(e) => setPasteContent(e.target.value)}
                className="w-full rounded border border-line bg-surface p-3 text-xs font-mono text-ink focus:border-ink focus:outline-none"
              />
            </div>

            <button
              onClick={() => pasteMutation.mutate()}
              disabled={pasteMutation.isPending || !pasteContent.trim()}
              className="rounded bg-ink px-4 py-2 text-xs font-semibold text-white hover:bg-ink-800 disabled:opacity-50 transition-colors"
            >
              {pasteMutation.isPending ? 'Saqlanmoqda...' : 'Xabarni Qabul Qilish'}
            </button>
          </div>
        </div>
      )}

      {/* Tab: File Upload */}
      {activeTab === 'upload' && (
        <div className="flex-1 overflow-y-auto p-6 max-w-2xl space-y-4">
          <div>
            <h3 className="text-base font-bold text-ink">Rate Confirmation yoki BOL Faylini Yuklash</h3>
            <p className="text-xs text-muted mt-1">
              Ruxsat etilgan turlar: PDF, PNG, JPG, JPEG, TXT (Maksimal hajm: 25 MB).
            </p>
          </div>

          <div className="rounded-lg border-2 border-dashed border-line bg-surface p-8 text-center space-y-3">
            <UploadCloud size={32} className="mx-auto text-muted" />
            <div>
              <label className="cursor-pointer font-semibold text-xs text-ink underline">
                <span>Faylni tanlang</span>
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt,.eml"
                  onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
                  className="hidden"
                />
              </label>
              {uploadFile && (
                <div className="mt-2 text-xs font-mono text-ink">
                  Tanlandi: {uploadFile.name} ({(uploadFile.size / 1024).toFixed(1)} KB)
                </div>
              )}
            </div>
          </div>

          <button
            onClick={() => uploadMutation.mutate()}
            disabled={uploadMutation.isPending || !uploadFile}
            className="rounded bg-ink px-4 py-2 text-xs font-semibold text-white hover:bg-ink-800 disabled:opacity-50 transition-colors"
          >
            {uploadMutation.isPending ? 'Yuklanmoqda & OCR o\'tkazilmoqda...' : 'Faylni Qabul Qilish'}
          </button>
        </div>
      )}
    </div>
  );
}
