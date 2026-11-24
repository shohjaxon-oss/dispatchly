import { useState } from 'react';
import {
  Send,
  Truck,
  FileCheck,
  Check,
  Copy,
  UserCheck,
} from 'lucide-react';
import type { Dict } from '../lib/i18n';
import type { Driver, LoadWithRefs } from '../lib/types';
import { lane, money, statusBadgeClasses } from '../lib/format';
import { dataService } from '../lib/dataService';

interface Props {
  load: LoadWithRefs | null;
  drivers: Driver[];
  t: Dict;
  onDriverAssigned: (driverId: string) => void;
}

export function DriverPanel({ load, drivers, t, onDriverAssigned }: Props) {
  const [selectedDriverId, setSelectedDriverId] = useState<string>('');
  const [driverLang, setDriverLang] = useState<'uz' | 'ru'>('uz');
  const [customMsg, setCustomMsg] = useState('');
  const [copiedCheckCall, setCopiedCheckCall] = useState(false);
  const [viewingDoc, setViewingDoc] = useState<'bol' | 'pod' | null>(null);

  if (!load) {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-lg border border-line bg-surface-card p-6 text-muted">
        <Truck size={28} className="mb-2 text-line-dark" />
        <span className="text-xs font-medium">{t.noDriver}</span>
      </div>
    );
  }

  const driver = load.driver;

  const handleDriverAction = async (actionText: string, docUrl?: string) => {
    if (!driver) return;
    await dataService.recordDriverEvent(load.id, actionText, driver.name, docUrl);
  };

  const handleSendCustomNote = async () => {
    if (!customMsg.trim() || !driver) return;
    await dataService.recordDriverEvent(load.id, `Dispetcher xabari: "${customMsg}"`, 'Dispetcher');
    setCustomMsg('');
  };

  const copyBrokerCheckCall = () => {
    if (!load.broker_check_call_draft) return;
    navigator.clipboard.writeText(load.broker_check_call_draft);
    setCopiedCheckCall(true);
    setTimeout(() => setCopiedCheckCall(false), 2000);
  };

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded-lg border border-line bg-surface-card p-4 text-ink">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-line pb-2.5">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-ink">
          <Truck size={14} />
          {t.driverPanel}
        </div>
        <span className="font-normal text-xs text-muted">{load.carrier?.mc_number ?? 'MC-1192834'}</span>
      </div>

      {/* Carrier & Unit Info */}
      <div className="rounded border border-line bg-surface p-3 text-xs">
        <div className="font-medium text-ink">{load.carrier?.name ?? 'Silk Road Freight LLC'}</div>
        <div className="mt-0.5 text-muted">{lane(load)}</div>
      </div>

      {/* Driver Card or Assignment Selector */}
      {driver ? (
        <div className="space-y-3 rounded border border-line bg-surface p-3.5 text-xs">
          <div className="flex items-start justify-between">
            <div>
              <div className="font-bold text-ink">{driver.name}</div>
              <div className="mt-0.5 text-muted">
                {driver.assigned_unit || 'Unit 14 (Dry van)'} · {driver.current_location || 'Chicago, IL'}
              </div>
            </div>
            <div className="flex items-center gap-1 rounded border border-line bg-surface-card px-2 py-1 text-[11px] font-normal">
              <span className="inline-block h-1.5 w-1.5 rounded-full bg-ink" />
              Telegram: <strong className="text-ink">{driver.telegram_id}</strong>
            </div>
          </div>

          <div className="flex items-center justify-between border-t border-line pt-2 text-[11px]">
            <span className="text-muted">Telefon:</span>
            <span className="font-normal text-ink">{driver.phone || '+1 (312) 555-1029'}</span>
          </div>
        </div>
      ) : (
        <div className="space-y-2 rounded border border-dashed border-line-dark p-3.5 text-xs">
          <div className="font-medium text-muted">{t.noDriver}</div>
          <div className="flex gap-2">
            <select
              value={selectedDriverId}
              onChange={(e) => setSelectedDriverId(e.target.value)}
              className="flex-1 rounded border border-line bg-surface px-2.5 py-2.5 text-xs text-ink outline-none"
            >
              <option value="">Haydovchini tanlang...</option>
              {drivers.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.assigned_unit || 'Unit'}) - {d.current_location || 'Free'}
                </option>
              ))}
            </select>
            <button
              onClick={() => {
                if (selectedDriverId) onDriverAssigned(selectedDriverId);
              }}
              disabled={!selectedDriverId}
              className="flex items-center gap-1 rounded bg-ink px-3 py-2.5 text-xs font-medium text-white transition-colors hover:bg-ink-800 disabled:opacity-40"
            >
              <UserCheck size={13} />
              {t.assignLoad}
            </button>
          </div>
        </div>
      )}

      {/* Driver Telegram Simulator Controls */}
      {driver && (
        <div className="rounded border border-line bg-surface p-3.5">
          <div className="mb-2 flex items-center justify-between border-b border-line pb-2">
            <div className="text-xs font-bold uppercase tracking-wide text-ink">
              {t.driverActions}
            </div>
            <div className="flex items-center gap-1 text-[11px]">
              <button
                onClick={() => setDriverLang('uz')}
                className={`rounded px-1.5 py-1 ${driverLang === 'uz' ? 'bg-ink font-bold text-white' : 'text-muted'}`}
              >
                UZ
              </button>
              <button
                onClick={() => setDriverLang('ru')}
                className={`rounded px-1.5 py-1 ${driverLang === 'ru' ? 'bg-ink font-bold text-white' : 'text-muted'}`}
              >
                RU
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <button
              onClick={() => handleDriverAction(driverLang === 'uz' ? 'Qabul qildim' : 'Принял груз')}
              className="rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              ✔ {t.driverAccepted}
            </button>
            <button
              onClick={() =>
                handleDriverAction(
                  driverLang === 'uz' ? 'Yuklab oldim (BOL rasm yuklandi)' : 'Загрузился (BOL прикреплен)',
                  'https://images.unsplash.com/photo-1586528116311-ad8dd3c8310d?auto=format&fit=crop&w=800&q=80',
                )
              }
              className="rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              📦 {t.driverLoaded}
            </button>
            <button
              onClick={() => handleDriverAction(driverLang === 'uz' ? 'Yo\'ldaman (I-10 East)' : 'В пути (I-10 East)')}
              className="rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              🚛 {t.driverInTransit}
            </button>
            <button
              onClick={() => handleDriverAction(driverLang === 'uz' ? 'Yetib keldim (Dallas ombor)' : 'Прибыл на выгрузку')}
              className="rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              📍 {t.driverArrived}
            </button>
            <button
              onClick={() =>
                handleDriverAction(
                  driverLang === 'uz' ? 'Tushirildi (POD imzolandi)' : 'Выгрузился (POD подписан)',
                  'https://images.unsplash.com/photo-1554224155-8d04cb21cd6c?auto=format&fit=crop&w=800&q=80',
                )
              }
              className="rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              🏁 {t.driverDelivered}
            </button>
            <button
              onClick={() => handleDriverAction(driverLang === 'uz' ? 'Muammo: Ombor kutish (Detention)' : 'Проблема: Задержка на погрузке')}
              className="rounded border border-line-dark bg-surface-card px-2 py-2.5 font-bold text-ink transition-colors hover:bg-surface-hover"
            >
              ⚠ {t.driverIssue}
            </button>
          </div>

          {/* Quick Message Input from Dispatcher */}
          <div className="mt-3 flex gap-1.5">
            <input
              type="text"
              value={customMsg}
              onChange={(e) => setCustomMsg(e.target.value)}
              placeholder="Haydovchiga tezkor xabar..."
              className="flex-1 rounded border border-line bg-surface-card px-2.5 py-2.5 text-xs text-ink outline-none"
            />
            <button
              onClick={handleSendCustomNote}
              disabled={!customMsg.trim()}
              className="flex items-center justify-center rounded bg-ink px-3 py-2.5 text-white transition-colors hover:bg-ink-800 disabled:opacity-40"
            >
              <Send size={12} />
            </button>
          </div>
        </div>
      )}

      {/* Auto-Synthesized Broker Check-Call Draft */}
      {load.broker_check_call_draft && (
        <div className="rounded border border-line bg-surface p-3.5 text-xs">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-bold uppercase tracking-wide text-ink">{t.brokerUpdateDraft}</span>
            <button
              onClick={copyBrokerCheckCall}
              className="flex items-center gap-1 rounded border border-line bg-surface-card px-2 py-2.5 font-medium text-ink transition-colors hover:bg-surface-hover"
            >
              {copiedCheckCall ? <Check size={12} /> : <Copy size={12} />}
              {copiedCheckCall ? t.copied : t.copyUpdate}
            </button>
          </div>
          <div className="rounded border border-line bg-surface-card p-2.5 font-normal text-[11px] text-text-2">
            {load.broker_check_call_draft}
          </div>
        </div>
      )}

      {/* Document Proof Section (BOL / POD) */}
      {(load.bol_document_url || load.pod_document_url) && (
        <div className="rounded border border-line bg-surface p-3 text-xs">
          <span className="font-bold uppercase tracking-wide text-muted">Yuk Hujjatlari</span>
          <div className="mt-2 flex gap-2">
            {load.bol_document_url && (
              <button
                onClick={() => setViewingDoc('bol')}
                className="flex items-center gap-1.5 rounded border border-line bg-surface-card px-3 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
              >
                <FileCheck size={13} />
                BOL Hujjati
              </button>
            )}
            {load.pod_document_url && (
              <button
                onClick={() => setViewingDoc('pod')}
                className="flex items-center gap-1.5 rounded border border-line bg-surface-card px-3 py-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-hover"
              >
                <FileCheck size={13} />
                POD Hujjati
              </button>
            )}
          </div>
        </div>
      )}

      {/* Bottom Status Summary */}
      <div className="mt-auto space-y-2 border-t border-line pt-3 text-xs">
        <div className="flex items-center justify-between">
          <span className="text-muted">{t.lastStatus}</span>
          <span className="font-medium text-ink">{load.last_driver_event_time || '10 min ago'}</span>
        </div>
        <div className={`rounded px-2.5 py-2 text-center text-xs ${statusBadgeClasses(load.status)}`}>
          {t.status[load.status]}
        </div>
        <div className="flex items-center justify-between">
          <span className="text-muted">{t.brokerOffer}</span>
          <span className="font-normal font-bold text-ink">{money(load.rate_usd)}</span>
        </div>
      </div>

      {/* Document Modal */}
      {viewingDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/60 p-4 backdrop-blur-sm">
          <div className="max-w-md rounded-lg border border-line bg-surface-card p-4 text-ink">
            <div className="mb-2 flex items-center justify-between">
              <span className="font-bold uppercase">
                {viewingDoc === 'bol' ? 'Bill of Lading (BOL)' : 'Proof of Delivery (POD)'}
              </span>
              <button
                onClick={() => setViewingDoc(null)}
                className="rounded border border-line px-2 py-2.5 text-xs font-medium hover:bg-surface"
              >
                {t.close}
              </button>
            </div>
            <img
              src={viewingDoc === 'bol' ? load.bol_document_url! : load.pod_document_url!}
              alt="Document"
              className="max-h-80 w-full rounded border border-line object-cover"
            />
          </div>
        </div>
      )}
    </div>
  );
}
